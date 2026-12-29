# Notes — entropy

Live working notes. Everything here gets promoted into `writeup.md`
after the solve; keep the dead ends, they are the useful part.

## Metadata snapshot

- Category: Forensics / Misc (board category: forensics) · Points: 500 (dynamic at solve time unknown)
- Author: Zemi
- Flag format: `idk{...}`
- Style chosen: dossier — staged investigative solve (capture → RS →
  rANS → amber profile), not a short terminal sequence
- Handout: network capture (pcapng ~312 MB); heavy intermediates from
  the original investigation were deleted after the solve, so there
  is currently no runnable solver in solve/entropy/ — this draft is
  an analysis writeup unless the artifacts are rebuilt

## Distilled solve (promote into writeup.md, then delete this section)

# entropy — idktheCTF 2026 writeup

Category: Forensics / Misc · Points: 500 · Author: Zemi
Flag: `idk{f1ea423f8c85080a7ad882fe6e97bc91772a4953b4193e3779641f66319ac507}`

> Information cannot be destroyed. At least, that's what the researchers
> told us before their archival system failed. The original dataset is
> gone. The compression dictionary is gone. The storage nodes are no
> longer operational. All that remains is an incomplete network capture.
> Perhaps they were right.

## Short version

The pcap contains a full storage system: control traffic, snapshot
metadata, a manifest, and four bulk storage streams to port 4600
(67,766,948 bytes each after TCP-sequence reassembly). The main file
`series.bin` was RS-coded GF(2^8)/0x11d, k=4, n=6; shards 0,1,4,5 were
sent, so missing shards 2 and 3 were recovered from parity. The
dictionary object (id 65535, 130 bytes) was recovered the same way.
Then: decode the 12-bit rANS (`rans12-pairdict-v1`), expand pair
tokens, interpret with the **amber** profile (channel-major, ENTROPY2,
int32 big-endian), reverse predictor + Walsh–Hadamard transform
(chunks of 256, correct order/scaling), build the canonical amber
dataset, and SHA-256 it. **That hash is the flag body.**

## Path

1. pcapng census: 370,067 packets, ~312 MB, four bulk TCP/4600 streams.
2. Reassemble streams by TCP sequence order; parse EA framing
   (magic `EA`, type byte, BE field/sequence/length, payload, CRC).
   Per stream: 0x21 metadata ×1, 0x20 ledger ×5, 0x31 manifest
   fragments ×66, 0x40 shard frames ×30,702.
3. Metadata gives RS parameters `k=4, n=6`, parity rows
   `[[1,1,1,1],[1,2,3,4]]`, sent shards `[0,1,4,5]`, predictor
   `[2,-1]` with initials `[0,0]`, transform `walsh-hadamard-v1`,
   chunk 256, `sample_count = 67,108,864`, `channel_count = 3`.
4. Manifest (66 fragments concatenated): `/science/series.bin`,
   size 251,502,128, `file_sha256`
   `d2c1f3edee8ab6a6dc2bf483b31a3f3779966604cbc2032cd2ef6ab6c590085f`,
   30,701 extents of 8192 bytes (last 7728).
5. RS recovery in GF(256), poly 0x11d: with
   `A = p4 ^ d0 ^ d1`, `B = p5 ^ d0 ^ 2*d1`,
   `d2 = (4*A ^ B)/7`, `d3 = (B ^ 3*A)/7` (field division).
   Joined `d0|d1|d2|d3` per block rebuilds `series.bin`;
   SHA-256 matches the manifest exactly. Same method recovers the
   130-byte dictionary object 65535.
6. `series.bin` header `EFC1`: decoded_len 805,306,373,
   token_len (symbols) 813,431,010, stream_len 251,501,600,
   256×u16be frequencies summing to 4096, initial rANS state
   466,829,079 at offset 528, stream from offset 532.
7. rANS decode (12-bit slots, renormalize at lower bound 8,388,608):
   first 4 symbols = token count 406,715,503
   (`4 + 2*406,715,503 = 813,431,010` symbols). Tokens <256 are
   literals; 256–320 expand via the dictionary pairs (64 pairs).
   Result: 805,306,373 expanded bytes, 0 bad tokens, exact EOF.
   That is a 5-byte framing header
   (`u32be(67108864) + u8(3)`) plus 201,326,592 int32 samples
   (3 × 67,108,864 × 4 = 805,306,368 bytes).
8. Amber profile: channel-major (all of channel 0, then 1, then 2),
   `ENTROPY2`, signed int32 big-endian. Cobalt (sample-major,
   ENTROPY1, LE) is the decoy; profile selection is the latest
   activation before the snap-17 seal.
9. Reverse the predictor
   (`x[i] = residual[i] + 2*x[i-1] - x[i-2]`, initials [0,0],
   per channel) and the Walsh–Hadamard transform (inverse FWHT per
   256-sample chunk, with chunk handling/scaling matching the
   format), in the correct order.
10. Build the canonical amber dataset (`ENTROPY2` + channel-major
    int32BE samples) and SHA-256 it:

```
f1ea423f8c85080a7ad882fe6e97bc91772a4953b4193e3779641f66319ac507
```

## Flag

```
idk{f1ea423f8c85080a7ad882fe6e97bc91772a4953b4193e3779641f66319ac507}
```

## Workspace note

The heavy intermediates from the original investigation (capture,
reassembled streams, coded/plaintext/signal binaries, search outputs)
were deleted after the solve. Retained here are the writeup files
only: this file, `REPORT.md`, `REASSESSMENT.md`, `CLEANUP.md`, and the
reusable `ctf-writeups-template/` scaffold.
