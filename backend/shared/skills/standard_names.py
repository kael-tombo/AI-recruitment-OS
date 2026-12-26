"""The public name for a skill, in ESCO or the O*NET database, and the rule that found it.

Names are compared whole, apart from case and spaces. There is no similarity score: a
skill that no rule finds stays without a public name, and so does a name that belongs
to several skills. ``scripts/build_skill_names.py`` makes the data file.
"""
from __future__ import annotations

import gzip
import json
import re
import unicodedata
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any, NamedTuple

from shared.skills.taxonomy import SKILL_ALIASES

DATA = Path(__file__).parent / "data" / "skill_names.json.gz"
_QUALIFIER = re.compile(r"\s*\([^()]*\)$")  # ESCO writes "Python (computer programming)"

#: Tried in this order; the first that finds something decides. The other names in ESCO come
#: last: they are often narrower ("Scrum" is one for "ICT project management methodologies").
LOOKUPS = (("esco", "name"), ("esco", "name_without_qualifier"), ("onet", "name"), ("esco", "other_name"))
NO_MATCH = "none"
AMBIGUOUS = "ambiguous"


class Entry(NamedTuple):
    source: str
    id: str
    name: str


class _Names(NamedTuple):
    versions: dict[str, str]
    #: (source, rule) -> compared name -> the skills that have it
    index: dict[tuple[str, str], dict[str, set[Entry]]]


def compared(name: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", name).casefold().replace("\u2019", "'")).strip()


@lru_cache(maxsize=1)
def _names() -> _Names:
    data = json.loads(gzip.decompress(DATA.read_bytes()))
    index: dict[tuple[str, str], dict[str, set[Entry]]] = defaultdict(lambda: defaultdict(set))
    for id_, english, french, others in data["esco"]["skills"]:
        entry = Entry("esco", id_, english)
        for name in filter(None, (english, french)):
            index["esco", "name"][compared(name)].add(entry)
            if (short := _QUALIFIER.sub("", name)) != name:
                index["esco", "name_without_qualifier"][compared(short)].add(entry)
        for name in others:
            index["esco", "other_name"][compared(name)].add(entry)
    for name, element_id, _element in data["onet"]["software"]:
        index["onet", "name"][compared(name)].add(Entry("onet", element_id, name))
    versions = {source: data[source]["version"] for source in ("esco", "onet")}
    return _Names(versions, {key: dict(names) for key, names in index.items()})


def _find(label: str) -> tuple[str, set[Entry]] | None:
    key = compared(label)
    if not key:
        return None
    for source, rule in LOOKUPS:
        if found := _names().index.get((source, rule), {}).get(key):
            return rule, found
    return None


def find_standard_name(label: str) -> dict[str, Any]:
    """What to store beside a skill. Always says which rule decided, also when nothing was found.

    The first call reads the file, which takes seconds: call it in a thread from async code.
    """
    rule, found = _find(label) or (NO_MATCH, set())
    if not found and (canonical := SKILL_ALIASES.get(compared(label))):
        for alias in (name for name, target in SKILL_ALIASES.items() if target == canonical):
            if result := _find(alias):
                rule, found = "airos_alias", result[1]
                break
    if not found:
        return {"rule": NO_MATCH, "compared": label}
    if len(found) > 1:
        return {"rule": AMBIGUOUS, "compared": label, "count": len(found)}
    entry = next(iter(found))
    return {
        "rule": rule, "compared": label, "source": entry.source, "version": _names().versions[entry.source],
        "id": entry.id, "name": entry.name,
    }
