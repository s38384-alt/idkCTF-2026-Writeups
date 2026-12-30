# Hash Puzzles 6
**Category:** Crypto
**Points:** 500
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** Python 3 with hashlib (depth-first search and step-by-step verification)
**Original challenge description:**

```text
The maze has four directions. Unfortunately, the doors keep changing.

Every move changes the hash. Every hash changes the doors.

Find a valid route through the maze that is exactly 190 moves long.

Maze
The maze is a 4×4 grid.
- Start: (0, 0) (top-left).
- Destination: (3, 3) (bottom-right).
- You may move Up, Down, Left, or Right.
- You cannot leave the grid.
- Reaching the destination immediately ends your route.

Door rules
At every step, calculate:
SHA256("idkmaze037:" + path_so_far)

The input is encoded as ASCII. path_so_far begins as an empty string.

Read the first four hexadecimal characters of the resulting digest.

They correspond to doors in this order:
U D L R

A door is open when its hexadecimal character is one of:
b c d e f

Otherwise, it is closed.

You may only move through an open door.

After moving, append the corresponding uppercase direction letter to your path and recalculate the hash.

Submission
Submit a string containing exactly 190 characters from UDLR.

The submitted route must:
- Contain exactly 190 moves.
- Obey every hash-controlled door.
- Never leave the grid.
- Reach (3, 3) on its final move.
- Never reach the destination earlier.

Find your way out.
```

## Challenge
Each move opens or closes the next set of doors based on `SHA256("idkmaze037:" + path)`. The first four hex characters map to U, D, L, R. Characters `b`–`f` open a door. The route must have 190 moves, stay in the grid, and reach (3,3) only on its last move.

| Input | Size | Observable contents |
|---|---|---|
| Challenge statement | 1 screenshot | start/destination, door rules, length requirement |

![](assets/hash_puzzles_6_screenshot.png)

## What I tried
First check: the grid is bipartite, so the parity of the remaining moves must match the Manhattan distance to (3,3). A route of exactly 190 moves from (0,0) to (3,3) has to satisfy that parity, and the route can wander, so a search with pruning should be enough.

Dead end: none recorded; the first search design found the route.

## Solution
### Stage 1 — depth-first search with pruning
At each state, compute the four doors from the current path. Take only open doors that stay in the grid. Prune when the destination is closer than the remaining moves allow, or when the parity doesn't match. Never enter (3,3) before the last move.

```python
dist = abs(DEST[0] - r) + abs(DEST[1] - c)
if dist > remaining or (remaining - dist) % 2:
    return None
d = doors(path)
for m in ORDER:
    if not d[m]:
        continue
```

Checkpoint: the search visited 1,402 nodes and returned a route of exactly 190 moves.

### Stage 2 — step-by-step verification
The solver replays the route from scratch. For each move it recomputes the doors, checks the move is open, checks the grid bounds, and checks the destination is reached only at the end.

Checkpoint: `VERIFIED 190`.

### Solver and verification
Run `python3 solve.py`.

```
stdout: RLRDRDUUDDRULULRLRDDDUUDDUDLUDRLLRRULRUDLUDULDUURDLDRUDULUDDURUDRLDRDURLULRRUDLLRDULUDDDLURDRLUUUDLURRDLDURULDDULDRRLDRULRUDULDRUUDLUDURDLULDUDRDURLRLLDDURRLLRLURDDRURLLLRDRLLRLUDUUDURDRDURD
stderr: nodes 1402
stderr: VERIFIED 190
```

## Why it worked
- The door state is a function of the path, so each branch is a new hash, not a fixed graph.
- Parity and distance pruning cut the search. Only 1,402 nodes were visited.
- The verifier rebuilds the path move by move, so the check doesn't rely on the search's own bookkeeping.

## Flag
```flag
RLRDRDUUDDRULULRLRDDDUUDDUDLUDRLLRRULRUDLUDULDUURDLDRUDULUDDURUDRLDRDURLULRRUDLLRDULUDDDLURDRLUUUDLURRDLDURULDDULDRRLDRULRUDULDRUUDLUDURDLULDUDRDURLRLLDDURRLLRLURDDRURLLLRDRLLRLUDUUDURDRDURD
```
