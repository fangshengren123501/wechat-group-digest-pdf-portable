#!/usr/bin/env python3
import argparse
from datetime import datetime, time
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


RECORD = re.compile(r"\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}(?::\d{2})?)\] (.*)", re.DOTALL)
NON_TEXT_TYPES = (
    "[\u56fe\u7247]", "[\u89c6\u9891]", "[\u8bed\u97f3]", "[\u8868\u60c5]",
    "[\u7cfb\u7edf]", "[\u64a4\u56de]", "[\u540d\u7247]", "[\u4f4d\u7f6e]", "[\u901a\u8bdd]",
)
QUOTE_SUFFIX = re.compile(r"\r?\n[ \t]+\u21b3 ")
SOURCE_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
CONTACT_LOOKUP_LIMIT = 100


def parse_boundary(value: str, *, end: bool = False) -> datetime:
    for fmt in (SOURCE_TIME_FORMAT, "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(value, fmt)
        except ValueError:
            continue
        if end and fmt == "%Y-%m-%d":
            return datetime.combine(parsed.date(), time(23, 59, 59))
        if end and fmt == "%Y-%m-%d %H:%M":
            return parsed.replace(second=59)
        return parsed
    raise ValueError("Use YYYY-MM-DD or YYYY-MM-DD HH:MM[:SS] for dates and times.")


def find_reader(override: str | None) -> str:
    executable = override or os.environ.get("WECHAT_DIGEST_READER")
    if executable:
        path = Path(executable).expanduser()
        if path.is_absolute() and path.is_file() and (os.name != "nt" or path.suffix.lower() == ".exe"):
            return str(path)
        raise ValueError("Use an absolute path to the configured reader executable (.exe on Windows).")

    name, venv_bin = ("wechat-cli.exe", "Scripts") if os.name == "nt" else ("wechat-cli", "bin")
    for entry in os.get_exec_path():
        directory = Path(entry.strip('"'))
        if directory.is_absolute():
            executable = shutil.which(str(directory / name))
            if executable:
                return executable
    standalone = Path.home() / "wechat-cli-tool" / ".venv" / venv_bin / name
    if executable := shutil.which(str(standalone)):
        return executable
    raise ValueError("No configured wechat-cli found. Provide its path with --reader or WECHAT_DIGEST_READER.")


def read_json(executable: str, args: list[str]) -> object:
    try:
        result = subprocess.run(
            [executable, *args], capture_output=True, check=True, timeout=120,
            env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
        )
    except subprocess.TimeoutExpired as error:
        raise ValueError("The local reader timed out. Try a shorter interval or check the reader.") from error
    except (subprocess.CalledProcessError, OSError) as error:
        raise ValueError(
            f"The configured reader could not complete {args[0]}. Check its authorization and data availability."
        ) from error
    try:
        return json.loads(result.stdout.decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("The local reader did not return UTF-8 JSON.") from error


def resolve_group(executable: str, group: str) -> str:
    contacts = read_json(executable, [
        "contacts", f"--query={group}", "--limit", str(CONTACT_LOOKUP_LIMIT), "--format", "json",
    ])
    if not isinstance(contacts, list) or not all(isinstance(row, dict) for row in contacts):
        raise ValueError("Unsupported group-list response from the local reader.")
    if len(contacts) >= CONTACT_LOOKUP_LIMIT:
        raise ValueError("Too many group search results. Specify a more distinctive exact group name.")
    group_ids = {
        row["username"] for row in contacts
        if row.get("nick_name") == group
        and isinstance(row.get("username"), str) and row["username"].endswith("@chatroom")
    }
    if len(group_ids) != 1:
        raise ValueError("Could not identify one group with that exact name. Check for spelling or duplicate groups.")
    return group_ids.pop()


def split_record(row: str, start: datetime, end: datetime) -> tuple[str, str]:
    match = RECORD.fullmatch(row)
    if match is None:
        raise ValueError("The installed reader returned an unsupported history format.")
    timestamp, message = match.groups()
    recorded_at = parse_boundary(timestamp)
    # History rendered to the minute can include a boundary minute.
    checked_start = start.replace(second=0) if len(timestamp) == 16 else start
    if not checked_start <= recorded_at <= end:
        raise ValueError("The local reader returned a message outside the requested interval.")

    # The CLI uses contact remarks in formatted sender labels and quote metadata.
    first_line, separator, rest = message.partition("\n")
    _, label_separator, body = first_line.partition(": ")
    if label_separator:
        message = body + separator + rest
    message = QUOTE_SUFFIX.split(message, maxsplit=1)[0].strip()
    if message.startswith(NON_TEXT_TYPES):
        message = ""
    return timestamp, message


def collect_history(executable: str, group: str, start: datetime, end: datetime, limit: int) -> dict:
    group_id = resolve_group(executable, group)
    start_text = start.strftime(SOURCE_TIME_FORMAT)
    end_text = end.strftime(SOURCE_TIME_FORMAT)
    result = read_json(executable, [
        "history", "--start-time", start_text, "--end-time", end_text,
        "--limit", str(limit + 1), "--format", "json", "--", group_id,
    ])
    if not isinstance(result, dict) or result.get("is_group") is not True or result.get("username") != group_id:
        raise ValueError("The history response did not match the selected WeChat group.")
    rows = result.get("messages")
    if not isinstance(rows, list) or not all(isinstance(row, str) for row in rows):
        raise ValueError("The installed reader returned an unsupported history format.")
    if result.get("count") != len(rows):
        raise ValueError("The local reader returned inconsistent message counts.")

    parsed = [split_record(row, start, end) for row in rows]
    parsed.sort(key=lambda entry: entry[0])
    selected = parsed[-limit:]
    messages = [{"time": timestamp, "text": message} for timestamp, message in selected if message]
    return {
        "group": group,
        "requested_start": start_text,
        "requested_end": end_text,
        "first_returned": selected[0][0] if selected else None,
        "last_returned": selected[-1][0] if selected else None,
        "returned": len(selected),
        "readable": len(messages),
        "limit_reached": len(rows) > limit,
        "source_reported_errors": bool(result.get("failures")),
        "messages": messages,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Read a named group using a preconfigured local WeChat reader.")
    parser.add_argument("--group", required=True, help="Exact WeChat group name")
    parser.add_argument("--start", required=True, help="Interval start in the reader's local time zone")
    parser.add_argument("--end", required=True, help="Interval end in the reader's local time zone")
    parser.add_argument("--output", required=True, type=Path, help="New local JSON file")
    parser.add_argument("--reader", help="Absolute path to a preconfigured wechat-cli executable")
    parser.add_argument("--max-messages", type=int, default=5000)
    args = parser.parse_args()

    try:
        group = args.group.strip()
        if not group or not 1 <= args.max_messages <= 20000 or args.output.suffix.lower() != ".json":
            raise ValueError("Provide an exact group name, a JSON output, and a limit from 1 to 20000.")
        start, end = parse_boundary(args.start), parse_boundary(args.end, end=True)
        if start > end:
            raise ValueError("The start of the interval must not be later than its end.")
        if args.output.exists():
            raise ValueError("The output already exists. Choose a new filename.")
        data = collect_history(find_reader(args.reader), group, start, end, args.max_messages)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            json.dump(data, output, ensure_ascii=False, indent=2)
            output.write("\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not read group history: {error}\n")

    print(json.dumps({key: value for key, value in data.items() if key not in {"messages", "group"}}))


if __name__ == "__main__":
    main()
