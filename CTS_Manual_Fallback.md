# CTS Link Failure → Manual Fallback (2026-12-01)

Applies to both QC flows:

| Flow | Serial link | Main script |
|---|---|---|
| FEMB QC | `cts_cryo_uart.py` | `CTS_FEMB_QC_top.py` |
| CRP Patch Panel QC | `CRP_Patch_Panel_QC/cts_cryo_uart.py` | `CRP_Patch_Panel_QC/CTS_Patch_Panel_top.py` |

**The problem before:** when the CTS link failed and the tester answered "Take over manually: y", only a flag
(`manual_flg`) was set. The main script stayed on the automatic path, printed "failed" and skipped the step.
Cold QC could start without LN₂, and disassembly could start without warm-up. A status read could also hang
forever.

**Now:** every link failure ends in a question to the tester. Choosing manual hands **this step and every later
CTS step** to the operator, who confirms each state with `Y`.

---

## 1. What happens when the link fails (`cts_cryo_uart.py`)

Same order at startup and mid-run: **5 automatic tries → email + instructions → ask**.

```
CTS command (set a state / read status)
│
├─ Serial port opens?
│   ├─ yes ─▶ send command
│   │          └─ status read: reply within 5 tries?        (before: waited forever)
│   │               ├─ yes ─▶ automatic step continues ✓
│   │               └─ no ──▶ "Fixed the issue? (Y/N)"  ─ Y: retry the read · N: go to [TAKE OVER]
│   │
│   └─ no ──▶ auto-retry 5× · 10 s apart
│               (startup: rescan ports · mid-run: reopen the port)
│               └─ all 5 failed
│                    ▼
│             email "ACTION REQUIRED" + 6-step power-cycle instructions   ◀───────────────┐
│                    ▼                                                                    │
│      [ASK]  fixed? (y/n)                                                                │
│               ├─ y ─▶ rescan ports once (no second 5× retry)                            │
│               │        ├─ CTS found ─▶ connected, manual flag cleared, step continues ✓ │
│               │        └─ none ──────────────────────────────────────────────────────────┘
│               └─ n ─▶ [TAKE OVER] take over manually? (y/n)
│                          ├─ n ─▶ back to [ASK]
│                          └─ y ─▶ return failure AT ONCE                       (before: 5 more
│                                  manual_flg = True  ──▶ main script, Fig. 2     retries + asked again)
```

## 2. How the main script falls back (`cts_fallback_to_manual()`)

```
  ┌────────────────────┐        ┌────────────┐  yes   ┌──────────────────────┐
  │ Automatic CTS step │───────▶│ Succeeded? │───────▶│ Next step, automatic │
  └────────────────────┘        └─────┬──────┘        └──────────────────────┘
                                      │ no
                                      ▼
                        ┌──────────────────────────┐    ┌────────────────────────┐    ┌──────────────────────┐
                        │ cts_fallback_to_manual() │───▶│ Operator does THIS step│───▶│ All later CTS steps  │
                        │ cryo_auto_mode = False   │    │ sets state, enters 'Y' │    │ manual for this run  │
                        └──────────────────────────┘    └────────────────────────┘    └──────────────────────┘
```

Before, the "no" branch printed "failed" and went on to the next step.

## 3. Cool-down resumes at the step that failed

Steps already done automatically are recorded in `_cool_done` and are **not repeated**.
Example: LN₂ immersion loses the link.

```
  AUTO     [Warm gas ✓]* ──▶ [Cold gas ✓ STATE 3] ──▶ [LN₂ immersion ✗] ···  [status check: not run]
                                                            │ link lost, tester takes over
                                                            ▼
  MANUAL   (skipped)         (skipped)              [Set STATE 4, wait   ──▶ [Type "confirm":
                                                     level 3–4]               level 3–4, heat LED off]

  * warm gas pre-conditioning exists only in the Patch Panel script (CTS_Warmup_PreCool_Wait > 0)
```

Warm-up works the same way. If warm gas started automatically and only the final switch to IDLE failed, the
operator just confirms STATE 1 and does not wait the warm-up time again.

---

## Where the fallback applies

| CTS step | Before (link failed) | Now |
|---|---|---|
| Dewar level check | read level −1, kept asking for a refill | operator checks the level; if refilled → manual 20-min warm gas purge |
| Warm gas purge start | printed an error, continued | STATE 2 → countdown → STATE 1, each confirmed with `Y` |
| Set IDLE (4 places) | warning / info line only | "Please set CTS to STATE 1 (IDLE), then enter 'Y'" |
| Cool-down | cold QC started without LN₂ confirmation | manual from the failed step (Fig. 3) |
| LN₂ level checks during / after cold QC | reported "level −1" | switch to manual, no false reading |
| Warm-up | no wait → straight to final checkout / disassembly | STATE 2 + timer + STATE 1 (only STATE 1 if warm gas already ran) |
| Background warm-gas thread | could prompt from a second thread | never prompts (`interactive=False`); the main flow sets IDLE later |

## Other link fixes in `cts_cryo_uart.py`

- "Take over manually: y" returns at once. Before, the code still ran 5 retries (50 s) and then asked again.
- Startup retries 5 times, 10 s apart, before emailing and asking "fixed?". Before, it asked at once.
- The startup port scan can no longer hang on a serial device that is not the CTS.
- A successful rescan clears `manual_flg`. Before, choosing `R` after a failed startup showed "automatic
  control enabled" while every automatic step was skipped.
- The "CTS Connection FAILED" email now goes out. Its settings come from `init_setup.csv` when no caller passes
  them; before, no caller passed them. The FEMB version also keeps its serial-error email.
- Manual mode from the start (config `CTS_Mode = manual`, or `M` at startup) also asks for `Y` at IDLE and
  warm-up. A manual refill in the second CE box / structure mode is now followed by the 20-min warm gas purge.

## Test status

- Tested with a simulated serial port: no port, a port that never answers, a non-CTS port at startup. Both
  versions of `cts_cryo_uart.py` behave as above.
- **Not yet run on the real CTS.** Suggested test: unplug the CTS USB during a run, choose manual, and confirm the
  run continues with the manual steps.

The FEMB files are tracked in git, so `git diff cts_cryo_uart.py CTS_FEMB_QC_top.py` shows the FEMB change. The
CRP_Patch_Panel_QC folder is not in git yet.
