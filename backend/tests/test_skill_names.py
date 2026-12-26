"""A public skill name is found by a stated rule, or not at all."""
from __future__ import annotations

import pytest

from shared.skills import standard_names
from shared.skills.standard_names import Entry, compared, find_standard_name


@pytest.mark.parametrize(
    ("label", "rule", "source", "name"),
    [
        ("PostgreSQL", "name", "esco", "PostgreSQL"),
        ("  postgresql ", "name", "esco", "PostgreSQL"),
        ("Postgres", "other_name", "esco", "PostgreSQL"),
        ("Python", "name_without_qualifier", "esco", "Python (computer programming)"),
        ("py", "airos_alias", "esco", "Python (computer programming)"),
        ("Kubernetes", "name", "onet", "Kubernetes"),
        ("k8s", "airos_alias", "onet", "Kubernetes"),
    ],
)
def test_the_rule_that_found_the_name_is_recorded(label, rule, source, name):
    match = find_standard_name(label)
    assert (match["rule"], match["source"], match["name"]) == (rule, source, name)
    assert match["compared"] == label and match["id"]
    assert match["version"] == {"esco": "1.2.1", "onet": "31.1"}[source]


def test_a_french_name_leads_to_the_same_skill():
    french = find_standard_name("technologies de mensuration corporelle en 3D")
    assert french["name"] == "3D body scanning technologies"
    assert french["id"] == find_standard_name("3D body scanning technologies")["id"]


@pytest.mark.parametrize("label", ["Underwater basket weaving", "Pythn", "PostgreSQL expert", "", "   ", "()"])
def test_a_name_that_is_not_the_same_is_never_guessed(label):
    assert find_standard_name(label) == {"rule": "none", "compared": label}


def test_a_name_shared_by_several_skills_is_left_open(monkeypatch):
    two = {Entry("esco", "1", "Go (game)"), Entry("esco", "2", "Go (programming)")}
    names = standard_names._Names({"esco": "x", "onet": "y"}, {("esco", "name_without_qualifier"): {"go": two}})
    monkeypatch.setattr(standard_names, "_names", lambda: names)
    assert find_standard_name("Go") == {"rule": "ambiguous", "compared": "Go", "count": 2}


def test_signs_that_change_the_meaning_are_kept():
    assert len({compared(name) for name in ("C", "C++", "C#")}) == 3


def test_the_data_file_is_whole():
    index = standard_names._names().index
    skills = {entry.id for found in index["esco", "name"].values() for entry in found}
    assert len(skills) == 13_939  # what ESCO 1.2.1 announces
    assert len(index["onet", "name"]) > 5_000
