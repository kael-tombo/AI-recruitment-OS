"""The parts of the CENTRAL-BRAIN contract AIROS uses.

Checked on 2026-12-15 against ``packages/contracts/src/index.ts`` and
``apps/platform/src/api/app.ts`` at platform commit 3b2cdce. The live check is
``scripts/live_resume_check.py``.

Definitions we send are strict; views we receive ignore unknown fields, so the
platform can add some.

Left out on purpose:

- Tier ``executive``: it runs on the platform owner's personal subscriptions.
- Run ``budget``: the platform accepts one and ignores it. Sending it would look
  like a cost limit that nothing enforces.
- Agent ``capabilities``: omitted means ``restricted``, which is what we want.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Tier = Literal["fast", "strong", "critic"]
RunStatus = Literal["running", "succeeded", "failed", "cancelled"]
TERMINAL_RUN_STATUSES = frozenset({"succeeded", "failed", "cancelled"})

_SLUG = r"^[a-z][a-z0-9-]{0,62}$"


class _Sent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class _Received(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)


class AgentPolicies(_Sent):
    maxExecutionSeconds: int = Field(default=300, ge=5, le=3600)  # noqa: N815 - wire name
    maxRetries: int = Field(default=3, ge=0, le=10)  # noqa: N815
    maxSteps: int = Field(default=10, ge=1, le=120)  # noqa: N815


class AgentOutput(_Sent):
    format: Literal["text", "json"] = "text"
    schema_: dict[str, Any] | None = Field(default=None, alias="schema")


class AgentDefinition(_Sent):
    id: str = Field(pattern=_SLUG)
    version: int = Field(ge=1)
    description: str = Field(default="", max_length=500)
    instructions: str = Field(min_length=1, max_length=50_000)
    tier: Tier
    tools: tuple[str, ...] = ()
    output: AgentOutput = AgentOutput()
    policies: AgentPolicies = AgentPolicies()


class AgentRef(_Sent):
    id: str = Field(pattern=_SLUG)
    version: int = Field(ge=1)


class AgentStep(_Sent):
    id: str = Field(pattern=_SLUG)
    kind: Literal["agent"] = "agent"
    agent: AgentRef
    needs: tuple[str, ...] = ()


class WorkflowDefinition(_Sent):
    id: str = Field(pattern=_SLUG)
    version: int = Field(ge=1)
    description: str = Field(default="", max_length=500)
    steps: tuple[AgentStep, ...] = Field(min_length=1, max_length=100)


class ProjectView(_Received):
    id: str
    name: str
    usage_class: Literal["internal", "customer"] = Field(alias="usageClass")


class UsageView(_Received):
    input_tokens: int = Field(default=0, alias="inputTokens")
    output_tokens: int = Field(default=0, alias="outputTokens")
    # None means the platform does not know the price. It never means free.
    cost_usd: float | None = Field(default=None, alias="costUsd")


class StepView(_Received):
    step_id: str = Field(alias="stepId")
    kind: str
    status: str
    attempts: int = 0
    # Only on a step that is ready: when the platform tries it next.
    available_at: datetime | None = Field(default=None, alias="availableAt")
    output: Any = None
    error: str | None = None


class RunView(_Received):
    id: str
    tenant: str
    status: RunStatus
    error: str | None = None
    usage: UsageView = UsageView()
    steps: list[StepView] = Field(default_factory=list)
    created_at: datetime | None = Field(default=None, alias="createdAt")
    finished_at: datetime | None = Field(default=None, alias="finishedAt")

    @property
    def finished(self) -> bool:
        return self.status in TERMINAL_RUN_STATUSES

    def step(self, step_id: str) -> StepView | None:
        return next((s for s in self.steps if s.step_id == step_id), None)


class RunEvent(_Received):
    id: str
    run_id: str = Field(alias="runId")
    type: str
    step_id: str | None = Field(default=None, alias="stepId")
    data: dict[str, Any] = Field(default_factory=dict)


class WebhookEvent(_Received):
    """A webhook body. Only a hint that a run moved: the run itself is re-read."""

    id: str = Field(min_length=1, max_length=200)
    type: str
    run_id: str = Field(alias="runId", min_length=1, max_length=200)
