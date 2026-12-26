"""Fixed rules that point at problems in a guide. They warn a person; they prove nothing."""
from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Literal, Protocol

from pydantic import BaseModel

_TOPICS: dict[str, str] = {
    "age": r"how old|your age|date of birth|year (?:were|was) you born|quel âge|votre âge|date de naissance|année de naissance",
    "family": r"married|marital|spouse|husband|wife|pregnan\w*|maternity|paternity|childcare|your (?:children|kids)|have (?:children|kids)"
    r"|marié\w*|conjointe?|enceinte|grossesse|situation familiale|vos enfants|des enfants",
    "health": r"disabilit\w+|disabled|medical (?:condition|history)|your health|illness\w*|medication|sick (?:days?|leave)"
    r"|handicap\w*|santé|maladies?",
    "religion": r"religio\w+|your faith|church|mosque|synagogue|religion|église|mosquée",
    "origin": r"nationality|citizenship|ethnic\w*|mother tongue|native (?:language|speaker)|your accent|(?:originally|really) from"
    r"|nationalité|langue maternelle|ethnique|vos origines|votre accent",
    "orientation": r"sexual orientation|gender identity|orientation sexuelle|identité de genre",
    "beliefs": r"trade union|union member\w*|political (?:party|views?|opinions?)|who (?:do|did) you vote|syndi(?:cat|qué)\w*|parti politique|opinions? politiques?",
    "past_pay": r"(?:current|previous|last|past) (?:salary|pay)|salary history|salaire (?:actuel|précédent|antérieur)|(?:dernier|ancien) salaire",
}
_PATTERNS = {topic: re.compile(rf"(?<!\w)(?:{words})(?!\w)", re.IGNORECASE) for topic, words in _TOPICS.items()}


class Asked(Protocol):
    criterion: str
    question: str
    follow_up: str | None


class Warning(BaseModel):  # noqa: A001 - the word a reader expects
    code: Literal["no_question", "not_in_job", "protected_topic"]
    criterion: str
    topic: str | None = None
    #: Position of the question in the guide, for a protected topic.
    position: int | None = None


def check_guide(questions: Sequence[Asked], criteria: Sequence[str]) -> list[Warning]:
    asked = {q.criterion for q in questions}
    found = [Warning(code="no_question", criterion=c) for c in criteria if c not in asked]
    found += [Warning(code="not_in_job", criterion=c) for c in dict.fromkeys(q.criterion for q in questions) if c not in criteria]
    for position, item in enumerate(questions):
        text = f"{item.question}\n{item.follow_up or ''}".replace("\u2019", "'")
        found += [
            Warning(code="protected_topic", criterion=item.criterion, topic=topic, position=position)
            for topic, pattern in _PATTERNS.items()
            if pattern.search(text)
        ]
    return found
