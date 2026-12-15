# PLAN - RimWorldForge

Pending and active rows only. Finished work leaves at release; `CHANGELOG.md`
and Git history are the archive. Release steps live in `docs/RELEASE.md`.

| ID | Task | Status | Depends on | Verify |
|---|---|---|---|---|
| R-050 | Publish 0.5.0 by `docs/RELEASE.md`: push `main`, first green run of the new Windows CI leg and CodeQL on that SHA, tag, `tools/release_zip.py` asset, then `Install.ps1` on this PC so the Hermes skill copies match source | pending | owner go-ahead to push | `gh run list -b main` green on the SHA; `rwforge doctor` shows `ok: true`, `skills.drifted: 0` |
| G-1 | Load the demo ZIP and generated art in a real RimWorld install (1.6 and 1.7) and record `load_tested` / `visual_tested` honestly | blocked | a RimWorld install on this PC | Player.log clean for the demo packageId; screenshot of the textures in game |
| G-2 | Check the 1.7 paths against a live 1.7 install: `Logs/Player.log`, `harmony.log.txt`, Managed probing, `csharp-scaffold --version 1.7` reference set, `index` on real Data | blocked | a RimWorld 1.7 install | `rwforge doctor` with the game, `rwforge index`, `csharp-build --approve` exit 0 |
| A-1 | Directional pawn art keeps one palette across directions: the demo's `Pawn_west` is red while east/north/south are green | pending | none | test: the four `Pawn_<dir>.png` of one asset share their dominant body colour; contact sheet looked at |
| X-1 | Reflection-backed XML field checks or a bounded `Verse.XmlInheritance` resolver for `validate` | idea | G-2 (needs the game assemblies) | a validator test that flags an unknown field read from Assembly-CSharp |
| X-2 | `rwforge next <workspace>`: read workspace state and print the single next command for small-model agents | idea | none | unit test per workspace state |
| X-3 | Runtime loop toward 1.0 (temporary ModsConfig, launch-and-watch, spawn harness, vision checks): see `docs/REFERENCE.md#roadmap-to-10` | idea | G-1 | each item lands with its own test and evidence tier |
