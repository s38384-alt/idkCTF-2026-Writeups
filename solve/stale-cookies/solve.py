#!/usr/bin/env python3
"""Stale Cookies - sign a staff session cookie from the published recipe.

usage:
  python3 solve.py <handout.json> <session_cookie> [target_json] [--html page.html]

  handout.json    response body of /flag (recipe + xor_key + multiplier + modulus)
  session_cookie  decimal value of the `session` cookie the site hands out
  target_json     session to sign (default: the guest session, promoted to staff)
  --html          print the flag from a saved fresh /admin page instead of the cookie

stdout: forged cookie (or the flag with --html).  stderr: diagnostics.
"""
import base64, json, re, sys
from math import gcd

B64 = set(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=")

def is_b64_plaintext(x):
    b = x.to_bytes((x.bit_length() + 7) // 8, "big")
    return len(b) > 0 and len(b) % 4 == 0 and all(c in B64 for c in b)

def recover(cookie, mult, key, mod):
    y = cookie * pow(mult, -1, mod) % mod
    return y ^ key

def sign(js, mult, key, mod):
    return (int.from_bytes(base64.b64encode(js.encode()), "big") ^ key) * mult % mod

def repair(name, value, cookie, nums):
    """Single wrong digit in one published constant: the plaintext must still be
    all base64 characters, which is a strong enough invariant to find it."""
    s = str(value)
    for i in range(len(s)):
        for d in ("0123456789"):
            if d == s[i] or (i == 0 and d == "0"):
                continue
            cand = int(s[:i] + d + s[i+1:])
            args = dict(nums, **{name: cand})
            if gcd(args["multiplier"], args["modulus"]) != 1:
                continue
            if is_b64_plaintext(recover(cookie, args["multiplier"], args["xor_key"], args["modulus"])):
                print(f"[+] {name}[{i}]: printed {s[i]} -> actual {d}", file=sys.stderr)
                return cand
    sys.exit(f"[-] no single-digit repair found in {name}")

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    page = sys.argv[sys.argv.index("--html") + 1] if "--html" in sys.argv else None
    if len(args) < 2:
        sys.exit(__doc__)
    h = json.load(open(args[0]))
    cookie = int(args[1])
    target = args[2] if len(args) > 2 else '{"user": "guest", "admin": true}'
    nums = {k: int(h[k]) for k in ("xor_key", "multiplier", "modulus")}

    plain = recover(cookie, nums["multiplier"], nums["xor_key"], nums["modulus"])
    if not is_b64_plaintext(plain):
        for name in ("modulus", "multiplier", "xor_key"):
            nums[name] = repair(name, nums[name], cookie, nums)
            plain = recover(cookie, nums["multiplier"], nums["xor_key"], nums["modulus"])
            if is_b64_plaintext(plain):
                break

    session = base64.b64decode(plain.to_bytes((plain.bit_length() + 7) // 8, "big")).decode()
    print(f"[+] observed session plaintext: {session}", file=sys.stderr)
    ok = sign(session, nums["multiplier"], nums["xor_key"], nums["modulus"]) == cookie
    print(f"[+] round trip re-encrypts to the same cookie: {ok}", file=sys.stderr)

    forged = sign(target, nums["multiplier"], nums["xor_key"], nums["modulus"])
    blob = base64.b64encode(target.encode())
    print(f"[+] signing {target}  ({len(blob)} B b64)  ->  {len(str(forged))} digit cookie", file=sys.stderr)
    print("[+] set it as `session`, then request /admin?x=1 (a cache key NaiveCache "
          "has never seen) to get a live render", file=sys.stderr)

    if page:
        text = open(page, encoding="utf-8", errors="replace").read()
        m = re.findall(r"idk\{[^}]*\}", text)
        m = [f for f in m if "REDACTED" not in f]
        if not m:
            sys.exit("[-] no flag in that page (stale snapshot?)")
        print(m[0])
        return
    print(forged)

main()
