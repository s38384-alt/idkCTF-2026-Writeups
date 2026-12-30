#!/usr/bin/env python3
"""Recover the Cookie Jar private key from output.txt and decrypt ct."""

import ast
import hashlib
import sys

from fpylll import CVP, IntegerMatrix, LLL

P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (
    0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
)
NONCE_BOUND = 1 << 192


def point_add(left, right):
    if left is None:
        return right
    if right is None:
        return left
    if left[0] == right[0] and (left[1] + right[1]) % P == 0:
        return None
    if left == right:
        slope = 3 * left[0] * left[0] * pow(2 * left[1], -1, P) % P
    else:
        slope = (right[1] - left[1]) * pow(right[0] - left[0], -1, P) % P
    x = (slope * slope - left[0] - right[0]) % P
    return x, (slope * (left[0] - x) - left[1]) % P


def point_mul(scalar, point):
    result = None
    while scalar:
        if scalar & 1:
            result = point_add(result, point)
        point = point_add(point, point)
        scalar >>= 1
    return result


def read_handout(path):
    public_key = None
    signatures = []
    ciphertext = None
    with open(path, encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if line.startswith("Q = "):
                public_key = ast.literal_eval(line[len("Q = ") :])
            elif line.startswith("sig = "):
                message, r, s = ast.literal_eval(line[len("sig = ") :])
                signatures.append((message, r, s))
            elif line.startswith("ct = "):
                ciphertext = bytes.fromhex(ast.literal_eval(line[len("ct = ") :]))
    if public_key is None or ciphertext is None or len(signatures) < 3:
        raise ValueError("output.txt must contain Q, at least three signatures, and ct")
    return public_key, signatures, ciphertext


def recover_private_key(public_key, signatures):
    # k_i = a_i*d + b_i (mod N), with 0 <= k_i < 2^192.
    a_values = []
    b_values = []
    for message, r, s in signatures:
        z = int.from_bytes(hashlib.sha256(message).digest(), "big") % N
        s_inverse = pow(s, -1, N)
        a_values.append(r * s_inverse % N)
        b_values.append(z * s_inverse % N)

    count = len(a_values)
    matrix = IntegerMatrix(count + 1, count + 1)
    for i in range(count):
        matrix[i, i] = N * N
        matrix[count, i] = a_values[i] * N
    matrix[count, count] = NONCE_BOUND
    target = [-N * value for value in b_values] + [0]

    LLL.reduction(matrix, delta=0.99)
    vector = CVP.babai(matrix, target)
    if vector[-1] % NONCE_BOUND:
        raise ValueError("Babai did not return a private-key candidate")
    private_key = vector[-1] // NONCE_BOUND
    if not 0 < private_key < N:
        raise ValueError("recovered private key is outside the group order")
    if point_mul(private_key, G) != public_key:
        raise ValueError("recovered private key does not match Q")

    for message, r, s in signatures:
        z = int.from_bytes(hashlib.sha256(message).digest(), "big") % N
        nonce = (z + r * private_key) * pow(s, -1, N) % N
        if nonce >= NONCE_BOUND:
            raise ValueError("recovered nonce exceeds the 192-bit bound")
        nonce_point = point_mul(nonce, G)
        if nonce_point is None or nonce_point[0] % N != r:
            raise ValueError("recovered nonce does not reproduce r")
        if pow(nonce, -1, N) * (z + r * private_key) % N != s:
            raise ValueError("recovered nonce does not reproduce s")
    return private_key


def main():
    if len(sys.argv) != 2:
        print("usage: python3 solve.py <output.txt>", file=sys.stderr)
        return 2
    try:
        public_key, signatures, ciphertext = read_handout(sys.argv[1])
        private_key = recover_private_key(public_key, signatures)
        key = hashlib.sha256(private_key.to_bytes(32, "big")).digest()
        stream = hashlib.shake_256(key).digest(len(ciphertext))
        plaintext = bytes(a ^ b for a, b in zip(ciphertext, stream))
        if not (plaintext.startswith(b"idk{") and plaintext.endswith(b"}")):
            raise ValueError("decryption did not produce a flag-shaped plaintext")
    except Exception as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    print(f"signatures used: {len(signatures)}", file=sys.stderr)
    print(f"recovered d = {private_key:#x}", file=sys.stderr)
    print("dG == Q: True", file=sys.stderr)
    print(f"nonces below 2^192: {len(signatures)}/{len(signatures)}", file=sys.stderr)
    print(f"decoded length: {len(plaintext)} bytes", file=sys.stderr)
    print(f"decoded sha256: {hashlib.sha256(plaintext).hexdigest()}", file=sys.stderr)
    sys.stdout.buffer.write(plaintext + b"\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
