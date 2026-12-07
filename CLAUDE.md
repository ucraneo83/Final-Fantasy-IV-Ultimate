# FF4 Ultimate: working rules

- End every reply with a suggested model and effort for the next step, as a
  last line of its own, e.g. `Next: P1 ROM expansion · Opus · high`. Use the
  phase table in docs/plan.md (reverse engineering, engine code and events:
  Opus · high; table imports and porting existing tools: Sonnet · high;
  regression sweeps: Sonnet · medium).
- Plans keep a "Model" column per phase/step, as in FF3 Ultimate.
- Never commit copyrighted data: ROMs, ripped data, decoded GBA text, PSP
  files and build output stay untracked (see .gitignore).
- Keep `make check` (FF4 1.1 (J), CRC32 CAA15E97) passing.
