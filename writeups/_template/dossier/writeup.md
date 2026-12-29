# <Challenge Title>

**Category:** <Category>
**Author or team:** <challenge author> · writeup by <your handle>
**Tools:** <e.g. Wireshark, Python 3, CyberChef>

## Challenge

> <exact description as handed out>

<Category>, <points> points, <solves> solves, author <author>.
The handout `<files>` contains:

| File | Size | What it is |
|---|---|---|
| `<file>` | <bytes> | <type / contents> |

![the challenge dialog](assets/<challenge>_screenshot.png)

<Anything odd in the metadata: points, author, solve count, hints.
Read the metadata — it is often the first clue.>

## What I tried

<Short honest summary of the path taken, including dead ends.
One paragraph. If it took three wrong turns, say so.>

## Solution

### <Stage 1 name>

<Commands with trimmed output. Tables for parsed formats.
End the stage with the concrete finding: "So X is …".>

```bash
<command>
<output>
```

### <Stage 2 name>

<…>

### <Final stage>

<…>

## Solver and verification

The solver is `solve/<slug>/solve.py` in the repository:

```bash
python solve/<slug>/solve.py <handout>
<flag output>
```

<Verification checkpoints at each stage: sizes, hashes, oracle verdicts.>

## Why it worked

- <Key insight 1>
- <The trap, and how the metadata / a checkpoint exposed it>
- <Key insight 2>

## Flag

```
<flag{...}>
```
