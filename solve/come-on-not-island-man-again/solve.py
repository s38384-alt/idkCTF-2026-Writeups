#!/usr/bin/env python3
"""Extract the flag from the Come on.. not Island Man again! PDF handout.

Usage: python3 solve.py <path-to-contracts.pdf>
Flag goes to stdout; all diagnostics go to stderr.
"""
import codecs
import hashlib
import os
import re
import subprocess
import sys
import tempfile

import pymupdf


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: solve.py <contracts.pdf>", file=sys.stderr)
        return 2
    path = sys.argv[1]
    raw = open(path, "rb").read()

    # Page 94 carries the repeating XOR key in a Flate-compressed content stream.
    key = re.search(rb"XOR_KEY\s+([A-Za-z0-9]+)", pymupdf.open(path)[93].get_text().encode()).group(1)
    print(f"xor key: {key.decode()}", file=sys.stderr)

    # Hidden comment between startxref and %%EOF holds the XOR-ed passphrase.
    hidden_hex = re.search(rb"% /Hidden \(([0-9a-fA-F]+)\)", raw).group(1)
    hidden = bytes.fromhex(hidden_hex.decode())
    password = bytes(c ^ key[i % len(key)] for i, c in enumerate(hidden))
    print(f"passphrase: {password.decode()}", file=sys.stderr)

    # 133 bytes appended after %%EOF are GPG symmetric ciphertext (AES256.CFB).
    ciphertext = raw[raw.rindex(b"%%EOF") + 6 :]
    fd, tmp = tempfile.mkstemp(prefix="ctf_payload_", suffix=".gpg")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(ciphertext)
        proc = subprocess.run(
            ["gpg", "--batch", "--pinentry-mode", "loopback",
             "--passphrase-fd", "0", "--decrypt", tmp],
            input=password + b"\n", capture_output=True,
        )
        if proc.stderr:
            sys.stderr.buffer.write(proc.stderr)
        if proc.returncode != 0:
            return 1
        plaintext = proc.stdout.decode().strip()
    finally:
        os.unlink(tmp)

    print(f"plaintext ({len(plaintext)} bytes, sha256 {hashlib.sha256(plaintext.encode()).hexdigest()}): {plaintext}",
          file=sys.stderr)

    # ROT13 on letters, ROT5 on digits (ROT18).
    flag = codecs.decode(plaintext, "rot_13").translate(str.maketrans("0123456789", "5678901234"))
    print(f"flag ({len(flag)} bytes, sha256 {hashlib.sha256(flag.encode()).hexdigest()})", file=sys.stderr)
    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
