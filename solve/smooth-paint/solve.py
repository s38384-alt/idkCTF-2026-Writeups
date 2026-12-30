#!/usr/bin/env python3
"""Recover the Smooth_Paint flag from output.txt.

Usage: python3 solve.py output.txt
Diagnostics go to stderr; stdout contains only the recovered flag.
"""

import hashlib
import math
import random
import re
import sys
from pathlib import Path

import sympy
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad

try:
    import gmpy2
except ImportError:  # The pure-Python fallback is slower but functional.
    gmpy2 = None


def log(message):
    print(message, file=sys.stderr, flush=True)


def read_handout(path):
    text = Path(path).read_text()

    def grab(name):
        match = re.search(rf"{name}\s*=\s*(\d+)", text)
        if not match:
            raise ValueError(f"missing {name}")
        return int(match.group(1))

    ciphertext_match = re.search(
        r'ciphertext\s*=\s*"([0-9a-fA-F]+)"', text
    )
    if not ciphertext_match:
        raise ValueError("missing ciphertext")
    return (
        grab("modulus"),
        grab("g"),
        grab("A"),
        grab("B"),
        bytes.fromhex(ciphertext_match.group(1)),
    )


def product(factors):
    result = 1
    for prime, exponent in factors.items():
        result *= prime**exponent
    return result


def factor_recursive(n, depth=0):
    """Factor n without treating an unfactored composite as a prime."""
    n = int(n)
    if n == 1:
        return {}
    if sympy.isprime(n):
        return {n: 1}
    if depth > 12:
        raise RuntimeError("factorization recursion is too deep")

    # These limits are sufficient for the handout's small factors and
    # leave the remaining composite cofactors to the next recursive call.
    for limit in (10**7, 10**8):
        try:
            partial = sympy.factorint(n, limit=limit)
        except Exception:
            continue
        if not partial or (set(partial) == {n} and partial[n] == 1):
            continue

        factors = {}
        complete = True
        for prime, exponent in partial.items():
            prime = int(prime)
            exponent = int(exponent)
            if prime == n and not sympy.isprime(n):
                complete = False
                break
            if sympy.isprime(prime):
                factors[prime] = factors.get(prime, 0) + exponent
            else:
                subfactors = factor_recursive(prime, depth + 1)
                for subprime, subexponent in subfactors.items():
                    factors[subprime] = factors.get(subprime, 0) + exponent * subexponent
        if complete and product(factors) == n:
            return factors

    # ECM is a fallback for a cofactor that trial division did not split.
    try:
        from sympy.ntheory import factor_ as factor_

        parts = factor_.ecm(n, B1=20000, B2=200000, max_curve=400, seed=12345)
        factors = {}
        for prime in parts:
            prime = int(prime)
            if sympy.isprime(prime):
                factors[prime] = factors.get(prime, 0) + 1
            else:
                for subprime, subexponent in factor_recursive(prime, depth + 1).items():
                    factors[subprime] = factors.get(subprime, 0) + subexponent
        if product(factors) == n:
            return factors
    except Exception as exc:
        raise RuntimeError(f"could not factor {n.bit_length()}-bit cofactor") from exc
    raise RuntimeError(f"could not factor {n.bit_length()}-bit cofactor")


def bsgs(base, target, modulus, order):
    """Baby-step/giant-step for the small prime-order subgroups."""
    width = math.isqrt(order) + 1
    table = {}
    value = 1
    for exponent in range(width):
        if value not in table:
            table[value] = exponent
        value = value * base % modulus

    giant_step = pow(base, -width, modulus)
    gamma = target
    for giant_exponent in range(width + 1):
        baby_exponent = table.get(gamma)
        if baby_exponent is not None:
            candidate = giant_exponent * width + baby_exponent
            if candidate < order and pow(base, candidate, modulus) == target:
                return candidate
        gamma = gamma * giant_step % modulus
    raise RuntimeError("BSGS did not find a residue")


def rho_python(alpha, beta, modulus, order):
    """Pollard rho with the invariant x = alpha^a * beta^b."""
    for attempt in range(1, 9):
        a = random.randrange(order)
        b = random.randrange(order)
        x = pow(alpha, a, modulus) * pow(beta, b, modulus) % modulus
        y = x
        aa, bb = a, b
        for iteration in range(1, 100_000_001):
            partition = x % 3
            if partition == 0:
                x = x * x % modulus
                a, b = 2 * a % order, 2 * b % order
            elif partition == 1:
                x = x * alpha % modulus
                a = (a + 1) % order
            else:
                x = x * beta % modulus
                b = (b + 1) % order

            for _ in range(2):
                partition = y % 3
                if partition == 0:
                    y = y * y % modulus
                    aa, bb = 2 * aa % order, 2 * bb % order
                elif partition == 1:
                    y = y * alpha % modulus
                    aa = (aa + 1) % order
                else:
                    y = y * beta % modulus
                    bb = (bb + 1) % order

            if x == y:
                denominator = (b - bb) % order
                if denominator:
                    candidate = (aa - a) * pow(denominator, -1, order) % order
                    if pow(alpha, candidate, modulus) == beta:
                        return candidate
                break
            if iteration % 5_000_000 == 0:
                log(f"rho attempt {attempt}: {iteration} iterations")
    raise RuntimeError("Pollard rho did not find a verified residue")


def rho_gmpy(alpha, beta, modulus, order):
    """GMP-backed version of the same verified Pollard-rho walk."""
    p = gmpy2.mpz(modulus)
    alpha = gmpy2.mpz(alpha)
    beta = gmpy2.mpz(beta)
    for attempt in range(1, 9):
        a = random.randrange(order)
        b = random.randrange(order)
        x = (gmpy2.powmod(alpha, a, p) * gmpy2.powmod(beta, b, p)) % p
        y = x
        aa, bb = a, b
        for iteration in range(1, 100_000_001):
            partition = int(x % 3)
            if partition == 0:
                x = (x * x) % p
                a, b = 2 * a % order, 2 * b % order
            elif partition == 1:
                x = (x * alpha) % p
                a = (a + 1) % order
            else:
                x = (x * beta) % p
                b = (b + 1) % order

            for _ in range(2):
                partition = int(y % 3)
                if partition == 0:
                    y = (y * y) % p
                    aa, bb = 2 * aa % order, 2 * bb % order
                elif partition == 1:
                    y = (y * alpha) % p
                    aa = (aa + 1) % order
                else:
                    y = (y * beta) % p
                    bb = (bb + 1) % order

            if x == y:
                denominator = (b - bb) % order
                if denominator:
                    candidate = (aa - a) * pow(denominator, -1, order) % order
                    if gmpy2.powmod(alpha, candidate, p) == beta:
                        return candidate
                break
            if iteration % 5_000_000 == 0:
                log(f"rho attempt {attempt}: {iteration} iterations")
    raise RuntimeError("Pollard rho did not find a verified residue")


def rho_dlog(alpha, beta, modulus, order):
    if gmpy2 is not None:
        return rho_gmpy(alpha, beta, modulus, order)
    return rho_python(alpha, beta, modulus, order)


def crt(residues, moduli):
    total = product({m: 1 for m in moduli})
    value = 0
    for residue, modulus in zip(residues, moduli):
        partial = total // modulus
        value = (value + residue * partial * pow(partial, -1, modulus)) % total
    return value


def solve(handout_path):
    modulus, g, public_a, public_b, ciphertext = read_handout(handout_path)
    log(f"modulus: {modulus.bit_length()} bits")

    factors = factor_recursive(modulus - 1)
    if product(factors) != modulus - 1 or not all(sympy.isprime(q) for q in factors):
        raise RuntimeError("invalid factorization")
    log(f"p-1: {len(factors)} distinct prime factors; largest {max(q.bit_length() for q in factors)} bits")

    order_primes = {}
    for prime, exponent in factors.items():
        removed = 0
        while removed < exponent and pow(
            g, (modulus - 1) // prime ** (removed + 1), modulus
        ) == 1:
            removed += 1
        remaining = exponent - removed
        if remaining:
            order_primes[prime] = remaining
    log("ord(g) factor sizes: " + str(sorted(q.bit_length() for q in order_primes)))

    residues = []
    moduli = []
    for prime, exponent in order_primes.items():
        order = prime**exponent
        gamma = pow(g, (modulus - 1) // order, modulus)
        target = pow(public_a, (modulus - 1) // order, modulus)
        if target == 1:
            residue = 0
        elif order < 2**40:
            residue = bsgs(gamma, target, modulus, order)
        else:
            residue = rho_dlog(gamma, target, modulus, order)
        if pow(gamma, residue, modulus) != target:
            raise RuntimeError(f"unverified residue for {prime}")
        residues.append(residue % order)
        moduli.append(order)
        log(f"residue verified for {prime.bit_length()}-bit factor")

    exponent = crt(residues, moduli)
    if pow(g, exponent, modulus) != public_a:
        raise RuntimeError("CRT result does not reproduce A")
    log("CRT exponent reproduces A")

    secret = pow(public_b, exponent, modulus)
    key = hashlib.sha256(str(secret).encode()).digest()
    padded = AES.new(key, AES.MODE_ECB).decrypt(ciphertext)
    flag = unpad(padded, 16)
    # stdout is deliberately reserved for the flag.
    sys.stdout.buffer.write(flag + b"\n")
    sys.stdout.buffer.flush()


def main():
    if len(sys.argv) != 2:
        log("usage: python3 solve.py output.txt")
        return 2
    try:
        solve(sys.argv[1])
    except Exception as exc:
        log(f"error: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
