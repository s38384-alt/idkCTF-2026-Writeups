#!/usr/bin/env python3
"""Pentimento (idkCTF, crypto) solver.

    python3 solve.py pentimento.zip [public_photo.png]

The vault was locked with a retouched copy of a public-domain photo that no
longer exists, so the exact pixels cannot be recovered.  They do not have to
be: the stored preview is a deterministic LANCZOS + JPEG(q70) reduction of the
locked picture, so rebuilding it from the public photo shows which tiles the
retouching left alone.  Those tiles give the right fingerprint bytes; the rest
are treated as erasures and the RS(255,200) code does the remaining work
(2*errors + erasures <= 55).

stdout: the flag.  stderr: everything else.
"""
import importlib.util
import io
import os
import sys
import tempfile
import urllib.request
import zipfile

from PIL import Image

PHOTO_URL = ("https://upload.wikimedia.org/wikipedia/commons/8/8d/"
             "Phila_PW%26B_Railroad_Bridge11.png")   # File:Phila PW&B Railroad Bridge11.png
MAX_ERASURES = 55                                   # N - K of RS(255, 200)


def handout_dir(path):
    """Directory holding vault.lock + tilevault.py, given a zip, dir or vault file."""
    if os.path.isdir(path):
        root = path
    elif zipfile.is_zipfile(path):
        root = tempfile.mkdtemp(prefix="pentimento_")
        with zipfile.ZipFile(path) as z:
            z.extractall(root)
    else:
        return os.path.dirname(os.path.abspath(path))
    for d, _, files in os.walk(root):
        if "vault.lock" in files and "tilevault.py" in files:
            return d
    sys.exit(f"no vault.lock + tilevault.py under {path}")


def load_tilevault(d):
    spec = importlib.util.spec_from_file_location("tilevault", os.path.join(d, "tilevault.py"))
    tv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tv)
    return tv


def get_photo(path, tv):
    if path is None:
        path = os.path.join(tempfile.gettempdir(), "pentimento_public_photo.png")
    if not os.path.exists(path):
        print(f"fetching public photo -> {path}", file=sys.stderr)
        req = urllib.request.Request(PHOTO_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as r, open(path, "wb") as f:
            f.write(r.read())
    return tv.open_picture(path)


def main(argv):
    if len(argv) > 2 or (argv and argv[0].startswith("-")):
        sys.exit(__doc__)
    d = handout_dir(argv[0] if argv else "pentimento.zip")
    tv = load_tilevault(d)
    vault = tv.load_vault(os.path.join(d, "vault.lock"))
    photo = get_photo(argv[1] if len(argv) > 1 else None, tv)
    slot = next(s for s in vault["slots"] if s["label"] == "main")
    salt = bytes.fromhex(slot["salt"])
    nonce, sealed = bytes.fromhex(slot["nonce"]), bytes.fromhex(slot["sealed"])
    tag = bytes.fromhex(slot["tag"])

    # 1. which tiles did the retouching touch?  rebuild the preview and diff it
    prev = tv.preview_image(vault).convert("RGB")
    mine = photo.resize(prev.size, Image.LANCZOS)
    buf = io.BytesIO()
    mine.save(buf, "JPEG", quality=70)
    mine = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    a, b = mine.tobytes(), prev.tobytes()
    tw, th = prev.width // 17, prev.height // 15
    score = []
    for r in range(15):
        for c in range(17):
            n = 0
            for y in range(r * th, (r + 1) * th):
                row = y * prev.width * 3
                for x in range(c * tw, (c + 1) * tw):
                    i = row + x * 3
                    if max(abs(a[i] - b[i]), abs(a[i + 1] - b[i + 1]), abs(a[i + 2] - b[i + 2])) > 8:
                        n += 1
            score.append(n)

    # 2. erase the least reliable tiles, Berlekamp-Welch the rest, check the tag
    noisy = tv._xor(bytes.fromhex(slot["helper"]), tv.fingerprint(photo, salt))
    order = sorted(range(255), key=lambda i: score[i])
    for s in range(MAX_ERASURES + 1):
        keep = sorted(order[:255 - s])
        msg = tv.bw_decode([tv.XS[i] for i in keep], bytes(noisy[i] for i in keep), tv.K)
        if msg is None:
            continue
        key = tv._key(salt, msg)
        if tv.hmac.compare_digest(tv._tag(key, nonce, sealed), tag):
            changed = sum(1 for i in range(255) if tv.rs_encode(msg)[i] != noisy[i])
            print(f"opened main slot with {s} erasures "
                  f"({changed} tiles differ from the public photo)", file=sys.stderr)
            sys.stdout.write(tv._xor(sealed, tv._stream(key, nonce, len(sealed))).decode() + "\n")
            return 0
    print("main slot did not open", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
