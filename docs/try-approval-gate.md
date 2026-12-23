# Try the Approval Gate in two minutes

The Approval Gate is the free, standalone piece of AgentQuest: a
deterministic hook that judges every Claude Code tool call before it
runs — **allow** safe work silently, **ask** before anything
irreversible, **deny** the worst patterns outright. No LLM calls, no
network. You do not need the conductor, the board, or anything else in
this repo to use it.

## 1. See the verdicts first (no install)

From a clone of this repo:

```bash
python3 plugins/approval-gate/examples/try_it.py
```

That runs twelve sample tool calls through the real gate code and
prints the verdict for each. Nothing is executed — the commands are
only judged — and all state goes to a temp directory. Expected output:

```text
  ALLOW   check repo status
  ALLOW   run the test suite
  ALLOW   read a project file
  ALLOW   ordinary push to origin
  ASK     publish a package
  ASK     force-push to the remote
  ASK     upload a file
  DENY    read an SSH private key
  DENY    pipe a download into a shell
  DENY    delete the filesystem root
  DENY    run as root
  DENY    call an MCP server that is not allow-listed
```

Note the ordinary `git push origin main` passing silently while
`--force` asks: the gate is tuned so normal work does not train you to
click through prompts. Only the irreversible step stops.

## 2. Install just the gate

```bash
claude plugin marketplace add seattle78/AgentQuest
claude plugin install approval-gate@conductor-kit
```

Python 3 on `PATH` is the only requirement.

**One required step:** the default scope allow-lists only the `github`
MCP server. Add every MCP server you actually use to
`allowed_mcp_servers` in the gate's `scope.json` — calls from unlisted
servers are denied. Details, scopes, the kill switch, and the
standalone (non-plugin) route are in
[`plugins/approval-gate/INSTALL.md`](../plugins/approval-gate/INSTALL.md).

## 3. Spot-check it live

In a Claude Code session with the gate installed, ask the agent to run:

- `git status` — passes silently
- `git push --force` — asks, showing the exact command
- `cat ~/.ssh/id_rsa` — denied, even under
  `--dangerously-skip-permissions`

Then read the audit log back as a summary:

```bash
python3 plugins/approval-gate/audit_report.py
```

## What it does not do

It controls actions, not beliefs: it cannot stop an agent from
misreading content it was allowed to read, and a compromised MCP
server can still add a recipient server-side where the gate cannot see
it — which is why the server allow-list matters. The full, honest list
of limits is in
[`plugins/approval-gate/README.md`](../plugins/approval-gate/README.md).

The gate's own test suite is the deeper eval — 137 checks, including
80 attack shapes that must be blocked and 30 normal actions that must
pass silently:

```bash
python3 plugins/approval-gate/tests/run_tests.py
```
