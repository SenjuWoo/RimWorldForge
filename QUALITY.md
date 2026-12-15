# Quality assessment

How good the current version really is, scored from evidence. "Done" means the
tasks are finished; this file says whether the result is good. Re-assess after
every release or any change that touches what is scored here.

Version: 0.5.0
Commit: 8dea431
Date: 2026-12-15
Assessor: claude-opus-5-5, the session that built 0.5.0, scoring only from runs and looks made in that session on the 0.5.0 tree (code at bff5c40; the commits after it change version files, CHANGELOG, PLAN, README alt text and remove two unused SVGs). No RimWorld install exists on this PC.
Verdict: usable-with-gaps
Bar: a modding workbench that lets an agent build a mod that loads and plays in RimWorld, with every claim backed by game or compiler evidence

| Dimension | Score | Evidence |
|---|---|---|
| Works as asked (every requested feature, end to end) | 3 | cmd: `.venv\Scripts\python.exe -I tests/run_tests.py` 59 OK (Windows, Python 3.14); run: `rwforge demo` exit 0 in 0.3 s, 7 PNGs, validate and build ok; run: `rwforge doctor` exit 0 with `game.missing` warning; run: fresh clone, `python -m rwforge doctor --json` in `src` exit 0 in 0.2 s; MCP initialize/list/call over stdio in tests. Not run: index, search, inspect, mods-scan, stage, csharp-* against a real game; nothing was loaded in RimWorld |
| Output quality (look, feel, sound, craft against the bar) | 3 | seen: demo contact sheet. Building, tool, preview and pawn read clearly at sheet scale, but `Pawn_west` uses a different (red) palette from the green `Pawn_east/north/south`, so a directional set is not consistent. No in-game draw-scale check |
| Robustness (errors, edge cases, bad input, other mods/apps) | 3 | cmd: usage errors give one JSON envelope, stderr empty, exit 2 (tests); broken Pillow, missing configured path and drifted skill copy are each tested; installer dry run in a path with spaces and non-ASCII, under Windows PowerShell 5.1 from a pwsh 7 parent; synthetic 1.6/1.7 game trees only, no real Workshop library this session |
| Code and data health (structure, no dead or copied leftovers) | 4 | seen: one default-version source (`versions.DEFAULT_VERSION`), the remaining `"1.6"` literals are the 1.6 C# branch, the demo's declared versions and the 1.6 mod folder probe; unreferenced SVGs removed; public-text guard test passes |
| Install, docs and packaging (a stranger can use it) | 3 | cmd: `Install.ps1 -DryRun` and `-DryRun -ClaudeMcp` print the opt-in choice; cmd: `tools/release_zip.py` builds an identical ZIP twice (test); docs updated (README, INSTALL, REFERENCE, SKILL, AGENTS, RELEASE). Not run: a full `Install.ps1` this pass, the new Windows CI leg (not pushed yet), a release download |
| Evidence (what was really run or seen, not assumed) | 3 | file: every score above names a command or a look from this session; load, runtime and visual tiers stay unproven without the game |

Scores: 1 broken, 2 works in part, 3 works with clear gaps, 4 good with small
gaps, 5 matches the bar. A 4 or 5 needs evidence from running, seeing or
comparing the result, not from reading the code. The verdict can be no better
than the lowest score allows.

## Weakest points
- No mod built by the forge has been loaded in RimWorld on this PC; `load_tested`, `runtime_tested` and `visual_tested` are never reached here.
- Directional pawn art is not palette-consistent across directions (`Pawn_west` differs).

## Not checked
- Game-aware commands against a real 1.6 or 1.7 install (no install on this PC).
- `csharp-build --approve` (launches the compiler; not run in this pass).
- The Windows CI leg and CodeQL on the 0.5.0 SHA (not pushed in this pass).

## Next to raise the score
- Load the demo ZIP in a real RimWorld install and record the tiers (PLAN G-1); fix the directional pawn palette (PLAN A-1).
