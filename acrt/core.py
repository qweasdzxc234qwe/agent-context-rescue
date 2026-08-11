from __future__ import annotations

import hashlib
import json
import secrets
import zipfile
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


@dataclass(frozen=True)
class Session:
    session_id: str
    workspace: str | None
    source: str


def _objects(path: Path) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                yield value


def _find(value: Any, names: set[str]) -> Any:
    if isinstance(value, dict):
        for key, item in value.items():
            if key in names and isinstance(item, str) and item:
                return item
            found = _find(item, names)
            if found:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _find(item, names)
            if found:
                return found
    return None


def scan(root: Path) -> list[Session]:
    sessions: list[Session] = []
    for path in root.rglob("rollout-*.jsonl"):
        session_id = workspace = None
        for record in _objects(path):
            session_id = session_id or _find(record, {"session_id", "thread_id"})
            workspace = workspace or _find(record, {"cwd", "workspace", "workspace_path"})
            if session_id and workspace:
                break
        sessions.append(Session(session_id or path.stem, workspace, str(path.relative_to(root))))
    return sessions


def report(root: Path) -> dict[str, Any]:
    sessions = scan(root)
    groups: dict[str, list[Session]] = defaultdict(list)
    unmapped: list[Session] = []
    for session in sessions:
        (groups[session.workspace] if session.workspace else unmapped).append(session)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "sessions_found": len(sessions),
        "workspaces": [
            {"path": workspace, "sessions": len(items), "session_ids": [item.session_id for item in items]}
            for workspace, items in sorted(groups.items())
        ],
        "unmapped_sessions": [asdict(item) for item in unmapped],
        "warnings": ([] if sessions else ["No rollout-*.jsonl files found."]),
    }


def doctor(root: Path) -> dict[str, Any]:
    sessions = scan(root)
    ids = Counter(session.session_id for session in sessions)
    duplicates = sorted(session_id for session_id, count in ids.items() if count > 1)
    missing = sorted({session.workspace for session in sessions if session.workspace and not Path(session.workspace).exists()})
    malformed_files: list[dict[str, Any]] = []
    for path in root.rglob("rollout-*.jsonl"):
        valid, invalid = _jsonl_counts(path)
        if invalid:
            malformed_files.append({"source": str(path.relative_to(root)), "valid_lines": valid, "invalid_lines": invalid})
    unmapped = sum(session.workspace is None for session in sessions)
    status = "critical" if not sessions else "degraded" if duplicates or missing or unmapped or malformed_files else "healthy"
    return {
        "status": status,
        "sessions_found": len(sessions),
        "duplicate_session_ids": duplicates,
        "missing_workspaces": missing,
        "unmapped_sessions": unmapped,
        "malformed_files": malformed_files,
    }


def recovery_plan(root: Path, search_roots: list[Path]) -> dict[str, Any]:
    missing = doctor(root)["missing_workspaces"]
    repositories: list[Path] = []
    for search_root in search_roots:
        if not search_root.is_dir():
            continue
        try:
            repositories.extend(path.parent for path in search_root.rglob(".git") if path.is_dir())
        except OSError:
            continue
    matches = []
    for original in missing:
        name = Path(original).name.casefold()
        candidates = sorted({str(repo) for repo in repositories if repo.name.casefold() == name})
        matches.append({"original": original, "candidates": candidates, "confidence": "high" if len(candidates) == 1 else "review"})
    return {"missing_workspaces": len(missing), "repositories_searched": len(set(repositories)), "matches": matches}


def support_report(root: Path) -> dict[str, Any]:
    diagnosis = doctor(root)
    salt = secrets.token_bytes(16)
    return {
        "schema": 1,
        "status": diagnosis["status"],
        "sessions_found": diagnosis["sessions_found"],
        "workspace_count": len({session.workspace for session in scan(root) if session.workspace}),
        "duplicate_session_count": len(diagnosis["duplicate_session_ids"]),
        "missing_workspace_tokens": [_token(path, salt) for path in diagnosis["missing_workspaces"]],
        "unmapped_sessions": diagnosis["unmapped_sessions"],
        "malformed_file_count": len(diagnosis["malformed_files"]),
    }


def backup(root: Path, output: Path) -> dict[str, Any]:
    if not root.is_dir():
        raise ValueError(f"Not a directory: {root}")
    if output.resolve().is_relative_to(root.resolve()):
        raise ValueError("Backup output must be outside the source directory.")
    staging = output.with_suffix(".manifest.json")
    hashes = {path.relative_to(root).as_posix(): _sha256(path) for path in root.rglob("*") if path.is_file()}
    manifest = {"created_at": datetime.now(timezone.utc).isoformat(), "source": str(root), "files": hashes}
    staging.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    try:
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in root.rglob("*"):
                if path.is_file():
                    archive.write(path, path.relative_to(root))
            archive.write(staging, "acrt-manifest.json")
    finally:
        staging.unlink(missing_ok=True)
    return manifest


def verify(archive_path: Path) -> tuple[bool, str]:
    with zipfile.ZipFile(archive_path) as archive:
        try:
            manifest = json.loads(archive.read("acrt-manifest.json"))
        except KeyError:
            return False, "Archive has no ACRT manifest."
        for name, expected in manifest["files"].items():
            if hashlib.sha256(archive.read(name)).hexdigest() != expected:
                return False, f"Checksum mismatch: {name}"
    return True, f"Verified {len(manifest['files'])} files."


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _jsonl_counts(path: Path) -> tuple[int, int]:
    valid = invalid = 0
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            try:
                json.loads(line)
                valid += 1
            except json.JSONDecodeError:
                invalid += 1
    return valid, invalid


def _token(value: str, salt: bytes) -> str:
    return hashlib.sha256(salt + value.encode()).hexdigest()[:12]