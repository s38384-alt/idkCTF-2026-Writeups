# No_More_Crashes — session notes

## Source and analysis files

- Original archive: `challenge.bin`
- Executable: `vuln`
- Provided libc: `libc.so.6`
- Provided loader: `ld-linux-x86-64.so.2`
- Disassembly: `disasm.txt`
- Solver: `exploit.py`

## Binary observations

- 64-bit AMD64 executable.
- No PIE; the code addresses below are fixed.
- NX enabled, stack canary present, Partial RELRO.
- `main` installs a SIGSEGV handler.
- `main` calls `_setjmp` with a buffer at `0x404120`.
- A debug routine prints 200 bytes from that buffer as hexadecimal.
- `main` accepts a name with unbounded `gets(0x4040e0)`.

## Relevant addresses

| Purpose | Address |
|---|---:|
| Flag-printing function (`win`) | `0x401246` |
| SIGSEGV handler | `0x4012c5` |
| Saved jump buffer | `0x404120` |
| Name buffer | `0x4040e0` |
| Loop counter array base | `0x4041f0` |
| Post-loop function pointer | `0x4041f8` |
| Instruction after `_setjmp` | `0x40166a` |

The name buffer is `0x40` bytes before the jump buffer.

## Dead ends checked

- Overwriting `0x4041f8` during the initial name input is overwritten by `main` with `0x401371` immediately after `gets(name)`.
- The stack buffer in the game-related function is protected by a stack canary.
- Writing plain `0x401246` into a jump-buffer PC slot does not work because glibc mangles saved `rbp`, `rsp`, and `pc` values.

## Exploit idea

The supplied glibc stores the jump-buffer PC as:

```text
stored_pc = rol(plaintext_pc XOR pointer_guard, 17)
```

The plaintext PC is known: the instruction after `_setjmp` is `0x40166a`. Therefore:

```text
guard     = ror(stored_pc, 17) XOR 0x40166a
forged_pc = rol(0x401246 XOR guard, 17)
```

The solver preserves the leaked stack slots and replaces only the PC slot. It then sends `idk` three times. Each response writes `1` into the next four-byte slot starting at `0x4041f0`; the third write changes the function pointer at `0x4041f8` to `0x1`.

The resulting fault enters the SIGSEGV handler. Its `longjmp` uses the forged buffer, demangles the PC to `0x401246`, and reaches the flag-printing function with the preserved stack context.

## Verification

- The solver was run locally with the supplied loader, libc, and a dummy flag file.
- Multiple local runs reached the flag-printing function successfully.
