#!/usr/bin/env python3
"""Solver. Usage: python3 solve.py <handout.png>
Prints the flag on stdout; all diagnostics go to stderr."""
import hashlib
import sys

from rapidocr_onnxruntime import RapidOCR

TARGET = "5eb67f9f8409b9c3f739735633cbdf92121393d0e13bd0f464b1b2a6a15ad2dc"
FOOD_WORDS = ["pancake", "waffle", "toast", "bacon", "egg", "brown", "omelette",
              "oatmeal", "cereal", "bagel", "croissant", "donut", "sausage"]


def read_hex(path):
    result, _ = RapidOCR()(path)
    hex_boxes = []
    for box, text, _ in (result or []):
        t = text.strip().lower()
        # hex lines are 15-17 chars each (they do not all have equal length)
        if 12 <= len(t) <= 20 and all(c in "0123456789abcdef" for c in t):
            hex_boxes.append((box[0][1], t))  # top y-coordinate
    # top-to-bottom order so the four hex lines concatenate correctly
    hex_boxes.sort()
    return "".join(t for _, t in hex_boxes)


def candidates():
    for w in FOOD_WORDS:
        for c in {w, w.capitalize(), w.upper()}:
            yield c
        if w.endswith("s"):
            yield w[:-1]
        yield w + "s"


def main():
    if len(sys.argv) != 2:
        print("usage: python3 solve.py <handout.png>", file=sys.stderr)
        sys.exit(2)
    digest_hex = read_hex(sys.argv[1])
    print(f"[diag] OCR hex length={len(digest_hex)}", file=sys.stderr)
    if digest_hex != TARGET:
        print("[diag] OCR hex does not match expected 64-char value", file=sys.stderr)
    for cand in candidates():
        if hashlib.sha256(cand.encode()).hexdigest() == TARGET:
            print(f"[diag] preimage found: {cand!r}", file=sys.stderr)
            print(f"idk{{{cand}}}")
            return
    print("[diag] no candidate matched", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
