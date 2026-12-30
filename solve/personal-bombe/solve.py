#!/usr/bin/env python3
"""Personal_Bombe — decrypt the Enigma handout with the recovered daily key.

The key below is the output of the ring-aware plugboard hill-climb described
in writeup.md (rotor order II-V-I found by the climb; the missing 5th cable
ST exposed by the t<->s error mass of the 4-cable decrypt).

Usage:  python3 solve.py ciphertext.txt
stdout: the flag (and nothing else)
stderr: recovered key, full plaintext, length + SHA-256 fingerprint
"""
import hashlib
import re
import sys

# turnover letters as implemented by py-enigma (the encrypting model):
# rotors II-VIII sit one position earlier than the classic published table
# (F,W,K,A,AN -> E,V,J,Z,ZM); only rotor I matches (Q).
ROTORS = {
    'I':    ('EKMFLGDQVZNTOWYHXUSPAIBRCJ', 'Q'),
    'II':   ('AJDKSIRUXBLHWTMCQGZNPYFVOE', 'E'),
    'III':  ('BDFHJLCPRTXVZNYEIWGAKMUSQO', 'V'),
    'IV':   ('ESOVPZJAYQUIRHXLNFTGKDCMWB', 'J'),
    'V':    ('VZBRGITYUPSDNHLXAWMJQOFECK', 'Z'),
    'VI':   ('JPGVOUMFYQBENHZRDKASXLICTW', 'ZM'),
    'VII':  ('NZJHGRCXMYSWBOUFAIVLPEKQDT', 'ZM'),
    'VIII': ('FKQHTLXOCBJSPDZRAMEWNIUYGV', 'ZM'),
}
REFLECTORS = {
    'A': 'EJMZALYXVBWFCRQUONTSPIKHGD',
    'B': 'YRUHQSLDPXNGOKMIEBFZCWVJAT',
    'C': 'FVPJIAOYEDRZXWGCTKUQSBNMHL',
}

# recovered key: rotors L->R, reflector, Ringstellung, Grundstellung, Stecker
ORDER, UKW = ['II', 'V', 'I'], 'C'
RINGS, POS = 'AMN', 'CRA'
PLUGS = 'BM CL EG HI ST'


def build(order, ukw, rings, pos, plugs):
    fwd = [[ord(c) - 65 for c in ROTORS[n][0]] for n in order]
    inv = [[0] * 26 for _ in order]          # inv[v] = j such that fwd[j] == v
    for i, f in enumerate(fwd):
        for j, v in enumerate(f):
            inv[i][v] = j
    notch = [set(ord(c) - 65 for c in ROTORS[n][1]) for n in order]  # turnover display letters
    refl = [ord(c) - 65 for c in REFLECTORS[ukw]]
    plug = list(range(26))
    for a, b in (pair for pair in plugs.split()):
        a, b = ord(a) - 65, ord(b) - 65
        plug[a], plug[b] = b, a
    return {
        'fwd': fwd, 'inv': inv, 'refl': refl, 'plug': plug,
        'notch': notch,
        'ring': [ord(c) - 65 for c in rings],
        'disp': [ord(c) - 65 for c in pos],              # rotor displays at start
    }


def decrypt(text, k):
    out = []
    d = k['disp'][:]
    for ch in text:
        if not ch.isalpha():
            out.append(ch)                # handout keeps non-letters in place
            continue                      # ...and they never step the rotors
        # standard double-stepping: checks are pre-step, on display letters
        step_m = d[2] in k['notch'][2] or d[1] in k['notch'][1]
        step_l = d[1] in k['notch'][1]
        d[2] = (d[2] + 1) % 26
        if step_m:
            d[1] = (d[1] + 1) % 26
        if step_l:
            d[0] = (d[0] + 1) % 26
        x = k['plug'][ord(ch) - 97]
        for i in (2, 1, 0):               # right -> left, with ring offset
            ki = (d[i] - k['ring'][i]) % 26
            x = (k['fwd'][i][(x + ki) % 26] - ki) % 26
        x = k['refl'][x]
        for i in (0, 1, 2):               # left -> right, back through the rotors
            ki = (d[i] - k['ring'][i]) % 26
            x = (k['inv'][i][(x + ki) % 26] - ki) % 26
        out.append(chr(97 + k['plug'][x]))
    return ''.join(out)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else 'ciphertext.txt'
    ct = open(path).read()
    if ct.endswith('\n'):
        ct = ct[:-1]
    key = build(ORDER, UKW, RINGS, POS, PLUGS)
    pt = decrypt(ct, key).lower()
    flag = re.findall(r'[a-z0-9_]*\{[^}]*\}', pt)[-1]
    print('key: rotors=%s ukw=%s rings=%s pos=%s plugs="%s"'
          % ('-'.join(ORDER), UKW, ','.join(RINGS), ','.join(POS), PLUGS),
          file=sys.stderr)
    print('plaintext: ' + pt, file=sys.stderr)
    print('bytes: %d  sha256: %s'
          % (len(pt), hashlib.sha256(pt.encode()).hexdigest()), file=sys.stderr)
    print(flag)


if __name__ == '__main__':
    main()
