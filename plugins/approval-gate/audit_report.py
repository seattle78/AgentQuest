#!/usr/bin/env python3
"""Audit report -- summarise the approval gate's JSONL audit log.

Reads the log written by hook.py / audit.py (default
$GATE_AUDIT_LOG or ~/.claude/approval-gate/audit.jsonl) and prints:

- totals by decision (allow / ask / deny) and by tool,
- a chronological list of the ask and deny events -- the calls a
  human was shown, or that were blocked outright.

Pure stdlib, no network, deterministic output. A missing or empty
log is reported, not an error.

Usage:
    python3 audit_report.py [--date YYYY-MM-DD] [path-to-log]
"""

import argparse
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate_common as gc


def load_records(path):
    """Parse the JSONL log. Returns (records, skipped): blank lines
    are ignored; unparseable or non-object lines are counted as
    skipped, never fatal."""
    records = []
    skipped = 0
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                skipped += 1
                continue
            if isinstance(rec, dict):
                records.append(rec)
            else:
                skipped += 1
    return records, skipped


def record_date(record):
    """YYYY-MM-DD prefix of the record's ISO timestamp, or ''."""
    ts = record.get("ts") or ""
    return ts[:10] if isinstance(ts, str) else ""


def summarize(records, date=None):
    """Aggregate records (optionally only those on `date`). Returns a
    dict with totals and the chronological ask/deny event list."""
    if date:
        records = [r for r in records if record_date(r) == date]
    by_decision = Counter()
    by_tool = Counter()
    events = []
    for rec in records:
        by_tool[rec.get("tool") or "(unknown)"] += 1
        decision = rec.get("decision")
        if decision:
            by_decision[decision] += 1
            if decision in ("ask", "deny"):
                events.append(rec)
        else:
            by_decision["(none -- PostToolUse/other)"] += 1
    return {
        "total": len(records),
        "by_decision": by_decision,
        "by_tool": by_tool,
        "events": events,
        "date": date,
    }


def _event_detail(rec):
    findings = rec.get("findings") or []
    if findings:
        return str(findings[0])
    inp = rec.get("input") or {}
    if isinstance(inp, dict) and inp.get("command"):
        return str(inp["command"])[:100]
    return json.dumps(inp, ensure_ascii=False, default=str)[:100]


def format_report(summary, path, skipped):
    lines = []
    lines.append("APPROVAL GATE -- audit report")
    lines.append("Log: %s" % path)
    if summary["date"]:
        lines.append("Date filter: %s" % summary["date"])
    lines.append("Records: %d (%d malformed lines skipped)"
                 % (summary["total"], skipped))
    lines.append("")
    lines.append("By decision:")
    for decision, count in sorted(
            summary["by_decision"].items(),
            key=lambda kv: (-kv[1], kv[0])):
        lines.append("  %s: %d" % (decision, count))
    lines.append("")
    lines.append("By tool:")
    for tool, count in sorted(
            summary["by_tool"].items(),
            key=lambda kv: (-kv[1], kv[0])):
        lines.append("  %s: %d" % (tool, count))
    lines.append("")
    lines.append("Ask / deny events (chronological): %d"
                 % len(summary["events"]))
    for rec in summary["events"]:
        lines.append("  %s [%s] %s -- %s" % (
            rec.get("ts") or "(no timestamp)",
            rec.get("decision"),
            rec.get("tool") or "(unknown)",
            _event_detail(rec),
        ))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Summarise the approval gate's JSONL audit log.")
    parser.add_argument("path", nargs="?", default=None,
                        help="audit log path (default: $GATE_AUDIT_LOG or "
                             "~/.claude/approval-gate/audit.jsonl)")
    parser.add_argument("--date", default=None, metavar="YYYY-MM-DD",
                        help="only include records from this date")
    args = parser.parse_args(argv)
    path = args.path or gc.audit_log_path()
    if not os.path.exists(path):
        print("No audit log found at %s -- nothing to report." % path)
        return 0
    records, skipped = load_records(path)
    if not records:
        print("Audit log at %s has no readable records -- nothing to report."
              % path)
        return 0
    summary = summarize(records, date=args.date)
    print(format_report(summary, path, skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
