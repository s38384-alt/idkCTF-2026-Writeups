#!/usr/bin/env python3
"""Solver for OTP Reuses Time.

Usage:
    python3 solve.py <access.log> <messages.enc> <ntp_drift.csv>

stdout: the flag only.
stderr: diagnostics (derived seed data and a decoded-output fingerprint).
With no arguments, it looks for the handout under challenge/ first,
then in the current directory.
"""
import hashlib
import os
import random
import re
import sys
from datetime import datetime, timezone


def wall_epoch_ms(ts):
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    delta = dt - datetime(1970, 1, 1, tzinfo=timezone.utc)
    return delta.days * 86400000 + delta.seconds * 1000 + delta.microseconds // 1000


def default_paths():
    names = ("access.log", "messages.enc", "ntp_drift.csv")
    if all(os.path.exists(os.path.join("challenge", n)) for n in names):
        return [os.path.join("challenge", n) for n in names]
    return list(names)


def main(argv):
    if len(argv) == 4:
        access_path, messages_path, drift_path = argv[1:4]
    elif len(argv) == 1:
        access_path, messages_path, drift_path = default_paths()
    else:
        print("usage: solve.py <access.log> <messages.enc> <ntp_drift.csv>",
              file=sys.stderr)
        return 2

    # --- NTP drift: fit drift = round(intercept + slope * offset) ---
    rows = []
    with open(drift_path) as f:
        next(f)  # header
        for line in f:
            line = line.strip()
            if line:
                off, drift = line.split(",")
                rows.append((int(off), int(drift)))
    (off0, drift0), (off1, drift1) = rows[0], rows[-1]
    intercept = drift0
    slope = (drift1 - drift0) / (off1 - off0)

    # --- access.log: wall times, mono_ms values, boot_delta ---
    boot_delta = None
    events = []  # (wall_epoch_ms, mono_ms) for the chat POST lines
    with open(access_path) as f:
        for line in f:
            m = re.search(r"boot_delta_ms=([+-]?\d+)", line)
            if m:
                boot_delta = int(m.group(1))
            m = re.search(r"mono_ms=(\d+)", line)
            if m:
                wall_ms = wall_epoch_ms(line.split()[0])
                events.append((wall_ms, int(m.group(1))))
    if boot_delta is None or not events:
        print("error: boot_delta_ms or mono_ms lines not found", file=sys.stderr)
        return 1

    # --- recover the shared boot epoch: wall - drift(mono) - mono ---
    boot_epochs = set()
    drifts = []
    for wall_ms, mono in events:
        drift = round(intercept + slope * mono)
        drifts.append(drift)
        boot_epochs.add(wall_ms - drift - mono)
    if len(boot_epochs) != 1:
        print(f"error: inconsistent boot epochs: {sorted(boot_epochs)}",
              file=sys.stderr)
        return 1
    boot_epoch = boot_epochs.pop()
    seed = boot_epoch + boot_delta
    print(f"boot_epoch_ms={boot_epoch} boot_delta_ms={boot_delta} "
          f"seed_ms={seed} drifts={drifts}", file=sys.stderr)

    # --- decrypt: one Random(seed) stream, consumed sequentially ---
    ciphertexts = []
    with open(messages_path) as f:
        for line in f:
            line = line.strip()
            if line:
                idx, hexs = line.split(":")
                ciphertexts.append((int(idx), bytes.fromhex(hexs)))
    ciphertexts.sort()

    rng = random.Random(seed)
    plaintexts = []
    for _idx, ct in ciphertexts:
        pt = bytes(c ^ rng.randint(0, 255) for c in ct)
        plaintexts.append(pt)

    decoded = b"".join(plaintexts)
    print(f"decoded_bytes={len(decoded)} "
          f"decoded_sha256={hashlib.sha256(decoded).hexdigest()}",
          file=sys.stderr)

    m = re.search(rb"[A-Za-z0-9_]+\{[^}]+\}", decoded)
    if not m:
        print("error: no flag pattern in decoded output", file=sys.stderr)
        return 1
    print(m.group(0).decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
