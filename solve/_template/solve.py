#!/usr/bin/env python3
"""Solver template.

Contract (so any reader — including future you — can rerun it):
  * input:  the handout path as argv[1] (or the service address for
            pwn/web), nothing hardcoded from your machine;
  * output: exactly the flag on stdout, diagnostics on stderr;
  * deps:   stdlib only unless listed in solve/<slug>/requirements.txt;
  * deterministic: fixed seeds / no wall-clock dependence,
            or the seed is printed so a run can be repeated.
"""
import sys


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} <handout>")
    handout = sys.argv[1]
    # TODO: solve here. Print only the flag on stdout.
    print(f"flag{{...}}  # TODO from {handout}")


if __name__ == "__main__":
    main()
