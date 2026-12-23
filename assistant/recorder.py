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
