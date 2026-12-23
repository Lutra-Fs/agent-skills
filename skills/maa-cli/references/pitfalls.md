# Locally-verified pitfalls (macOS, PlayCover/PlayTools, Official client)

Verified locally and absent from or contradicting the upstream docs. Each note carries its verification date: re-check one that predates a core upgrade before relying on it.

## Pitfalls

- **Resource overrides: prove the load, don't assume it.** On 0.7.5 `config/resource` never loaded (2026-10-11). On 0.7.8 / MaaCore 6.23.3 MaaCore probes it again (2026-12-05 asst.log). Before trusting any override, grep the run's `load ...` lines in asst.log for your directory. A template that scores byte-identically to before is not loading. Base `resource/template/...` works but is rewritten by a core reinstall.
- **Never mask an upstream bug with an overlay**: user tasks override base tasks and hide the upstream fix after it lands.
- **Templates over translucent UI: crop the glyph, not the button** (2026-10-11). An 80×26 button crop scored ~0.76 against every scene; a 60×18 glyph-only crop scored 0.999.
- **PlayCover preset cannot start the game** (`StartGame is not supported on PlayTools`): the game must already be running.
- **Official timezone is UTC+4** (game day starts 04:00). Use `timezone = "Official"` for Weekday/DayMod logic. A bare wrapped `Time` window misses the next day's 00:00–04:00 inside a DayMod schedule; split it into an `Or` of two `And`s.
- **Infrast plans ignore their internal time ranges**: drive `plan_index` with `Time`/`DayMod` conditions.
- **New event maps** (2026-10-09+): stage navigation into a new event map can stall. Have the user enter the map once, then run a Copilot task without StartUp; MAA navigates fine inside the map.
- **First-clear story stages**: set pre- and post-battle story skip, or the clear stalls at the dialogue and is never banked. A `TaskChainError Copilot` after settlement can still mean the battle was won; check the stage before re-running.

## Operator mastery (`OperProgress`, verified MaaCore 6.22.0, 2026-11-17)

```toml
[[tasks]]
type = "OperProgress"
params = { plans = [ { name = "结城理", skill_mastery = [0, 0, 3] } ] }
```

- `skill_mastery` holds S1/S2/S3 targets from 0 to 3. It needs E2 and general rank 7; add `skill_level = 7` only if raising the rank is authorized too.
- One run starts only the next tier. `Success / PrerequisiteTraining` with `[0,0,1]` means M1 training *started*.
- A chain `Completed` also follows failures. Read `OperProgressDetail` `result` / `result_detail` (`TrainingRoomBusy`, `PrerequisiteNotMet`, `ResourceInsufficient`).
- `OperatorNotFound` on a base trainee-selection screen: return to the real home screen first.
