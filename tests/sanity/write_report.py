#!/usr/bin/env python3
from __future__ import annotations

import argparse
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from helpers import redact


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--junit", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--teardown", default="")
    args = parser.parse_args()
    tree = ET.parse(args.junit)
    root = tree.getroot()
    suites = root.findall("testsuite") or ([root] if root.tag == "testsuite" else [])
    rows = []
    for suite in suites:
        for case in suite.findall("testcase"):
            name = case.get("classname", "") + "::" + case.get("name", "")
            time_s = case.get("time", "0")
            skip = case.find("skipped")
            fail = case.find("failure")
            err = case.find("error")
            if fail is not None:
                status, detail = "FAIL", redact((fail.get("message") or "") + " " + (fail.text or ""))
            elif err is not None:
                status, detail = "FAIL", redact((err.get("message") or "") + " " + (err.text or ""))
            elif skip is not None:
                status, detail = "SKIP", redact((skip.get("message") or "") + " " + (skip.text or ""))
            else:
                status, detail = "PASS", ""
            rows.append((name, status, time_s, detail.strip()))
    passed = sum(1 for r in rows if r[1] == "PASS")
    failed = sum(1 for r in rows if r[1] == "FAIL")
    skipped = sum(1 for r in rows if r[1] == "SKIP")
    when = datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d %I:%M %p CT (America/Chicago)")
    lines = [
        "# SanskritPath production sanity report",
        "",
        f"Run at {when}",
        "",
        "Environment:",
        "",
        "- Frontend: https://sanskritpath.vercel.app",
        "- Backend: https://backend-production-6cf92d1a.up.railway.app",
        "- Supabase: https://nyxqdpixfphplenuizyb.supabase.co",
        "",
        f"Summary: **{passed} passed**, **{failed} failed**, **{skipped} skipped** ({len(rows)} tests).",
        "",
        "| Test | Result | Duration (s) | Notes |",
        "|---|---|---|---|",
    ]
    for name, status, time_s, detail in rows:
        note = detail.replace("|", "/").replace("\n", " ")[:400]
        lines.append(f"| `{name}` | {status} | {time_s} | {note} |")
    failures = [r for r in rows if r[1] == "FAIL"]
    if failures:
        lines += ["", "## Failures", ""]
        for name, _, _, detail in failures:
            lines += [f"### `{name}`", "", "```", detail or "(no message)", "```", ""]
            if "auth/callback" in name or "service_role" in name:
                lines.append("Likely cause: see the email-confirmation findings in the accompanying report. Do not treat a missing callback route as a flake.")
                lines.append("")
    lines += [
        "",
        "## Notes",
        "",
        "- Throwaway `sanity-<timestamp>@example.com` users are created with the Supabase admin API and deleted in teardown.",
        "- Audio/TTS generation is skipped unless a staff token and BODHAN_API_KEY are available.",
        "- Secrets were redacted from this report and are not committed.",
        "",
    ]
    Path(args.out).write_text("\n".join(lines))
    print(f"wrote {args.out}  pass={passed} fail={failed} skip={skipped}")


if __name__ == "__main__":
    main()
