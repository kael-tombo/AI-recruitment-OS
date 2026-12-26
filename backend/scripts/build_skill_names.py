"""Download the public skill names that AIROS matches against, and write one small file.

Usage: python scripts/build_skill_names.py

Takes about five minutes and needs no account. The versions are pinned, so the same
versions give the same file. To move to a new version, change it here, run the script,
run ``tests/test_skill_names.py`` and update the credit in ``docs/adr/0017``.

- ESCO, European Commission: free reuse with a credit (Decision 2011/833/EU).
- O*NET Database, USDOL/ETA: CC BY 4.0. Only the names of software are kept.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import httpx

ESCO_VERSION = "1.2.1"
ONET_VERSION = "31.1"
ESCO_URL = "https://ec.europa.eu/esco/api/search"
ONET_URL = f"https://www.onetcenter.org/dl_files/database/db_{ONET_VERSION.replace('.', '_')}_csv/software_skills.csv"
OUTPUT = Path(__file__).resolve().parents[1] / "shared" / "skills" / "data" / "skill_names.json.gz"
LANGUAGES = ("en", "fr")
PAGE = 100


def _get(client: httpx.Client, url: str, **params: Any) -> httpx.Response:
    for attempt in range(5):
        try:
            response = client.get(url, params=params)
            response.raise_for_status()
            return response
        except httpx.HTTPError:
            if attempt == 4:
                raise
            time.sleep(3 * (attempt + 1))
    raise AssertionError("unreachable")


def _esco_page(client: httpx.Client, page: int) -> tuple[int, list[list[Any]]]:
    body = _get(client, ESCO_URL, type="skill", language="en", limit=PAGE, offset=page, full="true", selectedVersion=f"v{ESCO_VERSION}").json()
    rows = []
    for skill in body["_embedded"]["results"]:
        names = [skill["preferredLabel"].get(language) for language in LANGUAGES]
        others = [name for language in LANGUAGES for name in (skill.get("alternativeLabel") or {}).get(language, [])]
        rows.append([skill["uri"].rsplit("/", 1)[1], *names, sorted(set(others) - set(names))])
    return body["total"], rows


def main() -> None:
    with httpx.Client(timeout=90, headers={"User-Agent": "airos-skill-names/1.0"}, follow_redirects=True) as client:
        total, first = _esco_page(client, 0)
        with ThreadPoolExecutor(4) as pool:  # a public service: stay polite
            rest = pool.map(lambda page: _esco_page(client, page)[1], range(1, -(-total // PAGE)))
            esco = sorted([*first, *(row for rows in rest for row in rows)])
        if len({row[0] for row in esco}) != total or len(esco) != total:
            raise SystemExit(f"Refused: ESCO announced {total} skills and sent {len(esco)}.")
        table = csv.DictReader(io.StringIO(_get(client, ONET_URL).content.decode("utf-8-sig")))
        onet = sorted({(row["Workplace Example"].strip(), row["Element ID"], row["Element Name"]) for row in table})
    data = {
        "esco": {"version": ESCO_VERSION, "skills": esco},
        "onet": {"version": ONET_VERSION, "software": [list(row) for row in onet]},
    }
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(gzip.compress(raw, 9, mtime=0))
    print(f"ESCO {ESCO_VERSION}: {total} skills. O*NET {ONET_VERSION}: {len(onet)} software names. {OUTPUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
