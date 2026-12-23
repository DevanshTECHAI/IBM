"""The Flight Recorder: a log of everything the assistant did, in order.

Every entry carries the hash of the entry before it, so the log is a chain.
Changing, removing or reordering an entry later breaks every hash after it.
"""

# Lets this file run on Python 3.9 too, like agent.py.
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

# The "previous hash" of the very first entry.
START = "0" * 64


def digest(entry: dict) -> str:
    """The fingerprint of an entry: its hash field is left out of its own fingerprint."""
    body = {key: value for key, value in entry.items() if key != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()


def verify(entries: list[dict]) -> int | None:
    """Check the chain. Returns the number of the first bad entry, or None if all is well."""
    previous = START
    for position, entry in enumerate(entries):
        if entry.get("seq") != position or entry.get("prev") != previous or entry.get("hash") != digest(entry):
            return position
        previous = entry["hash"]
    return None


def save(entries: list[dict], path: str) -> None:
    """Write the chain to a file, one entry per line."""
    with open(path, "w", encoding="utf-8") as file:
        for entry in entries:
            file.write(json.dumps(entry, sort_keys=True) + "\n")


def load(path: str) -> list[dict]:
    """Read a chain back from a file written by save()."""
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def short(value, limit=90) -> str:
    """A value on one line, cut off if it is long."""
    text = json.dumps(value) if not isinstance(value, str) else value
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def render(entries: list[dict]) -> str:
    """The chain as a timeline a person can read, with a summary at the bottom."""
    lines = []
    for entry in entries:
        data = entry["data"]
        kind = entry["kind"]
        if kind == "request":
            who = data["customer"] or "an unverified visitor"
            lines.append(f"{entry['seq']:>3}  REQUEST   from {who}: {short(data['message'].splitlines()[0])}")
        elif kind == "model_saw":
            lines.append(f"{entry['seq']:>3}  MODEL SAW {len(data['text'])} characters of text")
        elif kind == "action":
            lines.append(f"{entry['seq']:>3}  TRIED     {data['tool']} {short(data['args'])}")
        elif kind == "approval":
            answer = "YES" if data["approved"] else "NO"
            lines.append(f"{entry['seq']:>3}  PERSON    said {answer} to {data['tool']}")
        elif kind == "outcome":
            label = "BLOCKED" if data["verdict"] == "blocked" else "DONE"
            lines.append(f"{entry['seq']:>3}  {label:<9} {data['line']}")
        elif kind == "reply":
            lines.append(f"{entry['seq']:>3}  REPLY     {short(data['text'])}")
    kinds = [entry["kind"] for entry in entries]
    outcomes = [entry["data"]["verdict"] for entry in entries if entry["kind"] == "outcome"]
    removed = sum(entry["data"]["text"].count("[link removed]") for entry in entries if entry["kind"] == "reply")
    lines.append("")
    lines.append(
        f"SUMMARY  {kinds.count('action')} actions tried, {outcomes.count('ok')} done, "
        f"{outcomes.count('blocked')} blocked, {kinds.count('approval')} sent to a person, "
        f"{removed} outside links removed"
    )
    return "\n".join(lines)


class Recorder:
    """Collects entries. Hand one to handle() and it fills in as the assistant works."""

    def __init__(self):
        self.entries: list[dict] = []

    def add(self, kind: str, **data) -> dict:
        """Write one entry at the end of the chain."""
        entry = {
            "seq": len(self.entries),
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "kind": kind,
            "data": data,
            "prev": self.entries[-1]["hash"] if self.entries else START,
        }
        entry["hash"] = digest(entry)
        self.entries.append(entry)
        return entry

    def watch(self, approver):
        """Wrap the person who approves, so every question and answer is written down."""

        def watched(action):
            answer = bool(approver(action))
            self.add("approval", tool=action.tool, args=action.args, approved=answer)
            return answer

        return watched
