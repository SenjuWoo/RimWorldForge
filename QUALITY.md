# Quality assessment

How good the current version really is, scored from evidence. "Done" means the
tasks are finished; this file says whether the result is good. Re-assess after
every release or any change that touches what is scored here.

Version: 0.5.1
Commit: 2f58c634fab1
Date: 2026-12-15
Assessor: claude-opus-5-5, the release session for 0.5.0 and 0.5.1, scoring only from runs and looks made on this PC and in CI on the 0.5.1 tree. 0.5.1 changes only the installer's Hermes MCP step and its safety test; the 0.5.0 runs of the CLI still apply. No RimWorld install exists on this PC.
Verdict: usable-with-gaps
Bar: a modding workbench that lets an agent build a mod that loads and plays in RimWorld, with every claim backed by game or compiler evidence

| Dimension | Score | Evidence |
|---|---|---|
| Works as asked (every requested feature, end to end) | 3 | cmd: `.venv\Scripts\python.exe -I tests/run_tests.py` 59 OK (Windows, Python 3.14); CI on a29caa0 green on Ubuntu 3.10, Ubuntu 3.14 and Windows 3.14, CodeQL green; run: `rwforge doctor` exit 0, `ok: true`, `game.missing` warning, `skills.drifted: 0`; run: fresh clone, `python -m rwforge doctor --json` in `src` exit 0; run: `rwforge demo` through the installed launcher exit 0 three times, 7 PNGs, validate and build ok (a non-empty output folder is refused with exit 2, as designed); MCP initialize/list/call over stdio in tests and through `hermes mcp add` (12 tools). Not run: index, search, inspect, mods-scan, stage, csharp-* against a real game; nothing was loaded in RimWorld |
| Output quality (look, feel, sound, craft against the bar) | 3 | seen: demo contact sheet (art code unchanged since 0.5.0). Building, tool, preview and pawn read clearly at sheet scale, but `Pawn_west` uses a different (red) palette from the green `Pawn_east/north/south`, so a directional set is not consistent. No in-game draw-scale check |
| Robustness (errors, edge cases, bad input, other mods/apps) | 3 | cmd: usage errors give one JSON envelope, stderr empty, exit 2 (tests); broken Pillow, missing configured path and drifted skill copy are each tested; installer dry run in a path with spaces and non-ASCII under Windows PowerShell 5.1 (CI Windows leg: "installer safety checks ok"). The 0.5.0 installer stopped at the Hermes MCP step on Hermes 1.0.4 (flag removed upstream); 0.5.1 probes the flag and checks the result, proven by a full install here. Synthetic 1.6/1.7 game trees only |
| Code and data health (structure, no dead or copied leftovers) | 4 | seen: one default-version source (`versions.DEFAULT_VERSION`), the remaining `"1.6"` literals are the 1.6 C# branch, the demo's declared versions and the 1.6 mod folder probe; unreferenced SVGs removed; public-text guard test passes |
| Install, docs and packaging (a stranger can use it) | 4 | run: full `Install.ps1` on this PC exit 0 in 28 s: editable venv 0.5.1, launcher, Hermes `rimworld` profile with the rimworldforge MCP, skill copies for Claude Code, Codex and three Hermes profiles, Claude MCP left off; cmd: `tools/release_zip.py` builds an identical ZIP twice; release download of 0.5.0 matched its `SHA256SUMS.txt`. Not run: the install from a downloaded ZIP on a second PC |
| Evidence (what was really run or seen, not assumed) | 3 | file: every score above names a command, CI run or look; load, runtime and visual tiers stay unproven without the game |

Scores: 1 broken, 2 works in part, 3 works with clear gaps, 4 good with small
gaps, 5 matches the bar. A 4 or 5 needs evidence from running, seeing or
comparing the result, not from reading the code. The verdict can be no better
than the lowest score allows.

## Weakest points
- No mod built by the forge has been loaded in RimWorld on this PC; `load_tested`, `runtime_tested` and `visual_tested` are never reached here.
- Directional pawn art is not palette-consistent across directions (`Pawn_west` differs).

## Not checked
- Game-aware commands against a real 1.6 or 1.7 install (no install on this PC).
- `csharp-build --approve` (launches the compiler; not run).

## Next to raise the score
- Load the demo ZIP in a real RimWorld install and record the tiers (PLAN G-1); fix the directional pawn palette (PLAN A-1).
