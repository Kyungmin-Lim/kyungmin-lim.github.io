#!/usr/bin/env python3
"""Fetch Kyungmin Lim's Google Scholar citation metrics into data/scholar.json.

Run weekly by .github/workflows/update-scholar.yml (and manually via workflow_dispatch).
Graceful by design: on HTTP 429/403/5xx, robot-check pages, network errors or changed HTML,
exit 0 and leave the existing data/scholar.json untouched so the site keeps the previous
values. Metrics are never allowed to shrink, and citations_display is always rounded down
to the nearest 50 with a '+' (351 -> '350+').

Only the Python standard library is used (no pip install needed in GitHub Actions).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHOLAR_ID = "JeGa8VoAAAAJ"
PROFILE_URL = f"https://scholar.google.com/citations?user={SCHOLAR_ID}&hl=en"
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA = ROOT / "data" / "scholar.json"
KST = timezone(timedelta(hours=9))
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


class NoUpdate(Exception):
    """Expected, non-fatal reason to keep the previous data/scholar.json."""


def display_citations(n: int) -> str:
    """Round down to the nearest 50 with a '+' suffix: 351 -> '350+', 400 -> '400+'."""
    return f"{n // 50 * 50}+"


def fetch_html(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            if status != 200:
                raise NoUpdate(f"HTTP {status}")
            return resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raise NoUpdate(f"HTTP {e.code}") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise NoUpdate(f"network error: {e}") from e


def parse_metrics(page: str) -> dict:
    """Read the profile stats table (<table id="gsc_rsb_st">).

    Three rows (Citations, h-index, i10-index), each with two
    <td class="gsc_rsb_std"> numbers: all-time, then since 2021.
    """
    block = re.search(r'<table[^>]*id="gsc_rsb_st"[^>]*>(.*?)</table>', page, re.S)
    if not block:
        raise NoUpdate("gsc_rsb_st stats table not found (blocked page or changed HTML)")
    metrics: dict = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", block.group(1), re.S):
        # Label cell: <th> in simple tables, or <td class="gsc_rsb_sc1"><a>Citations</a></td> on Scholar.
        cell = re.search(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)
        if not cell:
            continue
        label = re.sub(r"<[^>]+>", "", cell.group(1)).strip().lower()
        nums = [
            int(x.replace(",", ""))
            for x in re.findall(r'<td[^>]*gsc_rsb_std[^>]*>\s*([\d,]+)\s*</td>', row)
        ]
        if len(nums) < 2:
            continue
        if label.startswith("citation"):
            metrics["citations"], metrics["citations_since_2021"] = nums[0], nums[1]
        elif label.startswith("h-index") or label.startswith("h index"):
            metrics["h_index"], metrics["h_index_since_2021"] = nums[0], nums[1]
        elif label.startswith("i10"):
            metrics["i10_index"], metrics["i10_index_since_2021"] = nums[0], nums[1]
    missing = [k for k in ("citations", "h_index", "i10_index") if k not in metrics]
    if missing:
        raise NoUpdate("stats rows missing: " + ", ".join(missing))
    return metrics


def validate(new: dict, old: dict) -> None:
    """Reject implausible or shrinking numbers so a bad page can never corrupt the data."""
    c, h, i10 = new["citations"], new["h_index"], new["i10_index"]
    if not all(isinstance(x, int) and 0 <= x <= 10_000_000 for x in (c, h, i10)):
        raise NoUpdate(f"implausible numbers: citations={c}, h_index={h}, i10_index={i10}")
    if h > c or i10 > c:
        raise NoUpdate(f"h-index/i10 larger than citations: citations={c}, h_index={h}, i10_index={i10}")
    for key in ("citations", "h_index", "i10_index"):
        prev = old.get(key)
        if isinstance(prev, int) and new[key] < prev:
            raise NoUpdate(f"{key} decreased ({prev} -> {new[key]})")


def read_old(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise NoUpdate(f"existing {path} is unreadable ({e})") from e
    if not isinstance(data, dict):
        raise NoUpdate(f"existing {path} is not a JSON object")
    return data


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".scholar.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def run(data_path: Path, url: str, html_path: Path | None, timeout: int) -> int:
    old = read_old(data_path)
    page = html_path.read_text(encoding="utf-8", errors="replace") if html_path else fetch_html(url, timeout)
    parsed = parse_metrics(page)
    validate(parsed, old)

    keys = ("citations", "h_index", "i10_index")
    unchanged = all(old.get(k) == parsed[k] for k in keys)
    if unchanged and isinstance(old.get("citations_display"), str) and old.get("updated"):
        print(f"update_scholar: no change (citations={parsed['citations']}, h_index={parsed['h_index']})")
        return 0

    candidate = dict(old)
    candidate.update(
        {
            "scholar_id": SCHOLAR_ID,
            "citations": parsed["citations"],
            "citations_display": display_citations(parsed["citations"]),
            "citations_since_2021": parsed["citations_since_2021"],
            "h_index": parsed["h_index"],
            "h_index_since_2021": parsed["h_index_since_2021"],
            "i10_index": parsed["i10_index"],
            "i10_index_since_2021": parsed["i10_index_since_2021"],
            "updated": datetime.now(KST).strftime("%Y-%m-%d"),
            "source": url if url else PROFILE_URL,
        }
    )
    write_json(data_path, candidate)
    print(
        f"update_scholar: wrote {data_path} "
        f"(citations={candidate['citations']} -> {candidate['citations_display']}, "
        f"h_index={candidate['h_index']}, i10_index={candidate['i10_index']}, updated={candidate['updated']})"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Update data/scholar.json from the Google Scholar profile.")
    ap.add_argument("--data", type=Path, default=DEFAULT_DATA, help="path to data/scholar.json")
    ap.add_argument("--url", default=PROFILE_URL, help="Google Scholar profile URL")
    ap.add_argument("--html", type=Path, default=None, help="parse a saved HTML file instead of fetching (testing)")
    ap.add_argument("--timeout", type=int, default=30, help="HTTP timeout in seconds")
    args = ap.parse_args(argv)

    try:
        return run(args.data, args.url, args.html, args.timeout)
    except NoUpdate as e:
        print(f"update_scholar: skipped — {e}; previous data kept", file=sys.stderr)
        return 0
    except Exception as e:  # never fail the workflow or touch data on unexpected errors
        print(f"update_scholar: unexpected error — {e}; previous data kept", file=sys.stderr)
        return 0


if __name__ == "__main__":
    sys.exit(main())
