"""Brain Gateway: signatures, fail-closed configuration and error mapping."""
from __future__ import annotations

import json
from types import SimpleNamespace

import httpx
import pytest

from shared.brain import (
    BrainClient,
    BrainConfig,
    BrainConflict,
    BrainHeld,
    BrainRejected,
    BrainUnavailable,
    sign_payload,
    verify_signature,
)
from shared.resume_intelligence.workflow import EXTRACTOR_AGENT, RESUME_WORKFLOW

BODY = '{"id":"evt_1","note":"Antananarivo é"}'.encode()
# Computed with Node's crypto exactly as CENTRAL-BRAIN's signPayload does.
NODE_SIGNATURE = "5e5f64817a97aedb02d1d38073df93c3d047471f1cd3ba97aa369198091921d7"


def _config(**over) -> BrainConfig:
    values = {
        "enabled": True,
        "base_url": "http://brain.test",
        "api_key": "cbp_test",
        "signing_secret": "cbs_test",
        "timeout_seconds": 1.0,
        "is_production": False,
        "personal_data_approved": False,
    }
    return BrainConfig(**{**values, **over})


def _client(handler) -> BrainClient:
    return BrainClient(_config(), transport=httpx.MockTransport(handler))


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch):
    monkeypatch.setattr("shared.brain.client._BACKOFF_SECONDS", 0)


def _headers(signature=NODE_SIGNATURE, timestamp="1770000000"):
    return {"x-cb-signature": signature, "x-cb-timestamp": timestamp}


def test_signature_matches_the_platforms_implementation():
    assert sign_payload("cbs_test", 1770000000, BODY) == NODE_SIGNATURE
    assert verify_signature(secret="cbs_test", raw_body=BODY, headers=_headers(), now=1770000010)


@pytest.mark.parametrize(
    ("secret", "body", "headers", "now"),
    [
        ("cbs_test", BODY + b" ", _headers(), 1770000010),  # tampered body
        ("cbs_other", BODY, _headers(), 1770000010),
        ("", BODY, _headers(sign_payload("", 1770000000, BODY)), 1770000010),  # unset secret
        ("cbs_test", BODY, _headers(), 1770000301),  # replayed later
        ("cbs_test", BODY, _headers(timestamp="1770000009"), 1770000010),  # moved timestamp
        ("cbs_test", BODY, _headers(timestamp="nan"), 1770000010),
        ("cbs_test", BODY, _headers(signature="é"), 1770000010),
        ("cbs_test", BODY, {}, 1770000010),
    ],
)
def test_bad_signatures_are_refused(secret, body, headers, now):
    assert not verify_signature(secret=secret, raw_body=body, headers=headers, now=now)


@pytest.mark.parametrize(
    "over",
    [
        {"enabled": False},
        {"api_key": ""},
        {"base_url": ""},
        {"base_url": "file:///etc/passwd"},
        {"is_production": True, "personal_data_approved": False},
    ],
)
def test_client_refuses_to_start_when_unavailable(over):
    with pytest.raises(BrainUnavailable):
        BrainClient(_config(**over))


def test_secrets_stay_out_of_the_repr():
    text = repr(_config())
    assert "cbp_test" not in text
    assert "cbs_test" not in text


@pytest.mark.parametrize(
    ("status", "error"),
    [(400, BrainRejected), (401, BrainRejected), (409, BrainConflict), (422, BrainRejected), (423, BrainHeld), (429, BrainUnavailable), (503, BrainUnavailable)],
)
async def test_statuses_map_to_what_the_caller_should_do(status, error):
    calls = 0

    def handler(_request):
        nonlocal calls
        calls += 1
        return httpx.Response(status, json={"error": "reason from the platform"})

    async with _client(handler) as client:
        with pytest.raises(error, match="reason from the platform") as caught:
            await client.get_run("run_1")
    assert type(caught.value) is error
    assert caught.value.status == status
    assert calls == (3 if error is BrainUnavailable else 1)


async def test_retried_submission_keeps_its_idempotency_key():
    keys = []

    def handler(request):
        keys.append(request.headers["idempotency-key"])
        if len(keys) == 1:
            raise httpx.ReadTimeout("lost reply", request=request)
        return httpx.Response(200, json={"id": "run_1", "tenant": "t", "status": "running", "steps": []})

    async with _client(handler) as client:
        run = await client.start_run(workflow=RESUME_WORKFLOW, tenant="t", input={}, idempotency_key="k1")
    assert run.id == "run_1"
    assert keys == ["k1", "k1"]


async def test_redirects_are_not_followed_with_the_project_key():
    hosts = []

    def handler(request):
        hosts.append(request.url.host)
        return httpx.Response(307, headers={"location": "http://attacker.test/"})

    async with _client(handler) as client:
        with pytest.raises(BrainRejected):
            await client.get_run("run_1")
    assert hosts == ["brain.test"]


async def test_definitions_are_sent_with_the_contracts_field_names():
    sent = {}

    def handler(request):
        sent[request.url.path] = json.loads(request.content)
        return httpx.Response(200, json={"ok": True})

    async with _client(handler) as client:
        await client.register_agent(EXTRACTOR_AGENT)
        await client.register_workflow(RESUME_WORKFLOW)
    agent = sent["/v1/agents/airos-resume-extractor/versions/1"]
    assert agent["output"]["schema"]["required"] == ["claims"]
    assert agent["tools"] == []  # the extractor can read and change nothing
    assert "/v1/workflows/airos-resume-extraction/versions/1" in sent


def test_unknown_cost_is_not_zero():
    from shared.brain.contracts import RunView

    run = RunView.model_validate({"id": "r", "tenant": "t", "status": "succeeded", "usage": {"inputTokens": 5, "outputTokens": 1, "costUsd": None}, "newField": 1})
    assert run.usage.cost_usd is None


def test_config_reads_the_application_settings():
    settings = SimpleNamespace(
        CB_ENABLED=True, CB_PLATFORM_URL="http://b/", CB_PROJECT_API_KEY="k", CB_TOOL_SIGNING_SECRET="s",
        CB_REQUEST_TIMEOUT_SECONDS=5.0, CB_PERSONAL_DATA_APPROVED=False, is_production=False,
    )
    config = BrainConfig.from_settings(settings)
    assert config.base_url == "http://b"
    assert config.unavailable_reason() is None
