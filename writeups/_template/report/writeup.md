# <Challenge Title>

**Category:** <Category>
**Analyst:** <your handle>
**Tools / versions:** <e.g. Python 3.12, Wireshark 4.2, Ghidra 11>

## Objective

> <exact description as handed out>

<Category>, <points> points, <solves> solves, author <author>.
Goal: <what had to be recovered / proved / extracted>.

## Artifacts

| File | Size | SHA-256 (prefix) | What it is |
|---|---|---|---|
| `<file>` | <bytes> | `<first 12 hex>` | <type / contents> |

## Environment

- OS / tools + versions actually used:
- Connections (if any): `<host>:<port>`
- Flag format: `<flag{...}>`

## Method

<Overall approach in 3–5 sentences before the detail:
what was examined, in what order, and what evidence decided each fork.>

## Evidence

### <stage 1>

<Observation, command, output. End with the finding and its checkpoint
(size / hash / verdict) that justified the next stage.>

```bash
<command>
<output>
```

### <stage 2>

<…>

## Reproduction

The solver / procedure is `solve/<slug>/solve.py` in the repository:

```bash
python3 solve/<slug>/solve.py <handout>
<expected output>
```

Verification: <what must match — hash, size, oracle verdict, flag format>.

## Conclusions

- <What the artifact actually was>
- <Key insight, and the trap that the checkpoints ruled out>

## Flag

```flag
<flag{...}>
```
