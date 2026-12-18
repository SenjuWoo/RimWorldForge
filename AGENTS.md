# RimWorldForge agent contract

Local CLI for RimWorld 1.6/1.7 mods: index the installed game, plan, generate,
validate, build. Run `rwforge capabilities` for the matrix and `docs_root`.

- Entry: `rwforge` (or `python -m rwforge` with `src` on the path).
- Doctor: `rwforge doctor`. `ok` is forge health; a missing game, dotnet or
  drifted skill copy is a `warnings` entry with `fix`; `next` lists commands.
- Plan: `rwforge plan-validate <plan.json>` (writes nothing).
- Verify: `rwforge validate <workspace>`, then `rwforge build <workspace>`.
- Golden path: `rwforge demo --output Workspaces/Demo` (offline).
- Output: one JSON object on stdout, compact when piped; `--json` accepted.
- Usage error: JSON `{ok:false, error, fix, next}` on stdout, stderr empty,
  exit 2. `next` is the command to run next.
- Exit codes: 0 ok, 2 failure or usage error, 130 interrupted.
- No prompts. `stage` and `csharp-build` act only with `--approve`.
- Evidence tiers: syntax_valid, references_valid, compiled, load_tested,
  runtime_tested, visual_tested. Never report a tier that was not reached.
- Gate: `python -I tests/run_tests.py`. Release: `docs/RELEASE.md`.
- Lessons: before working, read `lesson-inbox/` and take each on its merits
  (fix a defect with a test, apply what holds, or reject it), then close it
  with the bundle's `lesson.py done <file> --into <where>`. Anything learned
  about another owner's tool, forge or skill that the next agent should not
  rediscover goes to that owner via `lesson.py drop <owner>`.
