import hashlib, sys

def log(*a):
    print(*a, file=sys.stderr, flush=True)

PREFIX = "idktheCTF-2026:"
TARGET = "5e90e15538b1c1985c83f6122e0452e9d4227474c2c7114a96c60c3131ad4e9c"

def main():
    for n in range(20_000_001):
        s = f"{PREFIX}{n}"
        if hashlib.sha256(s.encode("ascii")).hexdigest() == TARGET:
            log(f"match at nonce {n}")
            print(s)
            return
    log("no match in range")
    sys.exit(1)

if __name__ == "__main__":
    main()
