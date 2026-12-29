# <Challenge Title>

**Category:** <Category>
**Player:** <your handle>
**Tools:** <e.g. Python 3, Kali Linux>

## Challenge Overview

> <exact description as handed out>

<Category>, <points> points, <solves> solves, author <author>.
The handout `<files>` contains:

| File | Size | What it is |
|---|---|---|
| `<file>` | <bytes> | <type / contents> |

![the challenge dialog](assets/<challenge>_screenshot.png)

<First observations: file type, strings, metadata, anything odd.>

## Initial Analysis

<Recon steps in order: file(1), strings, hexdump, running it, serving it.
End with the concrete finding that decides the approach.>

```kali
┌──(<you>㉿kali)-[~/ctf/<slug>]
└─$ <command>
<output>
```

## Step 1 — <first breakthrough>

<What you did and what it gave you. One step per heading;
the Steps box at the top of the rendered page links to each one.>

```python
# solver / exploit code
```

<figure caption: terminal output at this step>

![<caption>](assets/02-step1.png)

## Step 2 — <next step>

<…>

## Solution

The full solver is `solve/<slug>/solve.py` in the repository:

```bash
python3 solve/<slug>/solve.py <handout>
```

<Verification checkpoints: sizes, hashes, oracle verdicts.>

## Flag

```flag
<flag{...}>
```

## Lessons Learned

- <Key insight>
- <The trap, and how a checkpoint exposed it>

## References

- <docs / tools / writeups consulted, with links>
