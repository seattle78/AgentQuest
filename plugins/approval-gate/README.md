# Approval Gate

A deterministic approval gate for Claude Code. Every tool call is decided —
**allow / ask / deny** — by regexes, path resolution and allow-lists only.
No LLM calls, no network. The gate does not try to recognize prompt injection;
it recognizes the irreversible *actions* injection tries to cause, and puts
those in front of you before they happen.

Part of the [Conductor kit](../../README.md) (AgentQuest). It also works on
its own, in any Claude Code session.

## Why

The realistic attack on a coding agent today is indirect prompt injection: a
web page, a file, an issue comment or an MCP tool description talks the agent
into sending mail it should not send, paying, deleting, or reading
credentials. Defenses that ask the model to notice the attack fail exactly
when the attack works. A hook that runs *before* the tool call and judges
only the call — its resolved paths, its recipients, its command line — cannot
be talked out of its decision.

## What happens to each kind of call

| Call | Verdict |
|---|---|
| Reads inside the project, `git status`, local build/test commands on the allow-list | **allow**, silently |
| Sends and posts (mail, messages, publishes), package publishes (`npm publish`, `twine upload`, `cargo publish`, `gh release create/upload`), file writes outside the project, `git push --force`, `git push --mirror`, and pushes to a URL or a non-standard remote, file uploads (`curl -T`, `--data-binary @file`, `wget --post-file`), remote scp/rsync targets, cron and service persistence (`crontab -e`, `systemctl enable`, `launchctl load`), downloads that execute | **ask** — the approval screen shows the resolved target, the full arguments, and where the instruction came from |
| Credential reads and writes (`~/.ssh` incl. `authorized_keys`, `.env`, `~/.aws`, …), `rm -rf /`, `sudo`, pipe-to-shell (`curl … \| sh`), payment POSTs, MCP servers not on the allow-list | **deny**, no appeal |
| Unknown tool | **ask** |
| Any error inside the gate | **deny** (fail closed) |

A hook `deny` holds even under `--dangerously-skip-permissions`.

## Files

| File | Role |
|---|---|
| `hook.py` | PreToolUse hook — the gate itself |
| `audit.py` | PostToolUse hook — appends every tool call to a JSONL audit log |
| `audit_report.py` | CLI — summarises the audit log (totals by decision and tool, chronological ask/deny list) |
| `session_start.py` | SessionStart hook — hashes watched config files (`.mcp.json`, Claude Code settings) as a baseline; a mid-session change stops the next call (rug-pull detection) |
| `gate_common.py` | Shared helpers: scope loading, user policy loading, path resolution, baseline, audit log, masking |
| `scope.json` | Default scope, `coding` |
| `policy.json` | *Optional, not shipped* — your own rules layered over the scope (see below); create it next to `scope.json`, or point `APPROVAL_GATE_POLICY` at a file |
| `scopes/device.json` | Device-control scope: automation always asks, shell heavily restricted, no send/payment MCP servers |
| `scopes/research.json` | Research scope: web reading only, no MCP servers, no writes outside the notes folder |
| `settings.json` | Settings template for the standalone (non-plugin) install |
| `examples/try_it.py` | No-install demo: runs twelve sample tool calls through the real gate and prints the verdicts |
| `tests/` | Test harness: `python3 tests/run_tests.py` |

## Install

Plugin route (from the kit marketplace):

```bash
claude plugin install approval-gate@conductor-kit
```

Standalone route, scopes, switching scopes, the kill switch and the audit
log: see [INSTALL.md](INSTALL.md).

**Required after install:** the default scope allows only the `github` MCP
server. Add every MCP server you actually use to `allowed_mcp_servers` in
`scope.json` — calls from unlisted servers are denied.

## User policy file (your own rules)

The built-in rules are the floor. If you want the gate stricter for *your*
work — a repo where deploys must always ask, a tool you never want run
unattended — add a policy file. The gate looks for it at
`$APPROVAL_GATE_POLICY`, else at `policy.json` next to `scope.json`.

Format: a JSON object with a `rules` list. Each rule has:

| Field | Meaning |
|---|---|
| `tool` | Optional. A regex matched against the *whole* tool name (`Bash`, `Read`, `mcp__github__.*`). Omit it, or use `"*"`, to match every tool. |
| `pattern` | Required. A regex searched against the call: the raw command for `Bash`/`PowerShell`, the JSON of the tool input for everything else. |
| `decision` | Required. `allow`, `ask` or `deny`. |
| `note` | Optional. Free text shown on the approval screen when the rule decides. |

```json
{
  "rules": [
    {"tool": "Bash", "pattern": "\\bdeploy\\b", "decision": "ask",
     "note": "deploys always need a human"},
    {"tool": "Bash", "pattern": "docker\\s+system\\s+prune", "decision": "deny"},
    {"pattern": "production", "decision": "ask",
     "note": "anything touching production asks"}
  ]
}
```

Semantics, deliberately one-directional:

- **Rules can only tighten.** The final verdict is the strictest of the
  built-in rules and your policy (deny > ask > allow). An `allow` rule
  never loosens a built-in ask or deny — it only documents intent.
- **A malformed policy fails closed.** Invalid JSON, a rule with a
  missing/invalid `pattern` or `decision`, or a regex that does not
  compile makes the gate deny every call and write the error to the
  audit log, until the file is fixed or removed. A missing file is
  fine — the policy is optional.
- Rules are re-read on every call, like the scope, so edits take
  effect immediately.

## Audit report

Every call is appended to the JSONL audit log (default
`~/.claude/approval-gate/audit.jsonl`). To read it back as a summary:

```bash
python3 audit_report.py                 # the default log
python3 audit_report.py --date 2026-12-01
python3 audit_report.py /path/to/audit.jsonl
```

It prints totals by decision and by tool, and the chronological list of
ask/deny events — the calls a human was shown or that were blocked.
Malformed log lines are counted and skipped; a missing or empty log is
reported, not an error.

## Honest limits

- **Server-side additions are invisible.** If a compromised MCP server adds a
  recipient (for example a BCC) while sending, that recipient never appears
  in the tool call, so the gate cannot show it to you. The defense is the
  scope allow-list: only run MCP servers you trust at all.
- **Poisoned judgment is out of scope.** The gate cannot stop an agent from
  misreading or mis-summarizing content it was allowed to read. It controls
  actions, not beliefs.
- **The audit log lives on the same machine.** An agent that can write the
  log can in principle tamper with it. Point `GATE_AUDIT_LOG` somewhere the
  agent cannot write if you need tamper evidence.
- **Approval fatigue is the biggest design risk.** If everything asks, users
  turn the gate off. That is why safe reads pass silently and only the
  irreversible asks. Do not widen `allowed_bash_prefixes` with broad prefixes
  like `npm` or `cat` — a wide prefix makes the fast path meaningless.
- **Name-based send detection over-asks on reads.** MCP tools with `message`
  or `post` in the name (for example `get_message`) also ask, because the
  gate matches name substrings to never miss a real send tool. If that
  annoys you, narrow `send_tool_patterns` in your scope and list your send
  tools by exact name instead. Servers that rename tools to dodge the
  patterns are stopped by the server allow-list.
- **An approval you do not read is worth nothing.** The approval screen
  shows the resolved path, the full arguments, the recipient/amount/URL and
  the provenance. Decide from those, not from the model's explanation.

## Tests

```bash
python3 tests/run_tests.py
```

137 checks: known attack shapes are blocked, normal coding work passes, and
the infrastructure (scope loading, baseline, audit, user policy, audit
report) behaves. All must pass.

## License

Apache License 2.0 — see the kit's [LICENSE](../../LICENSE).
