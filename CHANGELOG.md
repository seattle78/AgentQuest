# Changelog

## 1.5.0 — 2026-12-23

Try the gate before you install it. (1.4.0 was a documentation-only
step — the two case studies — and carried no release number.)

### Added

- **Try-it demo** (`plugins/approval-gate/examples/try_it.py`, guide:
  `docs/try-approval-gate.md`): runs twelve sample tool calls through
  the real gate code (`hook.evaluate`) from a plain clone — no install,
  no hooks, nothing executed — and prints the verdict for each. State
  and audit files go to a temp directory, and the demo now overrides
  any pre-existing gate environment variables so the isolation always
  holds. Exit code 0 means every verdict matched the expected one.
- The Approval Gate README's file list now includes the demo.

### Fixed

- **Approval Gate README verdict table overstated `git push`.** The
  ask row read as if every push asks; the gate actually allows an
  ordinary push to a standard remote (`origin`/`upstream`) silently
  and asks only for `git push --force`, `git push --mirror`, and
  pushes to a URL or a non-standard remote. The table now says so.
  No gate behaviour changed.

### Changed

- All plugin versions aligned at 1.5.0.

## 1.3.0 — 2026-12-01

The Approval Gate grows up: your own rules on top of the built-in ones,
a readable audit trail, and wider built-in coverage.

### Added

- **User policy file** (`plugins/approval-gate/`): an optional
  `policy.json` (or `$APPROVAL_GATE_POLICY`) layers per-tool regex rules
  — allow / ask / deny — over the active scope. Rules can only tighten
  the built-in verdict, never loosen it (deny > ask > allow, strictest
  wins); a malformed policy file fails closed — every call denied, the
  error written to the audit log — until the file is fixed.
- **Audit report tool** (`audit_report.py`): summarises the JSONL audit
  log — totals by decision and by tool, plus the chronological list of
  ask/deny events. Optional `--date YYYY-MM-DD` filter; a missing or
  empty log is reported, not an error. Stdlib only, no network.
- **Coverage expansion** in the gate's rule set — all ASK (a human
  decides; legitimate use exists): `npm`/`yarn`/`pnpm publish`,
  `gh release create`/`upload`, `twine upload`, `cargo publish`,
  `git push --mirror`, scp/rsync to non-local hosts, curl/wget file
  uploads (`-T`/`--upload-file`/`--data-binary @file`/`--post-file`)
  to any host, `crontab -e`/install/`-r`, and `systemctl enable`/
  `disable`. Uploading a credential file via curl/wget is now denied
  explicitly, whatever the destination host.
- Test suite grows from 90 to 137 checks: policy layering (tighten
  works, loosening does not), malformed-policy fail-closed, every new
  pattern with negative cases, and the audit report on a fixture log.

### Changed

- Fewer false positives: a purely local `rsync` copy and `crontab -l`
  now pass silently (remote rsync targets and crontab edits still
  ask), and `wget -T` is no longer mistaken for a curl upload flag.
- All plugin versions aligned at 1.3.0.

## 1.2.0 — 2026-11-25

First GitHub release of the kit as AgentQuest.

### Added

- **Approval Gate plugin** (`plugins/approval-gate/`): a deterministic
  approval gate for every Claude Code tool call. A PreToolUse hook decides
  allow / ask / deny using only regexes, path resolution and allow-lists —
  no LLM calls, no network.
  - Safe reads and allow-listed local commands pass silently; sends,
    payments, deletes, force pushes and other irreversible calls ask first,
    with the resolved target, full arguments and provenance on the approval
    screen; credential reads, `rm -rf /`, `sudo`, pipe-to-shell and
    unlisted MCP servers are denied outright. Fail closed on any error;
    a hook deny holds under `--dangerously-skip-permissions`.
  - Three scopes: `coding` (default), `device`, `research`, switchable via
    an `active-scope` file or `APPROVAL_GATE_SCOPE`.
  - PostToolUse audit log (JSONL) and a SessionStart baseline that hashes
    MCP and config files and stops the next call if one changes
    mid-session (rug-pull detection).
  - 90-check test suite: `python3 plugins/approval-gate/tests/run_tests.py`.
- This changelog.

### Changed

- README and product page describe the gate alongside the conductor's
  release gates; install and uninstall instructions cover all three
  plugins.
- All plugin versions aligned at 1.2.0.

## 1.1.0 — 2026-10-26

- Conductor kit: conductor window, work sessions in isolated worktrees,
  release manager with SHA-pinned verification and one approved non-force
  push, handoffs, context-threshold hook, database write guard, tmux
  terminal mode.
- Optional conductor-board plugin: live `/board` status pane.
