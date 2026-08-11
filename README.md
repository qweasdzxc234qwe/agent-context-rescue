# Agent Context Resilience Toolkit

**Recover, protect, and audit the project context behind AI-assisted development.**

AI coding history is more than chat text: it connects sessions, workspaces, repositories, and decisions. When an app index is corrupted, sessions can survive while their project relationships disappear. ACRT is a local-first CLI that makes those relationships visible, backs up the underlying data, and validates recovery artifacts.

## Why it matters

Developer tools increasingly place valuable engineering context in local session stores. ACRT gives maintainers and developers a portable, inspectable way to:

- discover session files and group them by workspace;
- generate a JSON recovery report before changing anything;
- create checksum-protected ZIP snapshots; and
- verify a snapshot before recovery.

The initial adapter supports Codex-style `rollout-*.jsonl` data. The scanner is deliberately path-configurable so the same workflow can be extended to Claude Code, Cursor, Continue, or other agent tools without coupling the project to a private database format.

## Quick start

Requires Python 3.10+; no dependencies or network access.

```bash
python -m acrt scan --root ~/.codex --output recovery-report.json
python -m acrt doctor --root ~/.codex --output health.json
python -m acrt plan --root ~/.codex --search ~/projects --output recovery-plan.json
python -m acrt support --root ~/.codex --output safe-support-report.json
python -m acrt backup --root ~/.codex --output codex-backup.zip
python -m acrt verify --archive codex-backup.zip
```

`doctor` detects missing workspaces, duplicate session identifiers, unmapped sessions, and malformed JSONL. `plan` searches user-selected locations for Git repositories whose names match missing workspaces after disk moves or device migrations. `support` emits only counts and per-report randomized path tokens for privacy-safe issue reports.

`scan` is read-only. `backup` never alters the source directory. Actual restoration is intentionally a separate, explicit operation planned after adapter compatibility is validated against real installations.

## What the report contains

```json
{
  "sessions_found": 173,
  "workspaces": [{"path": "D:/AI_Project", "sessions": 20}],
  "unmapped_sessions": 3,
  "warnings": []
}
```

## Development

```bash
python -m unittest discover -s tests -v
```

## Roadmap

1. Codex discovery, health audits, relocation plans, safe support reports, backups, and verification (current MVP).
2. Safe, preview-first project-catalog restore adapters.
3. Git-aware workspace identity, duplicate detection, and retention policies.
4. Optional provider adapters and a desktop recovery dashboard.
5. Maintainer automation: issue templates, reproducible bug bundles, release checks, and security-focused backup audits.

## Maintainer workflow and Codex

Codex can help maintainers review adapter changes, triage malformed-session reports, generate regression tests from sanitized fixtures, validate release notes, and automate release checks.

## Safety and privacy

ACRT runs locally and does not transmit session data. Backups may contain sensitive prompts, paths, and source references: store them securely and encrypt them using your platform's approved storage controls. Do not publish a backup archive as a GitHub artifact.

## License

[MIT](LICENSE)
