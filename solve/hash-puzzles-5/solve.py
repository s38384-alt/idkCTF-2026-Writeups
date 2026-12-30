import struct, sys

def log(*a):
    print(*a, file=sys.stderr, flush=True)

K = [
0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2]
H0 = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]

def rotr(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xffffffff

def compress(block, H):
    W = [struct.unpack('>I', block[4*i:4*i+4])[0] for i in range(16)] + [0] * 48
    for t in range(16, 64):
        s0 = rotr(W[t-15], 7) ^ rotr(W[t-15], 18) ^ (W[t-15] >> 3)
        s1 = rotr(W[t-2], 17) ^ rotr(W[t-2], 19) ^ (W[t-2] >> 10)
        W[t] = (W[t-16] + s0 + W[t-7] + s1) & 0xffffffff
    a, b, c, d, e, f, g, h = H
    for t in range(64):
        S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)
        ch = (e & f) ^ ((~e) & g)
        T1 = (h + S1 + ch + K[t] + W[t]) & 0xffffffff
        S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)
        maj = (a & b) ^ (a & c) ^ (b & c)
        T2 = (S0 + maj) & 0xffffffff
        h = g; g = f; f = e; e = (d + T1) & 0xffffffff
        d = c; c = b; b = a; a = (T1 + T2) & 0xffffffff
    return [(x + y) & 0xffffffff for x, y in zip([a, b, c, d, e, f, g, h], H)]

def pad(msg_len):
    k = (55 - msg_len) % 64
    return b'\x80' + b'\x00' * k + struct.pack('>Q', msg_len * 8)

def continue_sha256(state_bytes, data):
    H = [struct.unpack('>I', state_bytes[4*i:4*i+4])[0] for i in range(8)]
    for i in range(0, len(data), 64):
        H = compress(data[i:i+64], H)
    return b''.join(struct.pack('>I', w) for w in H)

def sha256(data):
    return continue_sha256(b''.join(struct.pack('>I', w) for w in H0), data + pad(len(data)))

def forge(secret_len, orig_msg, orig_digest, suffix):
    glue = pad(secret_len + len(orig_msg))
    forged = orig_msg + glue + suffix
    new_digest = continue_sha256(orig_digest, suffix + pad(secret_len + len(forged)))
    return forged, new_digest

def main():
    msg = b'user=guest&role=reader'
    suffix = b'&role=admin'
    target = bytes.fromhex('bc941c85a8ae3a2985a192b054e1d8cb9eaefa3cd2d63a2a230d184196389fd7')

    # sanity: the method reproduces a published worked example
    s = b'super-secret-key-42'
    assert sha256(s + msg).hex() == '91599ee999b8864b616ec6e1e1b9ecee18d4d89be5364e43485769a53eb740aa'
    _, d = forge(len(s), msg, sha256(s + msg), suffix)
    assert d.hex() == '6cfd01b40f888830151ad3f4067189f9d559b2ebbc2cba9b6cd78dcf4ef168af'
    log('worked example reproduced')

    # the forged digest depends only on the original digest and suffix
    for L in range(8, 33):
        f, d = forge(L, msg, target, suffix)
        assert d.hex() == '8df3a8824c6dd88bcf41e20a3c75e8721f9b912231ce81c33f7a96aff4b8943e'
        print(f"{f.hex()}|{d.hex()}")
    log('25 candidates printed (secret length 8..32, in order)')

if __name__ == "__main__":
    main()
