# No_More_Crashes

**Category:** pwn  
**Points:** 200  
**Tools:** `objdump`, `readelf`, Python 3, pwntools

## Challenge

The program installs a SIGSEGV handler and saves a jump buffer with `_setjmp`. It also prints the first 200 bytes of that buffer as hexadecimal, then accepts an unbounded name through `gets()`.

The goal is to use the recovery path rather than let the segmentation fault terminate the process.

![No_More_Crashes challenge page](assets/no_more_crashes_screenshot.png)

## Initial checks

The handout contains the executable, its matching libc, and the loader. The executable is 64-bit, No PIE, NX-enabled, has a stack canary, and uses Partial RELRO.

Relevant addresses in the executable:

| Purpose | Address |
|---|---:|
| Flag-printing function (`win`) | `0x401246` |
| SIGSEGV handler | `0x4012c5` |
| Saved jump buffer | `0x404120` |
| Name buffer passed to `gets` | `0x4040e0` |
| Post-loop function pointer | `0x4041f8` |
| Instruction after `_setjmp` | `0x40166a` |

That confirmed the important layout: the name buffer is `0x40` bytes before the jump buffer, and the function pointer is adjacent to the loop's counter array.

## What I tried

Overwriting the post-loop pointer directly with the initial name input did not work. Immediately after `gets(name)`, `main` writes `0x401371` to `0x4041f8`, replacing the value supplied by the overflow.

Overflowing the stack buffer in the game-related function was also unproductive: the stack canary aborts the process instead of producing the handled SIGSEGV path.

Writing the plain address `0x401246` into a jump-buffer slot did not work either. The provided glibc mangles the saved `rbp`, `rsp`, and `pc`; plain values are transformed again by `longjmp`. The useful approach was to preserve the leaked buffer and modify only the correctly mangled PC slot.

## Solution

### Stage 1 — Recover the pointer guard

The leak contains the stored PC at offset `0x38`. Its plaintext value is known because `_setjmp` returns to `0x40166a`. For the supplied glibc:

```text
guard     = ror(stored_pc, 17) XOR 0x40166a
forged_pc = rol(0x401246 XOR guard, 17)
```

The demangled leaked `rsp` and `rbp` are stack addresses, confirming the guard recovery. I kept those leaked slots unchanged.

### Stage 2 — Forge the jump buffer and trigger the handler

The core payload replaces only the PC slot after the 64-byte name-buffer region:

```python
stored_pc = u64(leak[0x38:0x40])
guard = ror(stored_pc, 17) ^ 0x40166a
forged_pc = rol(0x401246 ^ guard, 17)

payload = b"A" * 0x40 + leak[:0x38] + p64(forged_pc)
io.sendline(payload)

for _ in range(3):
    io.recvuntil(b"Do you want to play a game? (yes/no) ")
    io.sendline(b"idk")
```

Each `idk` writes `1` into the next four-byte slot starting at `0x4041f0`. The third write lands on `0x4041f8`, changing the function pointer to `0x1`. The resulting call faults, and the SIGSEGV handler calls `longjmp` with the forged buffer.

That confirmed the control-flow hijack: `longjmp` demangles the forged PC to `0x401246`, while the preserved stack slots provide a valid restoration context. The `win` function then opens `flag.txt` and prints its contents.

## Verification

I tested the solver locally with the supplied loader, libc, and a dummy flag file. The local runs successfully reached the flag-printing function; the remote run also completed successfully.

The terminal screenshot shows the Linux execution of the solver:

![Exploit execution in a Linux terminal](assets/no_more_crashes_screenshot2.png)

## Why it worked

- The known `_setjmp` return address makes the leaked mangled PC useful for recovering the pointer guard.
- Preserving the leaked stack slots avoids having to forge a valid stack context.
- The `idk` counter provides a small, reliable overwrite of the adjacent function pointer.
- The intentional fault enters the existing SIGSEGV handler, whose `longjmp` consumes the forged PC.
