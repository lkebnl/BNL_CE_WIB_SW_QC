# Update WIB system time 
If powershell on windows machine is used as terminal. 
```
 $cdate = get-date
 $wibdate = "date -s '$cdate'"
ssh root@192.168.121.1  $wibdate
```

# Login WIB
open an terminal
```
ssh root@192.168.121.1
```
pwd: fpga

# BNL_CE_WIB_SW_QC
 
These scripts are developed for standalone WIB operation on WIB 

note: 

at CERN, the FEMBs are always on;

the DAQ doesn't reconfigure WIB for every run, so we need to reconfigure the WIB back to its start status

## Compile
```
find . -type f -exec touch {} +
(optional: if the computer time is wrong)
```

```
mkdir build
make
```
## Available scripts
#### 1. Set up PLL timing and I2C phase adjustment
```
python3 wib_startup.py
```
It adjusts the i2c phase by 300 steps

#### 2. Power on/off FEMBs (Optional, this step can be skipped )
```
python3 top_femb_powering.py <on/off> <on/off> <on/off> <on/off>
```
The four arguments correspond to the four slots 
#### 3. FEMBs quick checkout
Generate a report that includes pulse response at 200 mV 14mV/fC 2us, power consumption, and ColdADC monitoring data

Use time master
```
python3 quick_checkout.py <slot lists> save <number of events>
```
e.g. take data from four fembs and record 10 events
```
python3 quick_checkout.py 0 1 2 3 save 10
```
#### 4. Data taking using PLL timing
```
python3 top_chkout_pls_fake_timing.py <slot lists> save <number of events>
```
#### 5. Data taking using the time master
```
python3 top_chkout_pls_ptc_timing.py <slot lists> save <number of events>
```
#### 6. Data decoder for 4. and 5.
```
python3 rd_demo_raw.py <file_path/file_name>   
```
e.g.
```
python3 rd_demo_raw.py tmp_data/Raw_19_06_2021_23_37_10.bin
```

## Run quick checkout test
#### step 0 (optional: only run if encounter i2c errors and use PLL clock)
```
python3 wib_startup.py
```
#### step 1: power on the FEMBs if they are off
```
python3 top_femb_powering.py <on/off> <on/off> <on/off> <on/off>
```
#### step 2: run the quick checkout test (use time master, can be changed to PLL clock)
```
python3 top_chkout_pls_fake_timing.py <slot lists> save <number of events>
```
#### step 3: check the reports, saved at reports/

## Run FEMB QC
#### step 0 (optional: only run if encounter i2c errors and use PLL clock)
```
python3 wib_startup.py
```
#### step 1: quick checkout
```
python3 femb_assembly_chk.py 0 1 2 3 save 5
```
Data is saved at tmp_data/. Please copy the data to PC and run the following command at the PC:
```
python3 ana_femb_assembly_chk.py <folder name>
```
e.g.
```
python3 ana_femb_assembly_chk.py femb0_femb1_femb2_femb3_RT_0pF
```
#### step 2: run QC
```
python3 QC_top.py <femb list> -s <nsamples> -t <task list> 
```
e.g.
```
python3 QC_top.py 0 1 2 3 -s 5
```
The default task list is to run all the QC items. Data is saved at QC_data/. Please copy the data to PC and run the following command at the PC:
```
python3 QC_report_all.py <folder name> -n <femb list> -t <task list>
```
e.g.
```
python3 QC_report_all.py femb0_femb1_femb2_femb3_RT_0pF
```
Specific tasks and fembs can be specified uisng ``-t`` and ``-n`` flags.

## Change Log (QC analysis / report)
Newest first. Read this section to recall what was changed and why.

### 2026-12-04 (site ID key: karTest_Site -> Test_Site)
- `init_setup.csv` (and `CRP_Patch_Panel_QC/init_setup.csv`) in the v2.0-CTS2025 release use the key `Test_Site`, but the code
  still read only `karTest_Site`, so the site ID fell back to an old `femb_info.csv` value or `BNL` (emails: `CTS`).
- Fixed: `CTS_FEMB_QC_top.py`, `cts_cryo_uart.py`, `CRP_Patch_Panel_QC/CTS_Patch_Panel_top.py`,
  `CRP_Patch_Panel_QC/cts_cryo_uart.py`, `CRP_Patch_Panel_QC/cts_ssh_FEMB.py` read `Test_Site` first, then `karTest_Site`.
  `SITE_CONFIG_GUIDE.md` updated. Open: the fix is after tag v2.0-CTS2025 (7e63445); move the tag or add a new one.

### 2026-12-04 (SITE_CONFIG_GUIDE.md, test site configuration)
- New `SITE_CONFIG_GUIDE.md`: lists the site-local settings (`init_setup.csv` keys, CTS serial port in
  `cts_cryo_uart.py`, WIB IP / WIB path in `cts_ssh_FEMB.py`, `ssh_key/Item12_copy_ssh.py`, `create_shortcuts.ps1`),
  runtime files that are not copied between sites, Rigol PSU setup, and a backup -> pull -> restore update procedure.
- No code change. Note: `Rigol_PS_for_WIB` in `init_setup.csv` is not read by the code.
- Added section 0 for release v2.0-CTS2025 (tag on `CTS_2025`, commit ee89bf2): what changed since `CTS_FEMB_QC`, install and
  upgrade steps; the update steps now use `git checkout v2.0-CTS2025`. The tag was later moved to 7e63445, which includes the guide.

### 2026-12-02 (wib_cfgs.py, FEMB power-up with retry)
- `wib_cfgs.py` replaced by the WIB 192.168.121.123 version (backup + diff in `WIB_192.168.121.123_20261202_power/`).
  `femb_power_com_on(fembs, max_retry=3, off_wait=2)`: step1 COLDATA -> step2 ColdADC -> step3 LArASIC. On a failure
  (over-current or LDO out of window) all 4 FEMBs go off, wait 2 s, restart from step1; each step has its own retry count
  (1 + 3 tries). When a step has no retry left, only the failing FEMB is turned off and the others go on; all failed ->
  BIAS off, returns {}. Before, a failure called `femb_power_com_off(fembs=[])`, which turned nothing off.
- New helpers `_por_fail` / `_por_chk_i` / `_por_chk_v`; results in `self.por` (1/0), `self.por_retry`, `self.por_msg`.
  step2/step3 now also check `ADCLP25V_1_HALF` / `ADCRP25V_1_HALF` (2.2-2.35 V). `wib_vol_mon()` prints each value.
- Simulated test (stubbed hardware): all ok / one FEMB fails twice then passes / one FEMB always fails (only it is off) /
  all fail -> as above. Not yet run on hardware from this repo.
- Open: callers (`top_femb_powering.py`, `QC_runs.py`, ...) do not read `por` / `por_msg` yet;
  `CRP_Patch_Panel_QC/wib_cfgs.py` still has the old logic; commit the change on the WIB too.

### 2026-12-01 (CRP_Patch_Panel_QC, not in git yet)
- CTS link failure -> manual fallback. `cts_cryo_uart.py`: choosing "Take over manually" now returns at once (no extra 5 retries
  / second question). Order is always: 5 auto retries (10 s apart) -> email + 6-step instructions -> "fixed? (y/n)".
  `cts_init_setup(auto_retries=5)` rescans 5 times when no serial port exists (startup used to ask at once);
  `cryo_create()` retries the port 5 times, then scans with `auto_retries=0`. A status read gives up after 5 tries and asks
  Fixed?/manual instead of hanging; the port scan is non-interactive (a non-CTS port cannot hang it); `manual_flg` is cleared
  when a re-scan finds the CTS; new `cryo_idle()`; `cryo_cmd()` returns None on link failure; the "CTS Connection FAILED"
  email now reads init_setup.csv; the background warm-gas thread uses `interactive=False` (never prompts).
- `CTS_Patch_Panel_top.py`: new `cts_fallback_to_manual()` / `confirm_cts_state()` / `manual_warm_gas_purge()`. Every automatic
  CTS step (dewar check, warm gas purge, IDLE, cool-down, warm-up) switches to the manual instructions when it fails;
  cool-down resumes at the failed step (`_cool_done`). Manual IDLE and warm-up STATE 2 / STATE 1 now need a 'Y' confirm.
  2nd-structure mode: a manual dewar refill is now followed by the 20-min warm gas purge.
- Same CTS link fix applied to the FEMB QC flow: root `cts_cryo_uart.py` now = Patch Panel version + its FEMB-only
  extras (`self.email_info`, serial-error email, `email_info` args on warm-gas calls); `CTS_FEMB_QC_top.py` gets
  `cts_fallback_to_manual()` at every CTS step (no warm pre-conditioning there; 2 level checks during/after cold QC).
- Flow charts of the new logic: `CTS_Manual_Fallback.md` (repo root).
- Tested with a simulated serial port (no port / silent port); not yet run against the real CTS.

### 2026-11-30 (CRP_Patch_Panel_QC, not in git yet)
- Welcome banner now shows "I acknowledge the connectors on CRP patch panel are fragile, and I will handle them tenderly and carefully."
  and asks "Please enter your name to acknowledge:" (empty name is rejected and re-asked).
- Pop-up pictures now fill all the screen space left over by the header/form/buttons (`GUI/pop_window.py`: new
  `_fit_photo()` / `_free_height()` used by `show_image_popup`, `show_visual_inspection_popup`, `show_patch_panel_scan_popup`,
  `show_patch_panel_disassembly_popup`). `image_scale=0.8` -> 1.0 at the 3 call sites in `CTS_Patch_Panel_top.py`.
  Scan popup: "Confirm & Continue" moved to its own bottom bar (it used to float over the picture).
  Visual inspection reserves room for the FAIL-reason row. On 2560x1440 the slide is 2359x1328 in step pop-ups.

### 2026-11-29 (CRP_Patch_Panel_QC, not in git yet)
- Email notifications (and the summary file attached to them) now say "CRP Patch Panel" instead of FEMB / CE Box:
  `CTS_Patch_Panel_top.py` (visual inspection fail, assembly complete, QC complete), `qc_utils.py` (critical current failure),
  `CTS_Real_Time_Monitor.py` (QC results), `qc_results.py` (summary attachment). "called by CTS_FEMB_QC_top.py" -> `CTS_Patch_Panel_top.py`
  in `qc_utils.py`, `cts_cryo_uart.py`, `cts_ssh_FEMB.py`.
- Removed the "Please confirm that the TERMINAL 'CTS Monitor' has been launched" confirm (the monitor is no longer launched).
- Terminal prompts "CE test structure / CE box support structure / CE Box" -> "CRP Patch Panel test structure / CRP Patch Panel"
  in `CTS_Patch_Panel_top.py` (e.g. "Please install the CRP Patch Panel test structure into CTS"); `GUI/State_List.py` states 1 and 6 renamed.
- Start banner "WELCOME TO CTS COLD ELECTRONICS QC SYSTEM" -> "WELCOME TO CTS CRP PATCH PANEL QC SYSTEM".
- Removed the "Which CTS slot is the Patch Panel installed in?" question and its 4-slot list; slot is fixed to Slot 2 (`slot_choice = '2'`, it was already hardcoded).
- Open: some terminal prints still say FEMB (e.g. "FEMB warm checkout", "FEMB IDs"); `GUI/pop_window.py` still has a "CE Box SN" field.

### 2026-11-16 (CRP_Patch_Panel_QC, not in git yet)
- Pop-up slides now come from `CRP_Patch_Panel_QC/GUI/CRP_Patch_Panel_CTS_QC_popup_v5.pdf` (35 pages).
  `python3 GUI/slides_converter.py` writes page N to `GUI/output_pngs/N.png` (needs `pdf2image`, installed with pip --user).
  Old 18 PNGs kept in `GUI/output_pngs_old_20261007/`.
- `CTS_Patch_Panel_top.py`: `popup_png(page)` / `show_popup_pages(title, pages)`; every step shows its own slide pages:
  1 safety, 2 CTS checkout, 3 LN2 fill, 4 visual inspection, 5 QR scan, 6-8 power chain, 9-12 adaptor boards,
  13-14 data chain, 15-17 cable bundle, 18-20 install in CTS, 21-23 remove from CTS, 24-25 bundle off,
  26-27 data chain off, 28-29 boards off, 30-31 power cables off, 32 / 33 package PASS / FAIL, 34 accessories back.
  Page 35 (STOP, call the Tech Coordinator) is not used yet. The old "Components & Tools" popup was dropped (now on page 1).
- `CRP_Patch_Panel_QC/init_setup.csv` copied from the main `init_setup.csv` (moved to the BNL_CE test site); old file kept as `init_setup.csv.old_site`.
- Desktop launcher "CTS Patch Panel QC" -> `~/cts_patch_panel.sh` (tmux session `cts_patch_panel_qc`).

### 2026-11-03 (commit e08fad7 "update item 6 analysis")
- **Item 17 only for board rev L and later.** Rev D-K boards are judged on items 1-16; rev L-T (or unknown rev) on items 1-17.
  The rev letter is taken from the FEMB ID (`1865-1X` / `1826-1X`).
  - Logic: `QC_components/report_style.py` (`board_rev`, `required_items`, `ITEM17_FIRST_REV = 'L'`).
  - Used by the Final Report (`All_Report.py: final_report`) and by the warm/cold pass check (`qc_results.py: analyze_test_results`),
    which drives the console summary, e-mail and disassembly result.
  - On older boards item 17 is still shown if it was run, marked "not counted"; if not run it shows N/A.
- **Item 6 linear-range limit** (`QC_tools.py: GetGain`, 200 mV non-SGP1 branch):
  DAC >= 55 at 14 mV/fC (fine scan, step 1), DAC >= 48 at 4.7 / 7.8 / 25 mV/fC (coarse scan, step 8). Was DAC >= 40 for all.
  - Basis: 515 board-runs; normal channels are >= 56 at 14 mV/fC and 48 or 56 at the other gains.
  - Triggered by BNL_FEMB_IO-1826-1L_00027 ch17 (LN, 2026-08-03): gain +11 %, linear range DAC 53; it passed under the old limit.
    It was normal in the 2026-09-28 retest, so the likely cause is the Aug 3 setup (connector / cable / CE box).
  - Temporary value; a full threshold study is still to do.
- **Console result fix** (`All_Report.py: section_report`): `if Status:` -> `if Status == 'P':`. Before, a failed item was printed as PASS.
- **Engineering-style reports**: item reports and the Final Report use shared blocks from `QC_components/report_style.py`
  (header table, PASS/FAIL badges, summary table, footer); `md_to_html_converter.py` CSS updated.

### 2026-10-22 (commit 2985580)
- **Item 5 noise plots** (`QC_components/rms_plot.py`, called from `QC_report.py`): All_Configuration figure in a 2x4 layout,
  a fixed colour-blind-safe colour per gain, a one-line colour key and larger text.

### Not changed on purpose / open items
- CHKPulse criteria: not modified (to be corrected later by the maintainer).
- Threshold study for Item 6 (relative-to-board-median check, RT vs LN limits): to do.
- E-mail "Overall Result" line (`total_faults == 0`) ignores missing items: not fixed yet.
- Item 6 Line_range plot y-axis label says mV but the unit is fC: not fixed yet.
