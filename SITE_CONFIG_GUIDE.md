# Test Site Configuration and Update Guide

This guide is for each CTS test site. It lists which files hold **site-local information**,
and how to pull new code **without losing** those local settings.

Applies to the FEMB QC flow (`CTS_FEMB_QC_top.py` -> `qc_utils.py` -> `cts_ssh_FEMB.py`)
and, where noted, to the CRP patch-panel flow in `CRP_Patch_Panel_QC/`.

---

## 0. Current release

| | |
|---|---|
| Release | **v2.0-CTS2025** — https://github.com/lkebnl/BNL_CE_WIB_SW_QC/releases/tag/v2.0-CTS2025 |
| Tag / branch / commit | `v2.0-CTS2025` on branch `CTS_2025`, commit `7e63445` ("correct init item", 2026-12-04) |
| Published | 2026-12-03 (tag moved to `7e63445` on 2026-12-04) |
| Previous release | `CTS_FEMB_QC` (commit `b3439ce`, 2026-05-01) |
| Full changelog | https://github.com/lkebnl/BNL_CE_WIB_SW_QC/compare/CTS_FEMB_QC...v2.0-CTS2025 |

Main changes since `CTS_FEMB_QC` (10 commits): RMS / noise improvements, item 6 analysis update,
CRP patch-panel flow integrated (`CRP_Patch_Panel_QC/`), corrected CTS control logic
(`cts_cryo_uart.py`), corrected FEMB powering logic,
site ID key renamed to `Test_Site` in `init_setup.csv`, and this guide added.

**Site settings when moving from `CTS_FEMB_QC` to `v2.0-CTS2025`:**

- `init_setup.csv`: one key renamed: the first line `karTest_Site` is now **`Test_Site`**. All other keys are the same;
  only BNL's own values changed (`PS_Mode`, `email_receiver`, `Shifter_Log_URL`). **Keep your own file** and
  rename its first key to `Test_Site`. The code reads `Test_Site` first and still accepts `karTest_Site`.
- `cts_cryo_uart.py`: heavily rewritten, but the CTS serial port is still set in the same place
  (`CTS_PORT_LINUX` / `CTS_PORT_WINDOWS`, lines 17-20). Re-enter your port in the new file.
- WIB IP (`192.168.121.123`) and WIB-side path are unchanged.

> The release contains **BNL's** `init_setup.csv` (BNL_CTS_01 site ID, Rigol ID, emails).
> Do not run QC with it at another site. Replace it with your site file (section 1.1) before the first run.

### 0.1 New installation of v2.0-CTS2025

```bash
git clone --branch v2.0-CTS2025 git@github.com:lkebnl/BNL_CE_WIB_SW_QC.git
# or HTTPS: git clone --branch v2.0-CTS2025 https://github.com/lkebnl/BNL_CE_WIB_SW_QC.git
cd BNL_CE_WIB_SW_QC
```

You can also download the source zip / tar.gz from the release page. Then:

1. Replace `init_setup.csv` with your site values (section 1.1). Use `CRP_Patch_Panel_QC/init_setup.csv` too if you run the CRP flow.
2. Set your CTS serial port in `cts_cryo_uart.py` (section 1.2).
3. Empty the runtime files `femb_info.csv`, `femb_info_implement.csv` and `current_qc_paths.json` (section 1.4).
4. Set up the SSH key, Python environment and USB permissions (sections 1.3 and 2).

### 0.2 Upgrading an existing site to v2.0-CTS2025

Follow section 3. Use `git checkout v2.0-CTS2025` as the update step.

---

## 1. Site-local files (keep these when you update)

### 1.1 `init_setup.csv` — main site configuration

Format: one `key,value` per line. Keep the key names exactly as shown.

| Key | Meaning | Example (BNL_CTS_01) |
|---|---|---|
| `Test_Site` | Test-stand ID, used in folder names, reports and emails. Older site files may use the old name `karTest_Site`; the code still accepts it, but please rename it to `Test_Site`. | `BNL_CTS_01` |
| `Tech_site_email` | Site contact email | `xxx@bnl.gov` |
| `Tech_Coordinator` | Site contact name | `LKE` |
| `QC_data_root_folder` | Local root folder for data and reports | `/mnt/data/` |
| `Rigol_PS_ID` | VISA resource string of the site's Rigol PSU (see section 2) | `USB0::0x1AB1::0x0E11::DP8C184550857::INSTR` |
| `PS_Control_Mode` | `USB` = control Rigol by USB; `MANUAL` = tester sets the PSU by hand | `USB` |
| `PS_Mode` | `auto` / `manual` power-supply handling in the main flow | `auto` |
| `Rigol_PS_for_WIB` | Not read by the current code; keep for reference | `True` |
| `CTS_Mode` | `auto` = control the CTS cryo box by serial; `manual` = tester operates it | `auto` |
| `CTS_LN2_AM`, `CTS_LN2_PM` | LN2 fill settings (s) | `1800`, `1200` |
| `CTS_LN2_Fill_Wait` | Wait after LN2 fill (s) | `1800` |
| `CTS_Warmup_Wait` | Wait for warm-up (s) | `3600` |
| `Network_Upload_Path` | Where reports are uploaded / copied | `/data/rtss/femb/` |
| `email_receiver` | Default notification receiver (updated at each run start) | |
| `email_mode` | `on` / `off` | `on` |
| `Email_Sender`, `Email_Password` | Sending Gmail account + app password | |
| `toy_TPC` | `y` / `n` | `y` |
| `Shifter_Log_URL` | Link to the site's shifter log | |

If `init_setup.csv` is missing, the program creates a default one with BNL values.
**Always put the real site file in place.**

`CRP_Patch_Panel_QC/init_setup.csv` has the same keys for the CRP patch-panel flow.

### 1.2 Hard-coded values in Python / scripts (edit only if your site differs)

| File | Item | Current value |
|---|---|---|
| `cts_cryo_uart.py:17-20` | CTS cryo serial port: `CTS_PORT_LINUX`, `CTS_PORT_WINDOWS` | `None` (then `/dev/ttyACM1` is used), `'COM5'` |
| `cts_ssh_FEMB.py` | WIB IP: `wibip` on line 19 **and** about 20 literal copies of `root@192.168.121.123` in the file | `192.168.121.123` |
| `cts_ssh_FEMB.py` | WIB-side software path `/home/root/BNL_CE_WIB_SW_QC/...` (lines ~528, 536, 1016-1018, 1375, 1429) | `/home/root/BNL_CE_WIB_SW_QC` |
| `CRP_Patch_Panel_QC/cts_ssh_FEMB.py:24` | `WIB_SW_DIR` for the CRP flow | `/home/root/BNL_CE_WIB_SW_QC/CRP_Patch_Panel_QC` |
| `ssh_key/Item12_copy_ssh.py:28-33` | `REMOTES` (WIB IP list), `USER`, `PASSWORD` | `192.168.121.123`, `root` |
| `create_shortcuts.ps1:17-18` (Windows only) | `$projectDir`, `$condaBase` | `C:\Users\...`, `C:\ProgramData\anaconda3` |

If your site uses the default WIB IP `192.168.121.123` and the default WIB path, only the
CTS serial port normally needs a local edit.

### 1.3 Per-machine setup (not in the repo)

- SSH key from the PC to the WIB: run once with `GUI/setup_ssh.py` or `ssh_key/Item12_copy_ssh.py`.
- Python / conda environment: `environment.yml` or `requirements.txt` (same for all sites).
- Linux: USB permission for the Rigol PSU and the CTS serial port (see section 2).

### 1.4 Runtime files — do NOT copy between sites

These are rewritten by the program on every run. Start a new site with empty files (the
program creates them if missing). Local changes to them can be discarded at update time.

- `femb_info.csv` — tester, FEMB serial numbers SLOT0-3, test_site, CE-box comment, data path
- `femb_info_implement.csv` — copy generated and sent to the WIB
- `current_qc_paths.json` — data/report paths of the latest run
- Same three files in `CRP_Patch_Panel_QC/`

Not used by the CTS flow (no need to edit): `Path.py` (legacy paths), `timing.cfg`, `readback/*.csv`.

---

## 2. Rigol power supply

**In `init_setup.csv`:** only these keys are read for the PSU:

- `Rigol_PS_ID` — the VISA resource string. **It is different for every PSU unit** (it contains the serial number).
- `PS_Control_Mode` — `USB` or `MANUAL`.
- `PS_Mode` — `auto` or `manual`.

To find your `Rigol_PS_ID`, connect the PSU by USB and run:

```bash
python -c "import pyvisa; print(pyvisa.ResourceManager().list_resources())"
```

Copy the `USB0::0x1AB1::...::INSTR` entry into `init_setup.csv`.

**Outside `init_setup.csv`** (these are the same at every site; check them only if your hardware differs):

- PSU model: `GUI/Rigol_DP800.py` looks for USB vendor/product ID `0x1AB1` / `0x0E11` (Rigol DP800 series,
  e.g. DP832). A different Rigol model may have a different product ID.
- Output settings: `CTS_FEMB_QC_top.py` sets **CH1 and CH2 to 12.0 V / 3.0 A** (lines ~1656, 2150, 2473).
  Wire the WIB power to CH1/CH2 as at BNL.
- Linux USB permission: the user running QC must be able to access the USB device (udev rule
  or group membership). If the connection fails, the code retries 5 times, emails the site, then
  offers to switch to MANUAL mode.

---

## 3. How to update the code without losing local settings

### 3.1 Recommended: back up, pull, restore (Linux / Git Bash)

Run from the repo folder:

```bash
# 1. Back up the site files
BK=~/site_config_backup_$(date +%Y%m%d_%H%M%S)
mkdir -p "$BK/CRP_Patch_Panel_QC"
cp init_setup.csv cts_cryo_uart.py cts_ssh_FEMB.py "$BK/"
cp CRP_Patch_Panel_QC/init_setup.csv "$BK/CRP_Patch_Panel_QC/" 2>/dev/null
cp ssh_key/Item12_copy_ssh.py create_shortcuts.ps1 "$BK/" 2>/dev/null

# 2. Throw away runtime files, then update
git checkout -- femb_info.csv femb_info_implement.csv current_qc_paths.json
git checkout -- CRP_Patch_Panel_QC/femb_info.csv CRP_Patch_Panel_QC/femb_info_implement.csv CRP_Patch_Panel_QC/current_qc_paths.json
git stash            # keep any other local edits
git fetch origin --tags
git checkout v2.0-CTS2025    # a release tag (recommended for production QC)
                             # or: git checkout CTS_2025 && git pull   (latest development code)
git stash pop        # if a conflict appears, see 3.2

# 3. Restore the site configuration
cp "$BK/init_setup.csv" .
cp "$BK/CRP_Patch_Panel_QC/init_setup.csv" CRP_Patch_Panel_QC/ 2>/dev/null
```

Do **not** copy the backed-up `.py` files back over the new code. They may contain other
updates. Instead, re-apply only your site values from section 1.2 (CTS port, WIB IP if
different) to the new files:

```bash
diff "$BK/cts_cryo_uart.py" cts_cryo_uart.py
diff "$BK/cts_ssh_FEMB.py"  cts_ssh_FEMB.py
```

### 3.2 If `git stash pop` reports a conflict

- In `init_setup.csv`: keep **your** version (`cp "$BK/init_setup.csv" .`), then add any **new keys**
  that came with the update (compare with `git show HEAD:init_setup.csv`).
- In a `.py` file: keep the new code and re-enter only your site values from section 1.2.
- Then: `git add <file>` and `git stash drop`.

### 3.3 After updating — quick check

1. `init_setup.csv` shows your site ID, data folder, Rigol ID and email.
2. `cts_cryo_uart.py` has your CTS serial port.
3. `ping 192.168.121.123` (or your WIB IP) works, and `ssh root@<WIB IP>` logs in without a password.
4. The PSU is detected (the command in section 2 lists it).
5. Read the **Change Log** in `README.md` for new `init_setup.csv` keys or behavior changes.
6. `git describe --tags` shows the release you are running, e.g. `v2.0-CTS2025`. Write it in the shifter log.

---

## 4. Notes

- `init_setup.csv` is tracked in git and contains the email password. Do not push your site's
  `init_setup.csv` back to the shared repo.
- A new key added to `init_setup.csv` upstream will be announced in the README Change Log.
  Add it to your local file after updating.
