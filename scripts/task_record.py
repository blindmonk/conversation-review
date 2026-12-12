#!/usr/bin/env python3
"""Save and retrieve conversation-review task specifications (Python 3.7+)."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import uuid
from datetime import datetime, timezone


STAGES = ("before_execution", "before_remaining_work", "after_execution")
SOURCE_KINDS = ("verbatim", "redacted", "summary")


def nonempty(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} must be a nonempty string".format(name))
    return value


def thread_value(value):
    if value is None:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", value):
        raise ValueError("thread must be a safe identifier of 1-128 characters")
    return value


def positive_integer(value):
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a positive integer")
    if number <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def record_digest(record):
    content = dict(record)
    content.pop("record_sha256", None)
    # Older v1 records may omit this optional field instead of storing null.
    content.setdefault("supersedes", None)
    return digest(json.dumps(content, sort_keys=True, separators=(",", ":")))


def read_json(path):
    with path.open(encoding="utf-8", newline="") as stream:
        raw = stream.read()
    return raw, json.loads(raw)


def is_legacy(record):
    return (isinstance(record, dict)
            and set(record) == {"source_request", "source_kind", "task_spec"}
            and record["source_kind"] in SOURCE_KINDS
            and all(isinstance(v, str) and v.strip() for v in record.values()))


def load_record(path, expected_thread):
    raw, record = read_json(path)
    if is_legacy(record):
        raise ValueError("unverified legacy file; confirm its path and thread before read --legacy")
    if (not isinstance(record, dict) or type(record.get("schema_version")) is not int
            or record["schema_version"] != 1):
        raise ValueError("{} is not a schema_version 1 task record".format(path))
    for field in ("record_id", "created_at", "workspace", "source_request", "task_spec"):
        nonempty(record.get(field), field)
    if "thread_id" not in record:
        raise ValueError("record is missing thread_id")
    thread_value(record["thread_id"])
    if expected_thread is not None and record["thread_id"] != expected_thread:
        if record["thread_id"] is None:
            raise ValueError("no thread in record; use read --unthreaded only with a known exact path")
        raise ValueError("record belongs to a different thread; specify its thread explicitly")
    if record.get("recorded_stage") not in STAGES:
        raise ValueError("record has an invalid recorded_stage")
    if record.get("source_kind") not in SOURCE_KINDS:
        raise ValueError("record has an invalid source_kind")
    previous = record.get("supersedes")
    if previous is not None and (not isinstance(previous, str) or not Path(previous).is_absolute()):
        raise ValueError("supersedes must be an absolute record path or null")
    if record.get("task_spec_sha256") != digest(record["task_spec"]):
        raise ValueError("task_spec SHA-256 mismatch: {}".format(path))
    if "record_sha256" in record and record["record_sha256"] != record_digest(record):
        raise ValueError("record SHA-256 mismatch: {}".format(path))
    return raw, record


def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def in_worktree(path):
    # Worktrees and submodules may have a .git file instead of a directory.
    for parent in (path, *path.parents):
        try:
            (parent / ".git").lstat()
        except FileNotFoundError:
            continue
        return True
    return False


def thread_directory(args):
    thread = args.thread or "unknown"
    if args.root is not None:
        directory = Path(args.root).expanduser().resolve() / thread
        check_target = args.command == "create"
    else:
        cwd = Path.cwd()
        directory = (cwd / "output" / "conversation-review").resolve() / thread
        # The target's parents normally include cwd, except for redirected output.
        check_target = in_worktree(directory) or (cwd not in directory.parents and in_worktree(cwd))
        if check_target:
            directory = (Path.home() / ".codex/private/conversation-review").resolve() / thread
    if directory.is_symlink():
        raise ValueError("refusing a symlink as the thread directory")
    if check_target and in_worktree(directory):
        raise ValueError("record directory is inside a Git worktree; use --root outside the worktree")
    return directory


def create_record(args):
    if args.supersedes is not None and args.stage is None:
        raise ValueError("--supersedes requires an explicit --stage; choose the actual recording stage")
    payload = json.load(sys.stdin)
    if not isinstance(payload, dict):
        raise ValueError("stdin must contain a JSON object")
    unknown = set(payload) - {"source_request", "task_spec", "source_kind"}
    if unknown:
        raise ValueError("unsupported input fields: {}".format(", ".join(sorted(unknown))))
    source = nonempty(payload.get("source_request"), "source_request")
    task = nonempty(payload.get("task_spec"), "task_spec")
    source_kind = payload.get("source_kind", "verbatim")
    if source_kind not in SOURCE_KINDS:
        raise ValueError("source_kind must be verbatim, redacted, or summary")
    supersedes = None
    if args.supersedes is not None:
        previous = Path(args.supersedes).expanduser()
        if not previous.is_absolute():
            raise ValueError("--supersedes must be an absolute record path")
        previous = previous.resolve()
        _, prior = load_record(previous, args.thread)
        if prior["thread_id"] != args.thread:
            raise ValueError("superseded record must belong to the current thread")
        supersedes = str(previous)
    now = datetime.now(timezone.utc)
    record_id = now.strftime("%Y%m%dT%H%M%S.%fZ") + "-" + uuid.uuid4().hex[:12]
    record = {
        "schema_version": 1,
        "record_id": record_id,
        "created_at": now.isoformat(),
        "thread_id": args.thread,
        "workspace": str(Path.cwd().resolve()),
        "recorded_stage": args.stage or "before_execution",
        "supersedes": supersedes,
        "source_request": source,
        "source_kind": source_kind,
        "task_spec": task,
        "task_spec_sha256": digest(task),
    }
    record["record_sha256"] = record_digest(record)
    directory = thread_directory(args)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / (record_id + ".json")
    descriptor, temporary = tempfile.mkstemp(prefix=".task-record-", dir=str(directory))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(record, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        _, saved = load_record(Path(temporary), args.thread)
        if saved != record:
            raise ValueError("saved record differs from input: {}".format(path))
        # Publish only verified files. A collision must leave the old record intact.
        os.link(temporary, str(path))
    finally:
        os.unlink(temporary)
    _, saved = load_record(path, args.thread)
    if saved != record:
        raise ValueError("published record differs from input: {}".format(path))
    if args.brief:
        saved = {key: saved[key] for key in ("recorded_stage", "source_kind", "task_spec")}
    emit({"path": str(path), "record": saved})


def read_record(args):
    path = Path(args.path).expanduser()
    if (args.legacy or args.unthreaded) and not path.is_absolute():
        raise ValueError("an absolute record path is required for this read mode")
    path = path.resolve()
    if args.legacy:
        if not args.thread or path.parent.name != args.thread:
            raise ValueError("legacy reads require the known thread's own directory")
        raw, record = read_json(path)
        if not is_legacy(record):
            raise ValueError("expected a three-field legacy record")
        print("Legacy record: no embedded thread, stage, timestamp or checksum.", file=sys.stderr)
    else:
        raw, record = load_record(path, None if args.unthreaded else args.thread)
        if args.unthreaded and record["thread_id"] is not None:
            raise ValueError("--unthreaded requires a record with thread_id null")
    sys.stdout.buffer.write(raw.encode("utf-8"))


def record_time(value):
    # Compare instants, including older UTC 'Z' values on Python 3.7.
    try:
        stamp = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
        if stamp.tzinfo is not None:
            return stamp.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        pass
    raise ValueError("invalid created_at or missing time zone")


def list_records(args):
    if args.thread is None:
        raise ValueError("thread is unavailable; use read with an exact record path")
    directory = thread_directory(args)
    query = args.query.casefold()
    entries = []
    valid = []
    for path in sorted(directory.glob("*.json")):
        try:
            if path.is_symlink() or not path.is_file():
                raise ValueError("expected a regular record file")
            _, record = load_record(path, args.thread)
            timestamp = record_time(record["created_at"])
        except (OSError, ValueError, RecursionError) as error:
            entries.append({"path": str(path), "error": str(error)})
            continue
        if args.initial_only and record.get("supersedes"):
            continue
        if query and query not in record["source_request"].casefold() and query not in record["task_spec"].casefold():
            continue
        entry = {
            "path": str(path),
            "record_id": record["record_id"],
            "created_at": record["created_at"],
            "recorded_stage": record["recorded_stage"],
            "supersedes": record.get("supersedes"),
        }
        if not args.no_preview:
            entry["source_request_excerpt"] = record["source_request"][:120]
        entries.append(None)
        valid.append((timestamp, record["record_id"], str(path), entry))
    # Preserve diagnostic positions without using filenames to select recent records.
    valid.sort(key=lambda row: row[:3])
    keep_from = len(valid) - args.limit if args.limit else 0
    matches = iter(row[3] if i >= keep_from else None for i, row in enumerate(valid))
    ordered = (item if item is not None else next(matches) for item in entries)
    emit([item for item in ordered if item is not None])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "read", "list"):
        command = commands.add_parser(name)
        command.add_argument("--thread", default=os.environ.get("CODEX_THREAD_ID") or None,
                             help="thread ID; defaults to CODEX_THREAD_ID")
        if name in ("create", "list"):
            command.add_argument("--root", help="record root; default ./output/conversation-review "
                                 "or ~/.codex/private/conversation-review in Git worktrees")
        if name == "create":
            command.add_argument("--brief", action="store_true",
                                 help="return the verified task, stage, source kind and path only")
            command.add_argument("--stage", choices=STAGES,
                                 help="defaults to before_execution; required with --supersedes")
            command.add_argument("--supersedes", help="absolute path of an earlier task record")
        if name == "read":
            command.add_argument("path", help="exact record path")
            mode = command.add_mutually_exclusive_group()
            mode.add_argument("--legacy", action="store_true",
                              help="read a known unverified three-field file in this thread directory")
            mode.add_argument("--unthreaded", action="store_true",
                              help="read only an exact v1 record with a null thread ID")
        if name == "list":
            command.add_argument("--initial-only", action="store_true",
                                 help="exclude revisions before applying query and limit")
            command.add_argument("--no-preview", action="store_true",
                                 help="omit request excerpts from the result")
            command.add_argument("--limit", type=positive_integer,
                                 help="return the most recent N valid matches in original order; errors stay visible")
            command.add_argument("--query", default="",
                                 help="case-insensitive substring in source_request or task_spec; errors stay visible")
    args = parser.parse_args()
    try:
        args.thread = thread_value(args.thread)
        if args.command == "create":
            os.umask(0o077)
        {"create": create_record, "read": read_record, "list": list_records}[args.command](args)
    except (OSError, ValueError, RecursionError) as error:
        print("task_record: {}".format(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
