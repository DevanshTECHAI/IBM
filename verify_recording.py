r"""Check a saved Flight Recorder file. Run it from the repository folder:

    .\.venv\Scripts\python verify_recording.py flight-recorder.jsonl

It says whether the chain is intact, and prints the chain's final hash. Keep
that hash somewhere else (an email, a ticket): it also shows if entries were
cut off the end.
"""

import sys

from assistant.recorder import load, render, verify


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "flight-recorder.jsonl"
    entries = load(path)
    bad = verify(entries)
    if bad is None:
        print(f"INTACT   {len(entries)} entries, chain head {entries[-1]['hash'][:16]}...")
        return 0
    print(f"TAMPERED entry {bad} does not match its fingerprint.")
    print()
    print(render(entries[bad : bad + 1]).splitlines()[0])
    return 1


if __name__ == "__main__":
    sys.exit(main())
