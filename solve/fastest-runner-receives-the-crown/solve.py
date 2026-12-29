#!/usr/bin/env python3
"""idktheCTF 2026 - misc/forensics - "The fastest runner receives the crown".

Handout: a list of 23 integers. They are Run 3 achievement IDs; the first letter
of each achievement name spells the message, and the platform flag format
(idk{...}) tells you how to wrap it.

Usage:
    python3 solve.py [numbers ...]            # prints the flag on stdout
    python3 solve.py --verify-data DIR [...]  # also re-derive the ID->name table
                                              # from the shipped game files in DIR
                                              # (DIR = folder with json/ and
                                              # achievements_init.js)

stdout = flag only. Everything else (mapping, lengths, hashes, verification)
goes to stderr.
"""
import glob
import hashlib
import json
import os
import re
import sys

HANDOUT = [22, 25, 18, 16, 2302, 2001, 2302, 27, 2, 32, 24, 0, 1, 21, 23, 10, 12, 4, 3, 2302, 2004, 13, 28]

# id -> achievement name, read straight out of the HTML5 build at
# https://player03.com/run/3/beta/ : text/content/*/*Achieve*.json for the
# level achievements, and Achievements.init() inside Run3.js for the universal
# ones (ids 0-10, 22, 23 are in no JSON at all).
ACHIEVEMENTS = {
    22: "I Would Bounce 500 More",
    25: "Dodge the Squares",
    18: "Keep It Simple",
    16: "Right Is Wrong",
    2302: "Electrophobia",
    2001: "Violation of Common Sense",
    27: "Ramping Up",
    2: "Slipping and Sliding to Victory",
    32: "Isn't That Cheating?",
    24: "Narrow Focus",
    0: "Galactic Vandalism",
    1: "Boldly Gone",
    21: "Saved by His Noodly Light",
    23: "Falling to Pieces",
    10: "Unlimited Endurance",
    12: "Coming Full Circle",
    4: "A Journey of 1000 Light-Years",
    3: "Thoroughly Lost",
    2004: "Dark Is Not Evil",
    13: "Just Being Thorough",
    28: "Straight Forward",
}

FLAG_PREFIX = "idk"
WORDS = ["REVERSING", "BSFUCATED", "JS"]  # word split of the message body


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    raise SystemExit(2)


def log(msg):
    print(msg, file=sys.stderr)


def verify_data(root):
    """Re-derive ACHIEVEMENTS from the game files and compare with the embedded table."""
    table = {}
    for path in sorted(glob.glob(os.path.join(root, "json", "*Achieve*.json"))):
        with open(path, encoding="utf-8") as fh:
            for entry in json.load(fh):
                table[entry["id"]] = entry["name"]
    init_path = os.path.join(root, "achievements_init.js")
    if not os.path.exists(init_path):
        die(f"missing {init_path}")
    with open(init_path, encoding="utf-8") as fh:
        init = fh.read()
    for m in re.finditer(r"new _0x40cbe2\((0x[0-9a-f]+)\s*,\s*['\"]([^'\"]+)['\"]", init):
        table[int(m.group(1), 16)] = m.group(2).replace("\\x20", " ")

    log(f"[verify] achievements in build : {len(table)}")
    bad = [i for i in ACHIEVEMENTS if table.get(i) != ACHIEVEMENTS[i]]
    log(f"[verify] table mismatches       : {len(bad)} {bad}")
    if bad:
        die("embedded table does not match the shipped game data")


def main(argv):
    verify_root = None
    if argv and argv[0] == "--verify-data":
        if len(argv) < 2:
            die("--verify-data needs a directory")
        verify_root, argv = argv[1], argv[2:]

    try:
        nums = [int(a, 0) for a in argv] if argv else HANDOUT
    except ValueError:
        die("all arguments must be integers (achievement ids)")

    unknown = [n for n in nums if n not in ACHIEVEMENTS]
    if unknown:
        die(f"achievement ids not in the build: {unknown}")

    if verify_root:
        verify_data(verify_root)

    for pos, n in enumerate(nums, 1):
        name = ACHIEVEMENTS[n]
        log(f"{pos:2d}. {n:>4}  {name:<32} {name[0]}")

    message = "".join(ACHIEVEMENTS[n][0] for n in nums)
    log(f"[*] message  : {message}  (len {len(message)})")
    if len(message) != 23:
        die("unexpected message length - handout changed?")

    body = message[len(FLAG_PREFIX):]
    if "".join(WORDS) != body:
        die(f"word split {WORDS} does not reproduce the body {body!r}")

    flag = f"{FLAG_PREFIX.lower()}{{{'_'.join(WORDS)}}}"
    log(f"[*] body     : {body} -> {'_'.join(WORDS)}")
    log(f"[*] flag len : {len(flag)}")
    log(f"[*] flag sha256: {hashlib.sha256(flag.encode()).hexdigest()}")
    print(flag)


if __name__ == "__main__":
    main(sys.argv[1:])
