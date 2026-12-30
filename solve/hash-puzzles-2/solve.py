import hashlib, sys

def log(*a):
    print(*a, file=sys.stderr, flush=True)

def prefix9(s):
    return hashlib.sha256(s.encode("ascii")).hexdigest()[:9]

def main():
    LEFT_N = 1 << 20
    table = {}
    for n in range(LEFT_N):
        table.setdefault(prefix9(f"left_{n}"), n)
    log(f"indexed {LEFT_N} left strings")
    for m in range(10_000_000):
        p = prefix9(f"right_{m}")
        n = table.get(p)
        if n is not None:
            a, b = f"left_{n}", f"right_{m}"
            assert prefix9(a) == prefix9(b) and a != b
            log(f"collision on first 9 hex chars: {prefix9(a)}")
            print(f"{a}|{b}")
            return
    log("no collision found")
    sys.exit(1)

if __name__ == "__main__":
    main()
