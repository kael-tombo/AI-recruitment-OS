"""PPE Service — Pair Programming Evaluation with real state management."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from shared.assessments.access import SessionAccessDenied, check_session_access
from shared.auth.dependencies import require_authenticated_user, require_tenant_id
from shared.core.database import get_db_dependency
from shared.core.models.assessment_session import AssessmentSession


class Difficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class SessionStatus(str, Enum):
    created = "created"
    active = "active"
    completed = "completed"
    abandoned = "abandoned"


PROBLEMS_DB: dict[str, dict] = {
    "p1": {
        "id": "p1",
        "title": "Two Sum",
        "difficulty": "easy",
        "description": "Given an array of integers nums and an integer target, return indices of the two numbers such that they add up to target.",
        "examples": [{"input": "nums = [2,7,11,15], target = 9", "output": "[0,1]"}],
        "constraints": ["2 <= nums.length <= 10^4", "-10^9 <= nums[i] <= 10^9"],
        "starter_code": {"python": "def two_sum(nums, target):\n    pass\n"},
        "hints": [
            "Think about what data structure gives O(1) lookups.",
            "Use a hash map to store values and their indices.",
            "For each number, check if (target - number) exists in the map.",
        ],
    },
    "p2": {
        "id": "p2",
        "title": "LRU Cache",
        "difficulty": "hard",
        "description": "Design a data structure that follows the constraints of a Least Recently Used (LRU) cache.",
        "examples": [{"input": "capacity = 2, put(1,1), put(2,2), get(1), put(3,3), get(2)", "output": "1, -1"}],
        "constraints": ["1 <= capacity <= 3000"],
        "starter_code": {"python": "class LRUCache:\n    def __init__(self, capacity):\n        pass\n"},
        "hints": [
            "Combine a hash map with a doubly linked list.",
            "The linked list maintains access order.",
            "Move accessed items to the front of the list.",
        ],
    },
    "p3": {
        "id": "p3",
        "title": "Binary Tree Level Order Traversal",
        "difficulty": "medium",
        "description": "Given the root of a binary tree, return the level order traversal of its nodes' values.",
        "examples": [{"input": "root = [3,9,20,null,null,15,7]", "output": "[[3],[9,20],[15,7]]"}],
        "constraints": ["0 <= number of nodes <= 2000"],
        "starter_code": {"python": "def level_order(root):\n    pass\n"},
        "hints": [
            "Use a queue for BFS traversal.",
            "Process all nodes at the current level before moving to the next.",
            "Track level boundaries using queue size.",
        ],
    },
    "p4": {
        "id": "p4",
        "title": "Valid Parentheses",
        "difficulty": "easy",
        "description": "Given a string s containing just the characters '(', ')', '{', '}', '[' and ']', determine if the input string is valid.",
        "examples": [{"input": "s = '()[]{}'", "output": "true"}],
        "constraints": ["1 <= s.length <= 10^4"],
        "starter_code": {"python": "def is_valid(s):\n    pass\n"},
        "hints": [
            "Use a stack to track opening brackets.",
            "Match each closing bracket with the most recent opening bracket.",
        ],
    },
    "p5": {
        "id": "p5",
        "title": "Merge K Sorted Lists",
        "difficulty": "hard",
        "description": "You are given an array of k linked-lists lists, each linked-list is sorted in ascending order. Merge all the linked-lists into one sorted linked-list.",
        "examples": [{"input": "lists = [[1,4,5],[1,3,4],[2,6]]", "output": "[1,1,2,3,4,4,5,6]"}],
        "constraints": ["k == lists.length", "0 <= lists[i].length <= 500"],
        "starter_code": {"python": "def merge_k_lists(lists):\n    pass\n"},
        "hints": [
            "Use a min-heap to always get the smallest element.",
            "Push the head of each list into the heap.",
            "When you pop from the heap, push the next node from that list.",
        ],
    },
}

# Sessions are rows in `assessment_sessions` (ASSESS-002). They survive a
# restart and every worker sees the same state.

EXECUTION_UNAVAILABLE_DETAIL = (
    "Assessment execution is unavailable. No verified isolated runner and no "
    "versioned hidden-test suite are configured. A submission can be saved, "
    "but no test result is produced."
)


async def _load_session(
    db: AsyncSession,
    session_id: str,
    tenant_id: str,
    user_id: str | None,
    *,
    allow_tenant_staff: bool = False,
) -> AssessmentSession:
    """Return the session only when the caller may access it.

    Cross-tenant access returns 404 so that no metadata leaks.
    """
    row = await db.get(AssessmentSession, session_id)
    owner = None if row is None else {
        "id": row.id,
        "tenant_id": row.tenant_id,
        "user_id": row.user_id,
    }
    try:
        check_session_access(
            owner,
            tenant_id=tenant_id,
            user_id=user_id,
            allow_tenant_staff=allow_tenant_staff,
        )
    except SessionAccessDenied as exc:
        if exc.cross_tenant:
            # Generic message: never echo the id or any metadata to another tenant.
            raise HTTPException(status_code=404, detail="Session not found")
        raise HTTPException(status_code=403, detail="You may not access this session")
    assert row is not None
    return row


def _user_id(user: dict) -> str | None:
    return user.get("id") or user.get("sub")


class PPESessionCreate(BaseModel):
    problem_id: str
    language: str = "python"


class CodeSubmission(BaseModel):
    code: str


class HintRequest(BaseModel):
    hint_index: Optional[int] = None


router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "healthy", "service": "ppe"}


@router.get("/problems")
async def list_problems(
    difficulty: Optional[str] = None,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
):
    problems = list(PROBLEMS_DB.values())
    if difficulty:
        problems = [p for p in problems if p["difficulty"] == difficulty]
    return {
        "problems": [
            {"id": p["id"], "title": p["title"], "difficulty": p["difficulty"]}
            for p in problems
        ],
        "total": len(problems),
    }


@router.get("/problems/{problem_id}")
async def get_problem(
    problem_id: str,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
):
    problem = PROBLEMS_DB.get(problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail=f"Problem {problem_id} not found")
    return {
        "id": problem["id"],
        "title": problem["title"],
        "difficulty": problem["difficulty"],
        "description": problem["description"],
        "examples": problem["examples"],
        "constraints": problem["constraints"],
        "starter_code": problem["starter_code"],
    }


@router.post("/sessions")
async def create_session(
    data: PPESessionCreate,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
):
    if data.problem_id not in PROBLEMS_DB:
        raise HTTPException(status_code=404, detail=f"Problem {data.problem_id} not found")

    owner = _user_id(user)
    if not owner:
        raise HTTPException(status_code=403, detail="A session needs a signed-in owner")

    session = AssessmentSession(
        tenant_id=tenant_id,
        user_id=owner,
        problem_id=data.problem_id,
        language=data.language,
        status=SessionStatus.created.value,
    )
    db.add(session)
    await db.commit()

    return {
        "id": session.id,
        "problem_id": session.problem_id,
        "language": session.language,
        "status": session.status,
    }


@router.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
):
    session = await _load_session(db, session_id, tenant_id, _user_id(user))
    problem = PROBLEMS_DB.get(session.problem_id, {})
    return {
        "id": session.id,
        "problem_id": session.problem_id,
        "problem_title": problem.get("title", "Unknown"),
        "language": session.language,
        "status": session.status,
        "hints_used": session.hints_used,
        "code_submissions": session.code_submissions,
        "tests_passed": session.tests_passed,
        "started_at": session.started_at,
        "created_at": session.created_at,
    }


@router.post("/sessions/{session_id}/execute")
async def execute_code(
    session_id: str,
    submission: CodeSubmission,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
):
    session = await _load_session(db, session_id, tenant_id, _user_id(user))
    if session.status == SessionStatus.completed.value:
        raise HTTPException(status_code=400, detail="Session already completed")

    if session.status == SessionStatus.created.value:
        session.status = SessionStatus.active.value
        session.started_at = datetime.now(timezone.utc).replace(tzinfo=None)

    session.code_submissions += 1
    # Save before answering: the submission is recorded even though it is not run.
    await db.commit()

    # Fail closed. Heuristic "looks like a function" scoring was removed: it
    # reported test passes without running anything. Until a verified isolated
    # runner and versioned hidden tests exist, no result is produced.
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={
            "code": "assessment_execution_unavailable",
            "message": EXECUTION_UNAVAILABLE_DETAIL,
            "submission_saved": True,
        },
    )


@router.post("/sessions/{session_id}/hint")
async def request_hint(
    session_id: str,
    data: Optional[HintRequest] = None,
    tenant_id: str = Depends(require_tenant_id),
    user: dict = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db_dependency),
):
    session = await _load_session(db, session_id, tenant_id, _user_id(user))

    problem = PROBLEMS_DB.get(session.problem_id, {})
    hints = problem.get("hints", [])
    if not hints:
        raise HTTPException(status_code=404, detail="No hints available")

    hint_idx = data.hint_index if data and data.hint_index is not None else session.hints_used
    if hint_idx < 0:
        raise HTTPException(status_code=422, detail="hint_index must be 0 or greater")
    if hint_idx >= len(hints):
        hint_idx = len(hints) - 1

    session.hints_used = max(session.hints_used, hint_idx + 1)
    await db.commit()
    hints_remaining = len(hints) - session.hints_used

    return {
        "session_id": session_id,
        "hint": hints[hint_idx],
        "hint_number": hint_idx + 1,
        "hints_remaining": max(0, hints_remaining),
    }
