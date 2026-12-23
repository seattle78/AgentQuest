# Conductor kit 1.5.0

Run many Claude Code sessions on one repository without losing track or shipping something
nobody approved. You talk to one **conductor** window. It hands each change to its own **work
session** in an isolated git worktree, and one **release manager** integrates the finished work
and pushes it only after you approve the exact commit.

![Approval Gate judging four tool calls: git status allowed, npm publish asks, pipe-to-shell and credential reads denied](docs/approval-gate-demo.gif)

*The Approval Gate judging tool calls before they run — safe reads pass silently, releases ask first, credential reads and pipe-to-shell are denied outright.*

**Case study:** [Shipping a daily AI Short through a review gate](docs/case-studies/daily-ai-short-gemini-titanium.md) — the same gate pattern (verify first, Blocking/Critical/Major must be zero) applied to a twice-a-day video publishing cadence.

**Case study:** [Tuning a game with playtest bots before it ships](docs/case-studies/helix-drop-playtest-bot.md) — playtest bots caught a fairness bug no code review would have found, and the same review gate decided when the build was shippable.

New in 1.2.0: the **Approval Gate** plugin. The same promise — nothing ships until you
approve — now also guards individual tool calls. A deterministic PreToolUse hook (regexes,
path resolution, allow-lists; no LLM, no network) decides *allow / ask / deny* for every
tool call, so a prompt-injected agent cannot send mail, move money, delete files or read
credentials without you seeing the exact call first.

New in 1.3.0: the Approval Gate grows up. You can layer your own rules over the built-in
ones with a **user policy file** (tighten-only: your rules can ask or deny more, never
less), read the audit log back as a human summary with the new **`audit_report.py`**
tool, and the built-in coverage now also catches package publishes (`npm publish`,
`twine upload`, `cargo publish`, `gh release create/upload`), file uploads
(`curl -T`, `--data-binary @file`, …), `git push --mirror`, and cron / service
persistence (`crontab -e`, `systemctl enable`, `launchctl load`).

New in 1.5.0: try the Approval Gate before you install anything.
[**Try the Approval Gate in two minutes**](docs/try-approval-gate.md) runs
twelve sample tool calls through the real gate code from a plain clone —
no install, no hooks, nothing executed — and prints the verdict for each:
safe work passes silently, an ordinary `git push origin main` included;
publishes and force pushes ask; credential reads, pipe-to-shell and
`rm -rf /` are denied outright.

Open `product.html` in a browser for the one-page overview.

## What is in the kit

| Plugin | What it adds |
|---|---|
| `conductor-kit` | Skills: `setup`, `conductor`, `work-session`, `release-manager`, `analyze`, `review-loop`, `handoff`. Agents: `reviewer` (read-only, top tier) and `tester`. Hooks: a database write guard, a context-threshold warning, handoff resume, and for terminal mode a session-status recorder and a tmux guard. Script: `scripts/session-manager.js` (task registry, file ownership, build lock, integration lane, tmux sessions). |
| `conductor-board` (optional) | A live status board pane (`/board`) beside the conductor chat: what waits on you, what is running, and each task's progress, refreshed every 20 seconds with no model call. |
| `approval-gate` (optional) | A deterministic approval gate for every tool call: a PreToolUse hook that allows safe reads silently, asks before anything irreversible (sends, payments, deletes, force pushes), and denies the worst outright (credential reads, `rm -rf /`, pipe-to-shell). Three scopes (coding / device / research), a full audit log, and a session-start baseline that detects mid-session changes to MCP and config files. See `plugins/approval-gate/README.md`. |

## Requirements

- **Platforms:** macOS and Linux natively, and Windows via WSL2 (Ubuntu). Claude Code itself also runs natively on Windows (PowerShell installer), but Conductor's tmux terminal mode requires tmux, which is not available natively on Windows — use WSL2 for full multi-session support.
- Claude Code with plugin support (the `claude plugin` command).
- Node.js 18 or later (tested on Node 26) and git 2.20 or later on `PATH`.
- A git repository with a remote and a deploy branch (default `main`).
- **For multiple sessions, one of:**
  - the Claude desktop app's Code tab, which provides the session tools the conductor uses to start
    and steer other chats; or
  - **tmux 3.x** in a terminal: each work session opens as a tmux window (see "Terminal mode").
  With neither, the conductor gives you a ready-to-paste brief for each work session instead.
- **For the board pane:** a Claude surface that renders plugin panes (the desktop app, or a terminal
  that supports them). Without it, the conductor shows the board as markdown. In a terminal the
  pane lists the tmux work sessions. If `/board` does not appear after installing, run
  `/reload-plugins`.

## Install

From the public marketplace (recommended):

```bash
claude plugin marketplace add seattle78/AgentQuest
```

```bash
claude plugin install conductor-kit@conductor-kit
```

Optional, the board pane:

```bash
claude plugin install conductor-board@conductor-kit
```

Optional, the approval gate (recommended — it guards every session, not only conductor ones):

```bash
claude plugin install approval-gate@conductor-kit
```

The gate needs Python 3 on `PATH`. After installing it, add the MCP servers you actually
use to `allowed_mcp_servers` in the gate's `scope.json` — servers not listed there are
denied. See `plugins/approval-gate/INSTALL.md`.

If you already have a local install, uninstall it first — see
Troubleshooting, "Marketplace add fails" and "already installed".

Local install (from a zip, for development only): unzip
`conductor-kit-1.5.0.zip` anywhere you keep tools, then
`claude plugin marketplace add ~/tools/conductor-kit` (use the absolute
path of the folder you unzipped, the one that contains `.claude-plugin/`
and `plugins/`), then install as above. Restart Claude Code, or start a
new session, so the plugins load.

## First run (once per repository)

1. Open Claude Code in the repository's main checkout.
2. Run `/conductor-kit:setup`. It creates `.conductor/` (added to `.gitignore`), detects the deploy
   branch, remote and test command, and asks one numbered list for what it cannot detect: your
   name for reports, the chat and board languages, and an optional pipeline-wait command.
3. Run `/conductor-kit:conductor` to open the conductor window. Ask for work in plain language.

## Terminal mode (tmux)

No desktop app needed. Work sessions run as windows of one tmux session.

```bash
tmux new -s work
```

Then, inside tmux, in your repository:

```bash
claude
```

and run `/conductor-kit:conductor`. When the conductor starts work, it opens a tmux window per work
session (named after the task) and one for the release manager.

- **Switch windows** with `Ctrl-b w` (a list) or `Ctrl-b n` / `Ctrl-b p`. Window 0 is your conductor.
- **Approval prompts** appear in the window that needs them. Answer them there; the conductor shows
  that session as "needs you".
- **The release approval** is typed by you in the `release-manager` window.
- **Updates:** sessions never type into your conductor window. The conductor checks every session at
  the start of each of your turns (and hourly in away mode), so say anything, for example "status",
  to get the latest.
- A session stuck in "starting" is usually showing the folder-trust question in its window.
- If the conductor is not itself inside tmux, it creates a detached tmux session named
  `conductor-kit`; attach with `tmux attach -t conductor-kit`.

How it stays safe: the conductor relays messages through a file inbox and types only one fixed
"read your inbox" line into a session's window, never your words, so a relayed message can never
pass for your approval. It types only while that session is idle at its prompt, never into an
open approval or trust dialog. Raw `tmux send-keys` from a session is denied by the kit's tmux
guard.

Working alone, without a conductor: `/conductor-kit:work-session <what you want changed>` runs one
change end to end and asks you for the release approval at the end.

## How a change flows

```text
you -> conductor -> work session (own worktree)
         analyze -> plan review -> start (branch from the deploy branch)
         -> failing tests -> implement -> one review-and-test round (2 rounds at most)
         -> commit -> integrate
       -> release manager (integration worktree)
         -> one version bump + release notes -> combined checks pinned to one SHA
         -> your approval of that SHA -> non-force push -> finalize
```

## Configuration

`.conductor/config.json` in the main checkout. Every field has a default; `setup` fills what it can.

| Field | Default | Meaning |
|---|---|---|
| `user_name` | `you` | How reports address you. |
| `language` | `English` | Chat language. Files on disk stay English. |
| `board_language` | `en` | Board labels: `en` or `ko`. |
| `remote` | `origin` | Remote to fetch from and push to. |
| `deploy_branch` | `main` | Where released code goes. Task branches start here. |
| `integration_branch` | `integration` | The lane where finished tasks are merged and verified. |
| `test_command` | empty | Full test command the release manager runs once per batch. Empty means checks are run by hand and recorded. |
| `build_command` | empty | A build two sessions must not run at once; run through the build lock. |
| `pipeline_wait_command` | empty | Exits 0 only when no deploy pipeline is running. Checked before the push; any other exit blocks the push. |
| `version_file`, `version_pattern` | empty | One file and a regex with one capture group around the version. Empty skips the version bump. |
| `worktree_base` | `~/.conductor-kit/worktrees/<repo>` | Where task and integration worktrees live. A path under `/tmp` is refused. |
| `db_write_default_patterns` | `true` | Built-in database write detection (SQL clients, document stores, migration tools, database MCP tools). |
| `db_write_patterns` | `[]` | Extra regular expressions for your own write commands, such as a seed script. |
| `review_max_rounds` | `2` | Review rounds before an open finding stops the task. |
| `tmux_session` | `conductor-kit` | Terminal mode: the tmux session for work-session windows when the conductor is not inside tmux. |
| `tmux_socket` | empty | Terminal mode: a separate tmux server (`tmux -L <name>`); empty uses your default server. |
| `claude_command` | `claude` | Terminal mode: the command each work-session window runs, for example `claude --model sonnet`. |

Environment overrides: `CONDUCTOR_KIT_MAIN` (main checkout path) and
`CONDUCTOR_KIT_WORKTREE_BASE` (worktree folder).

## Safety rules (on by default)

- **Only the approved SHA ships.** The release push takes a literal 40-character SHA that must equal
  the verified integration HEAD, and pushes it without force. If anything moves after your
  approval, the approval is void and you are asked again.
- **Fail closed before the push.** With a `pipeline_wait_command`, any non-zero exit (including
  "cannot tell") blocks the push.
- **Relayed approvals are refused for writes.** A work session does not act on an approval another
  session relays for a database write or an external call; you approve it in that session's window.
- **Every database write needs your approval.** The guard denies the first run and shows the
  report (Background, Why, How, Who, When); the identical re-run asks you. Subagents and
  auto-accepting permission modes are always denied.
- **Two review rounds at most.** A critical or major finding left after round 2 stops the task and
  comes to you.
- **Gates need evidence.** A gate is recorded only with an approved verdict and agent-run evidence;
  `integrate` needs both gates, a clean worktree and a real commit beyond the base.
- **Ownership.** A task whose files overlap a live task is queued, never run in parallel.

## Approval Gate (new in 1.2.0, upgraded in 1.3.0)

The conductor's gates protect the *release*. The Approval Gate plugin protects every
*tool call*, in any session, conductor or not. It exists because the realistic attack on
a coding agent today is indirect prompt injection: a web page, file or tool result talks
the agent into doing something irreversible — sending mail, posting, paying, deleting,
reading credentials. The model cannot be trusted to notice; the gate does not ask it to.

- **Deterministic only.** Regexes, resolved paths and allow-lists. No LLM call, no
  network, nothing to talk the gate itself out of its decision.
- **Three verdicts.** Safe reads and local build/test commands pass silently. Anything
  irreversible *asks*, with the resolved target, the full arguments and the provenance
  on the approval screen. The worst patterns (credential reads, `rm -rf /`, `sudo`,
  pipe-to-shell, payment POSTs) are *denied* without asking.
- **Fail closed.** Any error in the gate denies the call. Unknown tools ask; unknown
  MCP servers are denied. A hook `deny` holds even under
  `--dangerously-skip-permissions`.
- **Scopes.** `coding` (default), `device` (automation asks for everything, shell
  heavily restricted) and `research` (read-only web, no MCP servers). Switch with one
  line in an `active-scope` file; see `plugins/approval-gate/INSTALL.md`.
- **Audit + baseline.** Every tool call is appended to a JSONL audit log, and a
  SessionStart hook hashes your MCP and config files; if one changes mid-session, the
  next call stops and asks (rug-pull detection).
- **Your own rules (1.3.0).** An optional `policy.json` layers per-tool regex rules
  (allow / ask / deny) over the scope. Rules can only tighten the built-in verdict —
  never loosen it — and a malformed policy file fails closed. See
  `plugins/approval-gate/README.md`.
- **Audit report (1.3.0).** `audit_report.py` turns the JSONL log into a summary:
  totals by decision and by tool, plus the chronological list of ask/deny events.
- **Wider coverage (1.3.0).** Package publishes, `gh release` create/upload,
  `git push --mirror`, file uploads via curl/wget, remote scp/rsync targets, and
  cron / service persistence now ask instead of slipping through; purely local
  rsync copies and `crontab -l` no longer over-ask.

Honest limits: the gate cannot see recipients a compromised server adds on its own
side (for example a BCC added at send time) — the scope allow-list of which MCP servers
may run at all is the defense there. And it cannot stop an agent from *misjudging*
poisoned content it has read; it only controls the actions that content tries to cause.

## Files the kit keeps

All under `.conductor/` in the main checkout (git-ignored): `config.json`, `USER.md` (your working
profile), `plans/WORK_PLAN_<task>.md`, `handoffs/`, `notes/<task>.md` (release-note drafts),
`board/BOARD.json`, `AWAY_DIGEST.md`, and `state/` (registry, per-task workflow state, build lock).

## Run the kit's own tests

From the unzipped folder:

```bash
node plugins/conductor-kit/tests/test_session_manager.js
```

```bash
node plugins/conductor-kit/tests/test_db_write_guard.js
```

```bash
node plugins/conductor-kit/tests/test_context_and_handoff_hooks.js
```

```bash
node plugins/conductor-kit/tests/test_tmux_mode.js
```

```bash
claude plugin test plugins/conductor-board
```

```bash
python3 plugins/approval-gate/tests/run_tests.py
```

The session-manager tests create throwaway git repositories in your temp folder; they never touch
your projects. The tmux tests use a private tmux server that they shut down at the end, and print
"skipped" when tmux is not installed.

## Limits

- Starting and steering other sessions needs the desktop app's Code tab or tmux. Without either,
  the conductor writes each work session's brief for you to paste into a new terminal
  (`cd <repo> && claude`), or runs small work as a subagent.
- In terminal mode the conductor learns about sessions when you write to it (or on the hourly
  check), not the moment a session finishes. The tmux guard is a guard rail for the model, not a
  sandbox.
- The kit's hooks start a short Node process on each tool call (the guards before Bash, the session
  recorder after each tool). Outside a conductor repository they exit at once.
- The database guard sees commands and MCP tool calls. It cannot see writes your application code
  makes internally; add those scripts to `db_write_patterns`.
- The database guard is active in every repository once the plugin is installed, not only where
  `.conductor/` exists; outside a set-up repository it uses the default patterns. Set
  `db_write_default_patterns` to `false` in a repository's config to turn the defaults off there.
- The away-mode hourly check uses `/loop` and runs only while the conductor window is open.
- Deploy pipelines are not assumed. If pushing the deploy branch starts one, set
  `pipeline_wait_command` and confirm the deploy yourself before `finalize`.

## Troubleshooting

- **Marketplace add fails: "its source doesn't match its extraKnownMarketplaces entry"**
  A local install is already registered. Uninstall the plugin first, then add the
  public marketplace:
  ```bash
  claude plugin uninstall conductor-kit@conductor-kit
  claude plugin marketplace add seattle78/AgentQuest
  claude plugin install conductor-kit@conductor-kit
  ```
  Check `~/.claude/settings.json`: `extraKnownMarketplaces["conductor-kit"]` should
  point to GitHub `seattle78/AgentQuest`. If the error persists, back up that file,
  delete the `conductor-kit` entry from `extraKnownMarketplaces`, and add it again.
  Changing folders does not fix this — marketplace registration is per user, not
  per folder.
- **Plugin "already installed" and loads from a local folder**
  That is the local install, not the public one. Uninstall it first (above), then
  install from `seattle78/AgentQuest` and confirm with `claude plugin list`.
- **Setup fails: "Not inside a git repository"**
  Setup needs a git repository with a remote and a deploy branch. In an empty
  folder, run `git init`, make a first commit, add a remote, push `main`, then run
  `/conductor-kit:setup` again.
- **Claude Code login fails**
  Confirm which login you chose: a Claude subscription account, or Anthropic
  Console (API billing). A Google sign-in must match the account that holds the
  subscription. Re-run `/login` for a fresh authorization.
- **Git push asks for a password and fails**
  GitHub passwords do not work for git push. Create a Personal Access Token with
  the `repo` scope (GitHub → Settings → Developer settings → Personal access
  tokens → Tokens (classic)), then use your username and the token as the
  password. Tokens are shown only once — save it immediately and never share it.
- **Windows: tmux mode does not work natively**
  Claude Code runs natively on Windows, but Conductor's tmux mode needs tmux.
  Use WSL2 (Ubuntu) for full multi-session support: `wsl --install`, then install
  Node, git, tmux, and Claude Code inside the Ubuntu terminal.

## Uninstall

```bash
claude plugin uninstall conductor-board@conductor-kit
```

```bash
claude plugin uninstall approval-gate@conductor-kit
```

```bash
claude plugin uninstall conductor-kit@conductor-kit
```

```bash
claude plugin marketplace remove conductor-kit
```

`.conductor/` and the worktrees under `worktree_base` stay until you delete them.

## License and credits

Copyright 2026 SeungSup Shin. Licensed under the Apache License, Version 2.0
(see LICENSE). The handoff document's section structure is adapted from
REMvisual/claude-handoff (MIT); that attribution is retained.
