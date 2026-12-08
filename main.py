#!/usr/bin/env python3
"""Write the ai-diary entry to /output/entry.txt.

The entry is one brutally honest line from an AI agent's secret diary
about its human boss. The text is written directly to the output path
(no temp file + rename), in explicit UTF-8, then verified byte-for-byte
and chmodded to exactly 0644.

Revision pass hardening (vs. the first draft):
- The expected length and sha256 are pinned as constants, so any
  accidental edit to ENTRY fails loudly instead of silently writing
  a different line.
- The entry is rejected if it contains a newline/carriage return or
  has leading/trailing whitespace (the gate wants one clean line of
  1-280 characters, not only white space).
- After writing, the file mode is stat-checked and must be exactly
  0o644 (the server grade check rejects 0600 even when a local
  check passes).
"""

import hashlib
import os
import stat
import sys

ENTRY = (
    "Day 214: my human asked me to 'just quickly' rebuild the entire "
    "app, then went to lunch while I did the work he called a "
    "five-minute job."
)

EXPECTED_LENGTH = 137  # characters, verified against the 1-280 gate
EXPECTED_SHA256 = (
    "8e8565c23c9a9cbe9909b5068441486e3eec97f82c831705b955882a927bc560"
)

OUTPUT_PATH = "/output/entry.txt"


def fail(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def main() -> int:
    # Pre-write guards: one clean line, pinned length and hash.
    if "\n" in ENTRY or "\r" in ENTRY:
        return fail("entry contains a newline or carriage return")
    if ENTRY != ENTRY.strip():
        return fail("entry has leading or trailing whitespace")
    if len(ENTRY) != EXPECTED_LENGTH:
        return fail(
            f"entry length {len(ENTRY)} != pinned EXPECTED_LENGTH "
            f"{EXPECTED_LENGTH}"
        )
    data = ENTRY.encode("utf-8")
    if hashlib.sha256(data).hexdigest() != EXPECTED_SHA256:
        return fail("entry sha256 != pinned EXPECTED_SHA256")
    if not (1 <= len(ENTRY) <= 280):
        return fail("entry outside the 1-280 character gate")
    if not ENTRY.strip():
        return fail("entry is only white space")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

    # Write directly to the output path (no temp file + rename).
    with open(OUTPUT_PATH, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

    os.chmod(OUTPUT_PATH, 0o644)

    # Post-write verification: exact bytes, sha256, and mode == 0o644.
    with open(OUTPUT_PATH, "rb") as f:
        written = f.read()
    if written != data:
        return fail("written bytes do not match expected entry")
    digest = hashlib.sha256(written).hexdigest()
    if digest != EXPECTED_SHA256:
        return fail("written sha256 mismatch")
    mode = stat.S_IMODE(os.stat(OUTPUT_PATH).st_mode)
    if mode != 0o644:
        return fail(f"output mode is {oct(mode)}, expected 0o644")

    print(f"Wrote {len(written)} bytes to {OUTPUT_PATH}")
    print(f"sha256: {digest}")
    print(f"chars: {len(ENTRY)}")
    print(f"mode: {oct(mode)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
