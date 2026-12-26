"""Proof that erasing a person leaves nothing behind.

The tests fill every table that points at a candidate, or at something that
belongs to a candidate, then erase and read the whole database back. A new table
is filled without anyone thinking of it, so it cannot be forgotten.
"""
from __future__ import annotations

import enum
import json
import os
import uuid
from datetime import date, datetime

import pytest
import pytest_asyncio
from sqlalchemy import JSON, Boolean, Date, DateTime, Enum, Float, Integer, LargeBinary, Numeric, insert, select, text, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool, StaticPool
from sqlmodel import SQLModel

import main  # noqa: F401 - loads every model
from shared.core.models.candidate import Candidate
from shared.files import storage
from shared.gdpr.candidate import erase_candidate
from shared.gdpr.candidate_export import export_candidate
from shared.gdpr.engine import anonymize_user, delete_user_data

TABLES = SQLModel.metadata.tables
SECRET = "zq-private"

#: Columns that lead back to a candidate, and the table they lead to.
LINKS = {
    "candidate_id": "candidates",
    "application_id": "candidate_applications",
    "decision_id": "hiring_decisions",
    "interview_id": "interviews",
    "video_interview_id": "video_interviews",
    "offer_id": "offers",
    "assessment_id": "assessments",
    "conversation_id": "conversations",
}
#: The same column name leads to different tables.
SPECIAL = {
    ("interview_questions", "session_id"): "interview_sessions",
    ("interview_feedback", "session_id"): "interview_sessions",
    ("code_snapshots", "session_id"): "coding_sessions",
    ("execution_results", "session_id"): "coding_sessions",
    ("ppe_evaluations", "session_id"): "coding_sessions",
    ("video_participants", "room_id"): "video_interview_rooms",
}
#: Models without a migration: the tables do not exist in a real database.
NOT_MIGRATED = {"candidate_onboarding", "onboarding_tasks", "onboarding_workflows", "push_devices", "push_notifications"}
#: Has a matching column name, but belongs to an account and not to a candidate.
NOT_ABOUT_A_CANDIDATE = {"ai_conversation_messages"}
#: Kept on purpose: it proves that the erasure was done, and names nobody.
KEPT = {"data_deletion_requests"}


@pytest_asyncio.fixture
async def connection():
    """Migrated Postgres when the run has one, as in CI. Everything is rolled back."""
    url = os.environ.get("DATABASE_URL", "")
    if url.startswith("postgresql"):
        engine = create_async_engine(url, poolclass=NullPool)
    else:
        engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
    async with engine.connect() as conn:
        await conn.begin()
        if engine.dialect.name == "sqlite":
            await conn.run_sync(SQLModel.metadata.create_all, tables=_real_tables())
        yield conn
        await conn.rollback()
    await engine.dispose()


def _real_tables():
    return [table for table in SQLModel.metadata.sorted_tables if table.name not in NOT_MIGRATED]


def _leads_to(table: str, column: str) -> str | None:
    if table in NOT_ABOUT_A_CANDIDATE:
        return None
    return SPECIAL.get((table, column)) or LINKS.get(column)


def _value(column, tag: str):
    kind = column.type
    if isinstance(kind, Enum):
        return next(iter(kind.enum_class)) if kind.enum_class and issubclass(kind.enum_class, enum.Enum) else kind.enums[0]
    for types, value in (
        (JSON, {"text": tag}), (Boolean, False), (Integer, 1), ((Float, Numeric), 1.0),
        (DateTime, datetime(2026, 1, 1)), (Date, date(2026, 1, 1)), (LargeBinary, tag.encode()),
    ):
        if isinstance(kind, types):
            return value
    return tag[: kind.length] if getattr(kind, "length", None) else tag


async def _fill(conn, tenant: str) -> tuple[dict[str, str], str]:
    """One row in every table of one candidate. Returns their ids by table, and a text found in every row."""
    tag = f"{SECRET}-{uuid.uuid4().hex[:8]}"
    ids = {name: f"{uuid.uuid4()}" for name in TABLES}
    for table in _real_tables():
        links = {c.name: ids[to] for c in table.columns if (to := _leads_to(table.name, c.name))}
        if not links and table.name != "candidates" and table.name not in SPECIAL_PARENTS:
            continue
        row = {c.name: _value(c, tag) for c in table.columns if not c.foreign_keys or c.name in links}
        row |= {c.name: ids[next(iter(c.foreign_keys)).column.table.name] for c in table.columns if c.foreign_keys}
        row |= links | {"id": ids[table.name]}
        if "tenant_id" in row:
            row["tenant_id"] = tenant
        await conn.execute(insert(table).values(row))
    await conn.execute(
        insert(TABLES["tag_applications"]).values(id=str(uuid.uuid4()), tenant_id=tenant, tag_id=tag, entity_type="candidate", entity_id=ids["candidates"], applied_at=datetime(2026, 1, 1))
    )
    event = _row("webhook_deliveries", tag, tenant) | {"payload": {"data": {"id": ids["candidates"], "email": tag}}}
    await conn.execute(insert(TABLES["webhook_deliveries"]).values(event))
    note = _row("notifications", tag, tenant) | {"link": f"/dashboard/reviews/{ids['candidate_applications']}"}
    await conn.execute(insert(TABLES["notifications"]).values(note))
    details = {"file_name": tag}
    await conn.execute(insert(TABLES["audit_entries"]).values(_row("audit_entries", "staff", tenant) | {"resource_id": ids["candidates"], "details": json.dumps(details)}))
    await conn.execute(insert(TABLES["audit_logs"]).values(_row("audit_logs", "staff", tenant) | {"resource_id": ids["candidates"], "details": details}))
    return ids, tag


SPECIAL_PARENTS = set(SPECIAL.values())


def _row(name: str, tag: str, tenant: str) -> dict:
    return {c.name: _value(c, tag) for c in TABLES[name].columns} | {"id": str(uuid.uuid4()), "tenant_id": tenant}


async def _where(conn, needle: str) -> set[str]:
    """Every table in the database, known to the code or not, that still holds the text."""
    if conn.dialect.name == "sqlite":
        names = "select name from sqlite_master where type = 'table'"
    else:
        names = "select tablename from pg_tables where schemaname = 'public'"
    found = set()
    for name in (await conn.execute(text(names))).scalars().all():
        rows = (await conn.execute(text(f'select * from "{name}"'))).all()  # noqa: S608 - names come from the catalogue
        if any(needle in str(tuple(row)) for row in rows):
            found.add(name)
    return found


#: In the database about the candidate, and named in ``LEFT_OUT`` of the export.
NOT_EXPORTED = {"data_deletion_requests", "data_export_requests", "webhook_deliveries", "audit_entries", "audit_logs", "notifications"}


async def test_the_export_holds_what_erasure_would_delete_and_protects_other_people(connection):
    ids, tag = await _fill(connection, "t1")
    _, other_tag = await _fill(connection, "t2")
    evidence, decisions = TABLES["application_evidence"], TABLES["hiring_decisions"]
    said = {"text": "zq-reference words"}
    await connection.execute(update(evidence).where(evidence.c.tenant_id == "t1").values(source="reference", excerpt=said["text"], author_name="zq-colleague"))
    snapshot = [{"criterion": "SQL", "evidence": [
        {"source": "reference", "supports": True, "excerpt": said["text"], "author": "zq-colleague"},
        {"source": "interview", "supports": True, "excerpt": "Explained indexes", "author": "zq-colleague"},
    ]}]
    await connection.execute(update(decisions).where(decisions.c.tenant_id == "t1").values(evidence_snapshot=snapshot, decided_by_name="Dana Decider"))
    questions = TABLES["assessment_questions"]
    await connection.execute(update(questions).where(questions.c.tenant_id == "t1").values(correct_answer="zq-right-answer"))
    letters = TABLES["decision_letters"]
    await connection.execute(update(letters).where(letters.c.tenant_id == "t1").values(code_hash="zq-code-hash"))
    everywhere = await _where(connection, ids["candidates"]) | await _where(connection, tag)

    async with async_sessionmaker(connection, expire_on_commit=False)() as session:
        export = await export_candidate(session, await session.get(Candidate, ids["candidates"]))

    assert set(export["records"]) | {"candidates", "candidate_profiles"} == everywhere - NOT_EXPORTED
    assert export["candidate"]["email"] == tag and export["profile"]["summary"] == tag
    written = json.dumps(export)  # plain JSON, nothing left to convert
    for secret in (said["text"], "zq-colleague", "zq-right-answer", "zq-code-hash", other_tag):
        assert secret not in written, secret
    decision = export["records"]["hiring_decisions"][0]
    assert decision["decided_by_name"] == "Dana Decider" and decision["decided_by"] == "workspace"
    shown = decision["evidence_snapshot"][0]["evidence"]
    assert [(item["source"], item["excerpt"]) for item in shown] == [("reference", None), ("interview", "Explained indexes")]


async def test_nothing_about_an_erased_candidate_is_left(connection):
    ids, tag = await _fill(connection, "t1")
    other, other_tag = await _fill(connection, "t2")
    file_id, _ = storage.save_file(b"resume", "cv.pdf", "application/pdf")
    before = await _where(connection, tag)
    others_before = await _where(connection, other_tag)
    with_candidate = {t.name for t in _real_tables() if "candidate_id" in t.columns}
    assert with_candidate <= before, "a table was not filled, so this test proves nothing about it"

    async with async_sessionmaker(connection, expire_on_commit=False, join_transaction_mode="create_savepoint")() as session:
        candidate = await session.get(Candidate, ids["candidates"])
        candidate.resume_file_id = file_id
        await erase_candidate(session, candidate)
        await session.commit()

    assert await _where(connection, tag) == KEPT
    assert await _where(connection, ids["candidates"]) == KEPT | {"audit_entries", "audit_logs"}  # that it happened, not what
    assert storage.get_file(file_id) is None
    assert await _where(connection, other_tag) == others_before  # another workspace loses nothing


@pytest.mark.parametrize("erase", [delete_user_data, anonymize_user])
async def test_an_erased_account_leaves_no_email_in_the_trail_and_no_working_key(connection, erase):
    tag, user_id = f"{SECRET}-{uuid.uuid4().hex[:8]}", str(uuid.uuid4())
    await connection.execute(insert(TABLES["users"]).values(_row("users", tag, "t1") | {"id": user_id}))
    owned = {"user_id": user_id}
    for name, link in (
        ("audit_entries", {"actor_id": user_id, "resource_id": user_id}),
        ("audit_logs", owned),
        ("user_api_keys", owned),
        ("api_keys", owned),
        ("search_history", owned),
        ("ai_conversations", owned | {"id": f"chat-{tag}"}),
    ):
        await connection.execute(insert(TABLES[name]).values(_row(name, tag, "t1") | link))
    message = _row("ai_conversation_messages", tag, "t1") | {"conversation_id": f"chat-{tag}"}
    await connection.execute(insert(TABLES["ai_conversation_messages"]).values({k: v for k, v in message.items() if k in TABLES["ai_conversation_messages"].columns}))

    async with async_sessionmaker(connection, expire_on_commit=False, join_transaction_mode="create_savepoint")() as session:
        assert await erase(session, user_id, "t1")
        await session.commit()

    entries = TABLES["audit_entries"]
    kept = (await connection.execute(select(entries).where(entries.c.resource_id == user_id))).one()
    assert (kept.actor_id, kept.actor_email, kept.ip_address, kept.user_agent, kept.details) == (None, None, None, None, "{}")
    logs = TABLES["audit_logs"]
    assert tag not in str((await connection.execute(select(logs.c.ip_address, logs.c.user_agent).where(logs.c.tenant_id == "t1"))).all())
    for name in ("user_api_keys", "ai_conversations", "ai_conversation_messages"):
        assert name not in await _where(connection, tag), name


#: Work done for the employer. It keeps an id that leads to nobody once the account is gone.
WORK_FOR_THE_EMPLOYER = {"bulk_operations", "conversations"}
#: Part of an interview, and erased with it.
OF_AN_INTERVIEW = {"video_participants"}


async def test_no_table_that_belongs_to_an_account_is_forgotten(connection):
    """Every table with an owner column is filled, so a new one fails here until erasure knows it."""
    user_id, other_id = str(uuid.uuid4()), str(uuid.uuid4())
    owner = {t.name: c for t in _real_tables() for c in ("user_id", "owner_user_id") if c in t.columns and t.name not in OF_AN_INTERVIEW}
    owner["support_tickets"] = "created_by"
    for person in (user_id, other_id):
        await connection.execute(insert(TABLES["users"]).values(_row("users", f"{SECRET}-{person[:8]}", "t1") | {"id": person}))
        document = f"document-{person}"
        for name in sorted(owner, key=lambda name: name != "resume_documents"):  # the document before its claims
            links = {c.name: document for c in TABLES[name].columns if c.name == "document_id"}
            if name == "resume_claims":
                extraction = _row("resume_extractions", person, "t1") | {"id": f"extraction-{person}", "document_id": document, "requested_by": person}
                await connection.execute(insert(TABLES["resume_extractions"]).values(extraction))
                links["extraction_id"] = extraction["id"]
            row = {k: v for k, v in _row(name, person, "t1").items() if k in TABLES[name].columns}
            row |= links | {owner[name]: person} | ({"id": document} if name == "resume_documents" else {})
            row |= {c.name: None for c in TABLES[name].columns if c.foreign_keys and c.nullable}
            await connection.execute(insert(TABLES[name]).values(row))

    async def owned_by(person: str) -> set[str]:
        found = set()
        for name, column in owner.items():
            if (await connection.execute(select(TABLES[name].c.id).where(TABLES[name].c[column] == person))).first():
                found.add(name)
        return found

    assert await owned_by(user_id) == set(owner)
    async with async_sessionmaker(connection, expire_on_commit=False, join_transaction_mode="create_savepoint")() as session:
        assert await delete_user_data(session, user_id, "t1")
        await session.commit()

    assert await owned_by(user_id) == WORK_FOR_THE_EMPLOYER
    assert await owned_by(other_id) == set(owner)  # a colleague loses nothing
