# ============================================================================
# CTS FEMB QC Top Level Script
# CRP Patch Panel Quality Control System for DUNE
# ============================================================================

# ----------------------------------------------------------------------------
# Module Imports
# ----------------------------------------------------------------------------
# 1. Module Imports - System and third-party libraries
import cts_ssh_FEMB as cts
import cts_cryo_uart
import csv
import colorama
from colorama import Fore, Style
import GUI.pop_window as pop
import GUI.State_List as state
import GUI.Rigol_DP800 as rigol
import GUI.send_email as send_email
from datetime import datetime
import os
import time
import sys
import subprocess
import threading
import webbrowser

# Import QC modules - Custom utility modules
from qc_utils import timer_count, countdown_timer, check_fault_files, QC_Process, close_terminal, check_checkout_result, save_qc_paths, CHECKOUT_USER_EXIT
from qc_power import safe_power_off, ManualPowerSupply
from qc_ui import confirm_function, get_email
from qc_results import handle_qc_results, display_qc_results

# ----------------------------------------------------------------------------
# UI Helper Functions
# ----------------------------------------------------------------------------
def print_phase_header(phase_num, total_phases, title, estimated_time=None):
    """Print a standardized phase header with progress tracking"""
    print("\n" + Fore.CYAN + "=" * 70)
    progress = f"[Phase {phase_num}/{total_phases}]"
    time_str = f" (Est. {estimated_time})" if estimated_time else ""
    print(f"  {progress} {title.upper()}{time_str}")
    print("=" * 70 + Style.RESET_ALL + "\n")

def print_step(step_desc, step_num=None, total_steps=None, estimated_time=None):
    """Print a standardized step with optional numbering and time estimate"""
    step_prefix = ""
    if step_num and total_steps:
        step_prefix = f"[{step_num}/{total_steps}] "
    time_str = f" (est. {estimated_time})" if estimated_time else ""
    print(Fore.CYAN + f"▶ {step_prefix}{step_desc}{time_str}" + Style.RESET_ALL)

def print_status(status_type, message):
    """Print a standardized status message
    status_type: 'success', 'error', 'warning', 'info'
    """
    icons = {
        'success': ('✓', Fore.GREEN),
        'error': ('✗', Fore.RED),
        'warning': ('⚠', Fore.YELLOW),
        'info': ('ℹ', Fore.CYAN)
    }
    icon, color = icons.get(status_type, ('•', Fore.WHITE))
    print(color + f"{icon} {message}" + Style.RESET_ALL)

def print_separator(char="-", length=70):
    """Print a separator line"""
    print(Fore.CYAN + char * length + Style.RESET_ALL)

def cts_fallback_to_manual(step_name):
    """
    Automatic CTS control failed at step_name (the tester chose to take over
    manually): run this step and every later CTS step with the manual
    instructions.
    """
    global cryo_auto_mode, cts_manual_mode
    cryo_auto_mode = False
    cts_manual_mode = True
    print_status('warning', f"CTS automatic control failed at: {step_name}")
    print(Fore.YELLOW + "⚠️  Switched to MANUAL CTS mode - follow the instructions below to continue." + Style.RESET_ALL)

def confirm_cts_state(state_text):
    """Ask the operator to set the CTS by hand and confirm with 'Y'."""
    while True:
        ans = input(Fore.YELLOW + f"Please set CTS to {state_text}, then enter 'Y' >> " + Style.RESET_ALL)
        if ans.strip().upper() == 'Y':
            print_status('success', f"CTS {state_text} confirmed")
            return
        print_status('error', "Invalid input. Please enter 'Y'")

def manual_warm_gas_purge(minutes=20):
    """Manual warm gas purge: STATE 2, countdown, back to STATE 1 (IDLE)."""
    print("\n" + Fore.YELLOW + "=" * 70)
    print(f"  MANUAL WARM GAS PURGE REQUIRED ({minutes} minutes)")
    print("=" * 70 + Style.RESET_ALL)
    confirm_cts_state("STATE 2 (Warm Gas)")
    countdown_timer(
        total_seconds=minutes*60,
        message=f"CTS Warm Gas Purge ({minutes} min)",
        allow_skip=True
    )
    print(Fore.GREEN + "\n✓ Warm gas purge time elapsed" + Style.RESET_ALL)
    confirm_cts_state("STATE 1 (IDLE)")

def print_progress_bar(current, total, prefix="Progress", length=40):
    """Print a progress bar"""
    percent = int((current / total) * 100)
    filled = int((current / total) * length)
    bar = "█" * filled + "░" * (length - filled)
    print(f"\r{Fore.CYAN}{prefix}: [{bar}] {percent}%{Style.RESET_ALL}", end="")
    if current == total:
        print()  # New line when complete

def get_failed_slot_from_path(report_path):
    """
    Extract slot information from report path.
    Report path ends with _S0 (slot0) or _S1 (slot1).

    Args:
        report_path: Path like /mnt/data/FEMB_QC/Report/.../FEMBXXX_S1

    Returns:
        str: "Slot 0", "Slot 1", or "Unknown Slot"
    """
    if not report_path:
        return "Unknown Slot"

    # Check the end of the path for slot indicator
    path_str = str(report_path).rstrip('/')
    if path_str.endswith('_S0'):
        return "Slot 0 (TOP)"
    elif path_str.endswith('_S1'):
        return "Slot 1 (BOTTOM)"
    else:
        # Try to find _S0 or _S1 anywhere in the path
        if '_S0' in path_str and '_S1' not in path_str:
            return "Slot 0 (TOP)"
        elif '_S1' in path_str and '_S0' not in path_str:
            return "Slot 1 (BOTTOM)"
        elif '_S0' in path_str and '_S1' in path_str:
            return "Both Slots"
        else:
            return "Unknown Slot"

def background_timer_reminder(wait_seconds, task_name, ready_message, cryo=None):
    def timer_thread():
        # Wait for the full duration
        time.sleep(wait_seconds)
        if cryo is not None:
            try:
                cryo.cryo_warmgas_finish(interactive=False)
            except Exception:
                pass
    timer = threading.Thread(target=timer_thread, daemon=True)
    timer.start()
    return timer

def update_email_receiver_in_config(email_receiver):
    try:
        config_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "init_setup.csv")
        config_data = {}

        # Read existing config
        if os.path.exists(config_file):
            with open(config_file, mode='r', newline='', encoding='utf-8-sig') as file:
                reader = csv.reader(file)
                for row in reader:
                    if len(row) == 2:
                        config_data[row[0].strip()] = row[1].strip()

        # Update email_receiver
        config_data['email_receiver'] = email_receiver

        # Write back to file
        with open(config_file, mode='w', newline='', encoding='utf-8-sig') as file:
            writer = csv.writer(file)
            for key, value in config_data.items():
                writer.writerow([key, value])

        print(Fore.GREEN + f"  ✓ Email receiver saved to config: {email_receiver}" + Style.RESET_ALL)
    except Exception as e:
        print(Fore.YELLOW + f"  ⚠ Warning: Could not save email to config: {e}" + Style.RESET_ALL)


def parse_assembly_data_from_comment(comment_str):
    """Parse the 'comment' field written during Phase 1 assembly.
    Patch Panel QC tests a single unit per run, so the comment only carries
    one Patch Panel SN and HWDB QR ID
    (format: 'PatchPanel_SN=<value>,HWDB_QR=<value>')."""
    data_dict = {}
    for part in comment_str.split(','):
        if '=' in part:
            key, value = part.split('=', 1)
            data_dict[key.strip()] = value.strip()
    return {
        'patch_panel_sn': data_dict.get('PatchPanel_SN', ''),
        'hwdb_qr': data_dict.get('HWDB_QR', ''),
    }

print(Fore.YELLOW + "⚠ WARNING: Do not open the CTS during LN₂ filling." + Style.RESET_ALL)
print(Fore.YELLOW + "⚠ WARNING: Do not touch LN₂. Risk of serious injury." + Style.RESET_ALL)

script = "CTS_Real_Time_Monitor.py"
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

# Pop-up pictures: page N of GUI/CRP_Patch_Panel_CTS_QC_popup_v5.pdf is GUI/output_pngs/N.png
# (regenerate with: python3 GUI/slides_converter.py)
def popup_png(page):
    return os.path.join(ROOT_DIR, "GUI", "output_pngs", "%d.png" % page)


def show_popup_pages(title, pages):
    """Show the slide pages one after another; each one needs Confirm."""
    for k, page in enumerate(pages, start=1):
        t = title if len(pages) == 1 else "%s (%d/%d)" % (title, k, len(pages))
        pop.show_image_popup(title=t, image_path=popup_png(page))


MAIN_SCRIPT = os.path.basename(os.path.abspath(__file__))

wcdata_path = None
wcreport_path = None
wqdata_path = None
wqreport_path = None
lcdata_path = None
lcreport_path = None
lqdata_path = None
lqreport_path = None
fcdata_path = None
fcreport_path = None
ps_manual_mode = False   # default; overridden after config is loaded
cts_manual_mode = False  # default; overridden after config is loaded
colorama.init()
print(ROOT_DIR)
technician_csv = os.path.join(ROOT_DIR, "init_setup.csv")
csv_file = os.path.join(ROOT_DIR, "femb_info.csv")
csv_file_implement = os.path.join(ROOT_DIR, "femb_info_implement.csv")
if not os.path.exists(technician_csv):
    with open(technician_csv, 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['TechnicianID', 'Lingyun Ke'])
        writer.writerow(['test_site', 'BNL'])
        writer.writerow(['QC_data_root_folder', '/home/dune/'])
        writer.writerow(['Email', 'LKE@BNL.GOV'])
    print(Fore.GREEN + f"✓ Created and initialized: {technician_csv}" + Style.RESET_ALL)
if not os.path.exists(csv_file):
    open(csv_file, 'w').close()
    print(Fore.GREEN + f"✓ Created: {csv_file}" + Style.RESET_ALL)
if not os.path.exists(csv_file_implement):
    open(csv_file_implement, 'w').close()
    print(Fore.GREEN + f"✓ Created: {csv_file_implement}" + Style.RESET_ALL)
print('\n')
print(Fore.CYAN + "=" * 70)
print("  WELCOME TO CTS CRP PATCH PANEL QC SYSTEM")
print("  Brookhaven National Laboratory (BNL)")
print("=" * 70 + Style.RESET_ALL)
print(Fore.YELLOW + "\nI acknowledge the connectors on CRP patch panel are fragile, and I will handle them tenderly and carefully." + Style.RESET_ALL)
while True:
    input_name = input('Please enter your name to acknowledge:\n' + Fore.YELLOW + '>> ' + Style.RESET_ALL).strip()
    if input_name:
        break
    print_status('error', "Name is required to acknowledge.")
receiver = get_email()
update_email_receiver_in_config(receiver)
print(Fore.YELLOW + "\nIs there a CRP Patch Panel test structure in the CTS chamber now?" + Style.RESET_ALL)
print("  " + Fore.GREEN + "'N'" + Style.RESET_ALL + " - No, this is a fresh start (normal flow)")
print("  " + Fore.CYAN + "'Y'" + Style.RESET_ALL + " - Yes")
is_2nd_ce_box = False
while True:
    ce_box_input = input(Fore.YELLOW + '>> ' + Style.RESET_ALL).strip().upper()
    if ce_box_input in ['N', 'NO']:
        is_2nd_ce_box = False
        print_status('info', "Normal flow - starting fresh QC cycle")
        break
    elif ce_box_input in ['Y', 'YES']:
        print(Fore.YELLOW + "\nAre you going to assembly another CRP Patch Panel test structure (Y/N) ?" + Style.RESET_ALL)
        print("  " + Fore.GREEN + "'N'" + Style.RESET_ALL + " - No, Exit the script ...")
        print("  " + Fore.CYAN + "'Y'" + Style.RESET_ALL + " - Yes, CRP Patch Panel assembly ONLY mode – Prepare CRP Patch Panels for next QC run")
        while True:
            ce_box_input_2 = input(Fore.YELLOW + '>> ' + Style.RESET_ALL).strip().upper()
            if ce_box_input_2 in ['N', 'NO']:
                print("Enter 'exit' to close the script")
                exit()
            elif ce_box_input_2 in ['Y', 'YES']:
                is_2nd_ce_box = True
                print_status('info', "2nd CRP Patch Panel mode - preparing for back-to-back testing")
                break
            else:
                print_status('error', "Invalid input. Please enter 'Y' or 'N'")
        break
    else:
        print_status('error', "Invalid input. Please enter 'Y' or 'N'")
if is_2nd_ce_box:
    print(Fore.CYAN + "\n" + "=" * 70)
    print("  2nd CRP PATCH PANEL TEST STRUCTURE ASSEMBLY")
    print("=" * 70 + Style.RESET_ALL)

    # Show CE Support Structure assembly instructions
    print(Fore.GREEN + "\n📋 Please assemble the CRP Patch Panel test structure:" + Style.RESET_ALL)
# os.system(f'pkill -f "{script}"')
time.sleep(1)

### Launch monitoring script in minimal-size terminal
# current_dir = os.path.dirname(os.path.abspath(__file__))
# os.system(f'gnome-terminal --title="CTS Monitor" --hide-menubar --geometry=15x5-0-0 --working-directory="{current_dir}" -- bash -c "python3 {script}; exec bash" &')
# print(f"✓ check CTS Monitor Launched" + Fore.GREEN + "(A terminal for real time analysis is launched, please minimize it.)" + Style.RESET_ALL)

cts_config = {}
try:
    with open(technician_csv, mode='r', newline='', encoding='utf-8-sig') as file:
        reader = csv.reader(file)
        for row in reader:
            if len(row) == 2:
                key, value = row
                cts_config[key.strip()] = value.strip()
except Exception as e:
    print(Fore.YELLOW + f"⚠ Warning: Could not load CTS configuration: {e}" + Style.RESET_ALL)

sender = cts_config.get('Email_Sender', 'bnlr216@gmail.com')
password = cts_config.get('Email_Password', 'vvef tosp minf wwhf')
send_email.set_email_mode(cts_config.get('email_mode', 'on').strip().lower() == 'on')
shifter_log_url = cts_config.get('Shifter_Log_URL', "https://docs.google.com/document/d/1Eaa8iv3Nb6AcCbxcXl-iK9pYBfZ5Rx7T7D97M3HINTU/edit?tab=t.rqq2khceqgk2")
print(f"Please open shifter log link in Chrome: {shifter_log_url}")
try:
    chrome_path = webbrowser.get('google-chrome')
    chrome_path.open(shifter_log_url)
except webbrowser.Error:
    # Fallback to default browser if Chrome not found
    webbrowser.open(shifter_log_url)
link_opened = input("Did the link open? (y/n): ").strip().lower()
if link_opened != 'y':
    print(f"Please manually open the link in Chrome: {shifter_log_url}")
    
print('Initial Setup Review')
pop.show_image_popup(
    title="Initial Checkout - Safety & Test Components",
    image_path=popup_png(1)
)
print(Fore.YELLOW + "⚠ ESD Reminder: discharge yourself (wrist strap / grounded mat) before handling the Patch Panel." + Style.RESET_ALL)
# confirm_function("Confirm ESD precautions are in place")

if not is_2nd_ce_box:
    print(Fore.CYAN + "\nInitial CTS setup checklist:" + Style.RESET_ALL)
    print("  • CTS chamber and accessory trays are present and organized")
    print("  • Required tools/cables for Patch Panel assembly are on hand")
    confirm_function("Confirm CRP Patch Panel batch are ready")

if not is_2nd_ce_box:
    try:
        cts_ln2_fill_wait = int(cts_config.get('CTS_LN2_Fill_Wait', 1800))  # Default 30 min
        cts_warmup_wait = int(cts_config.get('CTS_Warmup_Wait', 3600))     # Default 60 min
        # Optional warm gas pre-conditioning before Cold QC — purges ambient
        # moisture from the CTS chamber so it does not freeze into ice when
        # cold gas immediately follows. Default 0 (skip) preserves the BNL
        # workflow; UC sets 300 s in init_setup.csv.
        cts_warmup_precool_wait = int(cts_config.get('CTS_Warmup_PreCool_Wait', 0))
    except ValueError:
        cts_ln2_fill_wait = 1800
        cts_warmup_wait = 3600
        cts_warmup_precool_wait = 0
        print(Fore.YELLOW + "⚠ Invalid CTS wait time values in config, using defaults" + Style.RESET_ALL)
    ps_manual_mode = cts_config.get('PS_Mode', 'auto').strip().lower() == 'manual'
    if ps_manual_mode:
        print_status('info', "Power supply mode: MANUAL (operator will control power supply manually)")
    else:
        print_status('info', "Power supply mode: AUTO (Rigol power supply controller)")
    cts_manual_mode = cts_config.get('CTS_Mode', 'auto').strip().lower() == 'manual'
    if cts_manual_mode:
        print_status('info', "CTS UART mode: MANUAL (operator will control CTS manually)")
    else:
        print_status('info', "CTS UART mode: AUTO (cts_cryo_uart controller)")
    print(Fore.CYAN + "\n" + "=" * 70)
    print("  CTS CRYOGENIC SYSTEM INITIALIZATION")
    print("=" * 70 + Style.RESET_ALL)
    pop.show_image_popup(
        title="CTS Initial Checkout - 12V Power & Chamber Closed Check",
        image_path=popup_png(2)
    )
    while True:
        print(Fore.CYAN + "Please confirm the CTS is power on" + Style.RESET_ALL)
        com = input(Fore.YELLOW + "  Type 'CTS12V on' to confirm >> " + Style.RESET_ALL)
        if com.strip().lower() == 'cts12v on':
            break
        print(Fore.RED + "  Invalid input. Please type 'CTS on'." + Style.RESET_ALL)
    if cts_manual_mode:
        cryo = None
        cryo_auto_mode = False
        print_status('info', "Manual mode: operator will control CTS cryogenic system")
    else:
        cryo = cts_cryo_uart.cryobox()
        _cryo_connected = False
        while not _cryo_connected:
            cryo_initialized = cryo.cts_init_setup()
            if cryo_initialized:
                cryo_auto_mode = True
                _cryo_connected = True
                print_status('success', "CTS cryogenic box connected via USB - automatic control enabled")
            else:
                if cryo.manual_flg:
                    print_status('warning', "CTS cryogenic box not found")
                else:
                    print_status('error', "CTS initialization failed")
                print(Fore.YELLOW + "\nOptions:" + Style.RESET_ALL)
                print("  M - Switch to manual mode (operator controls CTS)")
                print("  R - Retry connection")
                _cryo_choice = input(Fore.YELLOW + "Enter choice (M/R) >> " + Style.RESET_ALL).strip().upper()
                if _cryo_choice == 'M':
                    cts_manual_mode = True
                    cryo_auto_mode = False
                    _cryo_connected = True
                    print_status('info', "Switched to MANUAL CTS mode - operator will control CTS manually")
                else:
                    print_status('info', "Retrying CTS connection...")

    print(Fore.CYAN + "=" * 70 + Style.RESET_ALL + "\n")

### 7. LN2 Dewar Level Check and Refill
# Determine shift and set dewar level threshold (needed for both modes)
hour = datetime.now().hour
if 1 <= hour <= 11:
    DEWAR_LEVEL_THRESHOLD = 1000
    shift_name = " "
else:
    DEWAR_LEVEL_THRESHOLD = 1000
    shift_name = " "
if not is_2nd_ce_box:
    print(Fore.CYAN + "\n" + "=" * 70)
    print("  LN₂ DEWAR LEVEL CHECK")
    print("=" * 70 + Style.RESET_ALL)

    print(Fore.CYAN + f"Current Shift: {shift_name}" + Style.RESET_ALL)
    # print(Fore.CYAN + f"Required Dewar Level: >= {DEWAR_LEVEL_THRESHOLD}" + Style.RESET_ALL)
    print(Fore.CYAN + f"Required Dewar Level: >= 1000" + Style.RESET_ALL)

    if cryo_auto_mode:
        # Automatic mode - check dewar level via CTS with verification loop
        refill_needed = True
        refill_performed = False  # Track if refill actually happened

        while refill_needed:
            print_status('info', "Checking dewar level via CTS...")
            tc_level, dewar_level = cryo.cts_status()
            if cryo.manual_flg:
                cts_fallback_to_manual("Dewar level check")
                break

            print(Fore.CYAN + f"Current Dewar Level: {dewar_level}" + Style.RESET_ALL)

            if dewar_level < DEWAR_LEVEL_THRESHOLD:
                print_status('warning', f"Dewar level ({dewar_level}) is below {shift_name} threshold ({1000})")
                print(Fore.YELLOW + "⚠️  Dewar refill required!" + Style.RESET_ALL)

                # Show refill instructions
                pop.show_image_popup(
                    title="LN2 Filling (STOP if you are NOT trained)",
                    image_path=popup_png(3)
                )

                # Wait for refill confirmation or skip
                while True:
                    print(Fore.CYAN + "\nHas the 50L dewar been refilled?" + Style.RESET_ALL)
                    print("Enter " + Fore.GREEN + "'Y'" + Style.RESET_ALL + " (Yes) - Refill completed, verify level")
                    print("Enter " + Fore.YELLOW + "'J'" + Style.RESET_ALL + " (Jump) - Skip refill and continue anyway")
                    result = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
                    if result.upper() == 'Y':
                        print(Fore.GREEN + "✓ Dewar refill confirmed." + Style.RESET_ALL)
                        refill_performed = True
                        break
                    elif result.upper() == 'J':
                        # Confirm skip
                        print(Fore.YELLOW + "⚠️  Are you sure you want to skip LN₂ refill?" + Style.RESET_ALL)
                        confirm = input(Fore.YELLOW + "Enter 'Y' to confirm skip: " + Style.RESET_ALL)
                        if confirm.upper() == 'Y':
                            print(Fore.YELLOW + "⏩ Skipping LN₂ refill..." + Style.RESET_ALL)
                            refill_performed = False
                            print_status('warning', f"Dewar level ({dewar_level}) bypass - continuing without refill")
                            refill_needed = False  # Exit outer loop
                            break
                        else:
                            print_status('info', "Skip cancelled. Please refill the dewar.")
                            continue
                    else:
                        print_status('error', "Invalid input. Please enter 'Y' or 'J'")

                # Only verify if user said they refilled (not if they chose to skip)
                if refill_performed and refill_needed:
                    print_status('info', "Verifying dewar level after refill...")
                    tc_level, dewar_level = cryo.cts_status()
                    if cryo.manual_flg:
                        cts_fallback_to_manual("Dewar level check")
                        break
                    print(Fore.CYAN + f"Verified Dewar Level: {dewar_level}" + Style.RESET_ALL)

                    if dewar_level < DEWAR_LEVEL_THRESHOLD:
                        print_status('error', f"Dewar level ({dewar_level}) is still below threshold ({DEWAR_LEVEL_THRESHOLD})")
                        print(Fore.RED + "⚠️  Insufficient LN2 !" + Style.RESET_ALL)
                        while True:
                            print(Fore.CYAN + "\nWhat would you like to do?" + Style.RESET_ALL)
                            print("Enter " + Fore.YELLOW + "'J'" + Style.RESET_ALL + " (Jump) - Skip and continue anyway")
                            print("Enter " + Fore.GREEN + "'R'" + Style.RESET_ALL + " (Retry) - Refill again")
                            result = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
                            if result.upper() == 'J':
                                # Double confirm before skipping
                                if confirm_function("Are you sure you want to skip with insufficient LN2 level?"):
                                    print_status('warning', f"Dewar level ({dewar_level}) bypass")
                                    refill_needed = False  # Exit loop
                                    break
                                else:
                                    print_status('info', "Skip cancelled. Please choose again.")
                                    continue
                            elif result.upper() == 'R':
                                # Loop continues - will show popup and ask for refill again
                                break
                            else:
                                print_status('error', "Invalid input. Please enter 'J' or 'R'")
                    else:
                        print_status('success', f"Dewar level ({dewar_level}) is now sufficient!")
                        refill_needed = False  # Exit loop
            else:
                print_status('success', f"Dewar level ({dewar_level}) is sufficient for {shift_name} shift (>= 1000)")
                refill_needed = False  # Exit loop

        # If refill was performed, start automatic warm gas purge in background (20 minutes)
        if refill_performed and cryo_auto_mode:
            print_status('info', "Starting automatic warm gas purge (20 minutes)...")
            cts_ready_time = cryo.cryo_warmgas_start(waitminutes=20)
            if cts_ready_time:
                print_status('success', "Warm gas purge started in background")
                # Start background timer to set CTS to idle when ready
                background_timer_reminder(
                    wait_seconds=20*60,
                    task_name="CTS Warm Gas Purge",
                    ready_message="CTS WARM GAS PURGE COMPLETE - CTS is ready for testing!",
                    cryo=cryo
                )
                print(Fore.GREEN + "\n✓ You can now proceed with CE assembly (Phase 1)" + Style.RESET_ALL)
                print(Fore.CYAN + "  The system will remind you when CTS is ready.\n" + Style.RESET_ALL)
            else:
                print_status('error', "Warm gas purge failed to start")
                cts_ready_time = None
                cts_fallback_to_manual("Warm gas purge start")

    if not cryo_auto_mode:
        # Manual mode (or auto failed above) - prompt user to check dewar level with verification loop
        print_status('warning', "Manual mode - please check dewar level manually")

        refill_performed = globals().get('refill_performed', False)
        level_sufficient = False

        while not level_sufficient:
            while True:
                print(Fore.CYAN + "\nPlease check the dewar level manually." + Style.RESET_ALL)
                print(Fore.CYAN + f"Required minimum level for {shift_name} shift: {DEWAR_LEVEL_THRESHOLD}" + Style.RESET_ALL)
                print("Is the dewar level sufficient for testing?")
                print("Enter " + Fore.GREEN + "'Y'" + Style.RESET_ALL + " (Yes) or " + Fore.RED + "'N'" + Style.RESET_ALL + " (No, needs refill)")
                result = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)

                if result.upper() in ['Y', 'N']:
                    break
                else:
                    print_status('error', "Invalid input. Please enter 'Y' or 'N'")

            if result.upper() == 'N':
                # Show refill instructions
                pop.show_image_popup(
                    title="LN2 Filling (STOP if you are NOT trained)",
                    image_path=popup_png(3)
                )

                # Wait for refill
                while True:
                    print(Fore.CYAN + "\nHas the 50L dewar been refilled?" + Style.RESET_ALL)
                    print("Enter " + Fore.GREEN + "'Y'" + Style.RESET_ALL + " (Yes) when refill is complete")
                    refill_result = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
                    if refill_result.upper() == 'Y':
                        print(Fore.GREEN + "✓ Dewar refill confirmed." + Style.RESET_ALL)
                        refill_performed = True
                        break

                # Verify dewar level after refill
                while True:
                    print_status('info', "Please verify the dewar level after refill")
                    print(Fore.CYAN + f"Required minimum level: {DEWAR_LEVEL_THRESHOLD}" + Style.RESET_ALL)
                    print("Is the dewar level now sufficient?")
                    print("Enter " + Fore.GREEN + "'Y'" + Style.RESET_ALL + " (Yes) or " + Fore.RED + "'N'" + Style.RESET_ALL + " (No, still insufficient)")
                    verify_result = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)

                    if verify_result.upper() in ['Y', 'N']:
                        break
                    else:
                        print_status('error', "Invalid input. Please enter 'Y' or 'N'")

                if verify_result.upper() == 'Y':
                    print_status('success', "Dewar level verified sufficient")
                    level_sufficient = True  # Exit loop
                else:
                    print_status('error', "Dewar level still insufficient")
                    print(Fore.RED + "⚠️  Please refill again." + Style.RESET_ALL)
                    # Loop continues - will ask for refill again

            elif result.upper() == 'Y':
                print(Fore.GREEN + "✓ Dewar level confirmed sufficient." + Style.RESET_ALL)
                level_sufficient = True  # Exit loop

        # If refill was performed, start manual warm gas purge (20 minutes)
        if refill_performed:
            # Manual warm gas instructions
            print("\n" + Fore.YELLOW + "=" * 70)
            print("  MANUAL WARM GAS PURGE REQUIRED (20 minutes)")
            print("=" * 70 + Style.RESET_ALL)
            print(Fore.CYAN + "Instructions:" + Style.RESET_ALL)
            print("  1. Set CTS to " + Fore.CYAN + "STATE 2 (Warm Gas)" + Style.RESET_ALL)
            print("  2. Wait for 20-minute countdown (you can skip with 'j')")
            print("  3. After countdown, set CTS back to " + Fore.CYAN + "STATE 1 (IDLE)" + Style.RESET_ALL)

            # Ask for confirmation that warm gas mode is set
            while True:
                print(Fore.YELLOW + "\nHave you set CTS to STATE 2 (Warm Gas)?" + Style.RESET_ALL)
                print("Enter " + Fore.GREEN + "'Y'" + Style.RESET_ALL + " when ready")
                confirm_warmgas = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
                if confirm_warmgas.upper() == 'Y':
                    print_status('success', "Warm gas mode confirmed")
                    break
                else:
                    print_status('error', "Invalid input. Please enter 'Y'")

            # Display countdown timer (can be skipped with 'j')
            completed = countdown_timer(
                total_seconds=20*60,
                message="CTS Warm Gas Purge (20 min)",
                allow_skip=True
            )

            print(Fore.GREEN + "\n✓ Warm gas purge time elapsed" + Style.RESET_ALL)
            print(Fore.YELLOW + "⚠️  Please set CTS to STATE 1 (IDLE)" + Style.RESET_ALL)
            while True:
                print("Enter " + Fore.GREEN + "'Y'" + Style.RESET_ALL + " when CTS is set to IDLE")
                idle_confirm = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
                if idle_confirm.upper() == 'Y':
                    print_status('success', "CTS warm gas purge completed")
                    break

    print(Fore.CYAN + "=" * 70 + Style.RESET_ALL + "\n")
else:
    print(Fore.CYAN + "\n" + "=" * 70)
    print("  2nd CRP PATCH PANEL MODE - SKIPPING STARTUP LN₂ CHECK")
    print("=" * 70 + Style.RESET_ALL)
    print_status('info', "LN₂ dewar check will be performed after Phase 1 when chamber is ready")
    print(Fore.CYAN + "=" * 70 + Style.RESET_ALL + "\n")
state_list = [1, 2, 3, 4, 5, 6]
goto_disassembly = False

# ============================================================================
## PHASE 1: PREPARATION
# ============================================================================
if 1 in state_list:
    print_phase_header(1, 6, "Patch Panel Assembly & Setup")

    #### Step 1: Visual Inspection of the board (BEFORE QR / SN scan)
    print_step("Visual Inspection of the Board", 1, 6)
    print_status('info', "Visual inspection popup opening...")
    _vi = pop.show_visual_inspection_popup(
        title="Patch Panel - Visual Inspection",
        image_path=popup_png(4),
        image_scale=1.0   # use to tune size of picture inside pop-up
    )
    visual_inspection_passed = _vi['passed']

    if not visual_inspection_passed:
        # ------------------------------------------------------------------
        # Board FAILED visual inspection: do not assemble it or run any QC.
        # Scan the QR/SN for traceability only, record the failure, and
        # skip straight past Phases 2-6 for this unit.
        # ------------------------------------------------------------------
        print(Fore.RED + "\n" + "=" * 70)
        print("  BOARD FAILED VISUAL INSPECTION")
        print("=" * 70 + Style.RESET_ALL)
        print_status('error', f"Reason: {_vi.get('fail_reason', '')}")
        print(Fore.YELLOW + "This board will NOT be assembled or proceed to QC testing." + Style.RESET_ALL)

        #### Step 2: Scan Patch Panel QR code / SN (record only)
        print_step("Scan Patch Panel QR Code (for record only)", 2, 6)
        _pp = pop.show_patch_panel_scan_popup(
            image_path=popup_png(5),
            image_scale=1.0
        )
        patch_panel_sn = _pp['patch_panel_sn']
        hwdb_qr = _pp['hwdb_qr']
        print_status('info', f"Patch Panel SN recorded: {patch_panel_sn}")
        print_status('info', f"HWDB QR ID recorded: {hwdb_qr}")

        # Record the failure in a dedicated log (separate from femb_info.csv,
        # since this unit never enters a CTS run / QC data folder)
        failed_log = os.path.join(ROOT_DIR, "visual_inspection_failures.csv")
        _log_exists = os.path.exists(failed_log)
        with open(failed_log, mode='a', newline='', encoding='utf-8-sig') as file:
            writer = csv.writer(file)
            if not _log_exists:
                writer.writerow(['Timestamp', 'Tester', 'PatchPanel_SN', 'HWDB_QR', 'FailReason'])
            writer.writerow([
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                input_name, patch_panel_sn, hwdb_qr, _vi.get('fail_reason', '')
            ])
        print_status('success', f"Failure recorded to {failed_log}")

        print(Fore.RED + "\n📋📋📋 LABEL >> Decision <<<" + Style.RESET_ALL)
        print(Fore.RED + "📋📋📋 LABEL >> Put on Red 'NG' sticker near the Patch Panel QR <<<" + Style.RESET_ALL)
        print(Fore.YELLOW + "         Package the Patch Panel and store it in the designated 'Failed Visual Inspection' location.\n" + Style.RESET_ALL)

        try:
            send_email.send_email(
                sender, password, receiver,
                f"CRP Patch Panel FAILED Visual Inspection - {patch_panel_sn}",
                f"""CRP Patch Panel FAILED Visual Inspection

Test Site: {cts_config.get('test_site', 'BNL')}
Tester: {input_name}
CRP Patch Panel SN: {patch_panel_sn}
HWDB QR: {hwdb_qr}
Reason: {_vi.get('fail_reason', '')}

This unit did NOT proceed to QC testing.

Script: {MAIN_SCRIPT}
"""
            )
            print_status('success', "Failure notification email sent")
        except Exception as e:
            print_status('warning', f"Failed to send email: {e}")

        # Skip Phases 2-6 (assembly/QC/disassembly never started for this unit)
        state_list = []
        print(Fore.YELLOW + "\nSkipping remaining assembly and QC phases for this unit." + Style.RESET_ALL)

    else:
        print_status('success', "Visual inspection PASSED")

        #### Step 2: Scan Patch Panel QR code / SN
        print_step("Scan Patch Panel QR Code", 2, 6)
        _pp = pop.show_patch_panel_scan_popup(
            image_path=popup_png(5),
            image_scale=1.0   # use to tune size of picture inside pop-up
        )
        patch_panel_sn = _pp['patch_panel_sn']
        hwdb_qr = _pp['hwdb_qr']
        print_status('success', f"Patch Panel SN recorded: {patch_panel_sn}")
        print_status('success', f"HWDB QR ID recorded: {hwdb_qr}")

        # Patch Panel QC tests a single unit per CTS run (no multi-slot dual-unit
        # split like FEMB QC). The unit is always wired to CTS Slot 2, so
        # SLOT0-SLOT3 -- and everything downstream that reads them (slot_list
        # in cts_ssh_FEMB.py, the slot number CLI arg passed to
        # femb_assembly_chk.py) -- point at Slot 2.
        slot_choice = '2'

        femb_id_0 = patch_panel_sn if slot_choice == '0' else ' '
        femb_id_1 = patch_panel_sn if slot_choice == '1' else ' '
        femb_id_2 = patch_panel_sn if slot_choice == '2' else ' '
        femb_id_3 = patch_panel_sn if slot_choice == '3' else ' '
        print_status('info', f"Patch Panel assigned to Slot {slot_choice}")

        #### Step 3: Install Power Daisy Chain (front plugs, rear plugs, into the support structure)
        print_step("Install Power Daisy Chain", 3, 6)
        show_popup_pages("Power Daisy Chain", [6, 7, 8])
        # confirm_function("Confirm Power Daisy Chain is installed")

        #### Step 4: Install the adaptor boards (support bar, P1, P6, then P2 - P5)
        print_step("Install the adaptor boards", 4, 6)
        show_popup_pages("Adaptor Boards", [9, 10, 11, 12])
        # confirm_function("Confirm all 6 adaptor boards are installed")

        #### Step 5: Install Data Daisy Chain (front plugs, rear plugs)
        print_step("Install Data Daisy Chain", 5, 6)
        show_popup_pages("Data Daisy Chain", [13, 14])
        # confirm_function("Confirm Data Daisy Chain is installed")

        #### Step 6: Connect the Cable Bundle and put Bar B on
        print_step("Connect the Cable Bundle", 6, 6)
        show_popup_pages("Cable Bundle", [15, 16, 17])
        # confirm_function("Confirm Cable Bundle is connected and Bar B is on")

        # Update Record CSV
        print()
        csv_data = {}
        with open(csv_file, mode='r', newline='', encoding='utf-8-sig') as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 2:
                    key, value = row
                    csv_data[key.strip()] = value.strip()

        with open(technician_csv, mode='r', newline='', encoding='utf-8-sig') as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 2:
                    key, value = row
                    csv_data[key.strip()] = value.strip()

        if 'tester' not in csv_data:
            csv_data['tester'] = 'sgao'
        else:
            csv_data['tester'] = input_name
        if 'SLOT0' not in csv_data:
            csv_data['SLOT0'] = 'H01'
        else:
            # If slot is marked as EMPTY, store as single space ' '
            csv_data['SLOT0'] = ' ' if femb_id_0 == 'EMPTY' else femb_id_0
        if 'SLOT1' not in csv_data:
            csv_data['SLOT1'] = 'H02'
        else:
            # If slot is marked as EMPTY, store as single space ' '
            csv_data['SLOT1'] = ' ' if femb_id_1 == 'EMPTY' else femb_id_1
        csv_data['SLOT2'] = ' ' if femb_id_2 == 'EMPTY' else femb_id_2
        csv_data['SLOT3'] = ' ' if femb_id_3 == 'EMPTY' else femb_id_3
        if 'Test_Site' in csv_data:            # init_setup.csv site ID (v2.0-CTS2025+)
            csv_data['test_site'] = csv_data['Test_Site']
        elif 'karTest_Site' in csv_data:       # old init_setup.csv key name
            csv_data['test_site'] = csv_data['karTest_Site']
        elif 'test_site' not in csv_data:
            csv_data['test_site'] = 'BNL'
        if 'toy_TPC' not in csv_data:
            csv_data['toy_TPC'] = 'y'
        # Format assembly data in CSV-style string (single Patch Panel unit)
        csv_data['comment'] = f"PatchPanel_SN={patch_panel_sn},HWDB_QR={hwdb_qr}"
        if 'top_path' not in csv_data:
            csv_data['top_path'] = csv_data.get('QC_data_root_folder', os.path.expanduser("~") + "/")

        _femb_info_keys = {
            'tester', 'SLOT0', 'SLOT1', 'SLOT2', 'SLOT3',
            'test_site', 'comment', 'top_path', 'QC_data_root_folder', 'toy_TPC'
        }
        with open(csv_file, mode="w", newline="", encoding='utf-8-sig') as file:
            writer = csv.writer(file)
            for key, value in csv_data.items():
                if key in _femb_info_keys:
                    writer.writerow([key, value])

        #### 17. Read configuration to dictionary
        inform = cts.read_csv_to_dict(csv_file, 'RT')

# ----------------------------------------------------------------------------
# 2nd CE Box Mode: Chamber Empty Check + LN2 Check (Before Phase 2)
# ----------------------------------------------------------------------------
if is_2nd_ce_box:
    print(Fore.CYAN + "\n" + "=" * 70)
    print("  Next CRP PATCH PANEL MODE - CHAMBER AND LN₂ CHECK")
    print("=" * 70 + Style.RESET_ALL)

    # Step 1: Wait for chamber to be empty
    print(Fore.CYAN + "\n" + "-" * 70)
    print("  CHAMBER STATUS CHECK")
    print("-" * 70 + Style.RESET_ALL)

    chamber_empty = False
    # while True:
    #     print(Fore.CYAN + "Please confirm the CTS is power on" + Style.RESET_ALL)
    #     com = input(Fore.YELLOW + "  Type 'CTS on' to confirm >> " + Style.RESET_ALL)
    #     if com.strip().lower() == 'cts on':
    #         break
    #     print(Fore.RED + "  Invalid input. Please type 'CTS on'." + Style.RESET_ALL)
    while True:
        print(Fore.YELLOW + "\n⚠️  SAFETY CHECK:" + Style.RESET_ALL)
        print("Please confirm the first CRP Patch Panel test structure is removed and disassembly, the CTS chamber is empty.")
        print("Type " + Fore.GREEN + "'I confirm the previous terminal has exited'" + Style.RESET_ALL + " to proceed")
        com = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
        if com.lower() == 'I confirm the previous terminal has exited'.lower():
            print(
                Fore.GREEN + '✓ Safety confirmed. Please open the cover of CTS.' + Style.RESET_ALL)
            break
        else:
            print_status('warning', "Please complete the former test first")
            print(Fore.CYAN + "  - Wait for previous CRP Patch Panel to complete testing" + Style.RESET_ALL)
            print(Fore.CYAN + "  - Remove previous CRP Patch Panel from chamber" + Style.RESET_ALL)
            print(Fore.CYAN + "  - Disassembly previous CRP Patch Panel from chamber" + Style.RESET_ALL)
            print(Fore.CYAN + "  - Ensure warm-up procedure is complete" + Style.RESET_ALL)
            print(Fore.CYAN + "  - Verify chamber is ready for new CRP Patch Panel" + Style.RESET_ALL)
            input(Fore.YELLOW + "\nPress Enter to check again..." + Style.RESET_ALL)

    # [1.5.3] New Shifter Check - Update email and name if needed
    print(Fore.CYAN + "\n" + "=" * 70)
    print("  SHIFTER CHECK")
    print("=" * 70 + Style.RESET_ALL)
    print(Fore.CYAN + f"\n  Current Tester Name: {Fore.WHITE}{input_name}{Style.RESET_ALL}")
    print(Fore.CYAN + f"  Current Email: {Fore.WHITE}{receiver}{Style.RESET_ALL}\n")

    while True:
        print(Fore.YELLOW + "Are you a new shifter? (Y/N)" + Style.RESET_ALL)
        shifter_input = input(Fore.YELLOW + '>> ' + Style.RESET_ALL).strip().upper()

        if shifter_input in ['N', 'NO']:
            print_status('info', "Continuing with current tester information")
            break
        elif shifter_input in ['Y', 'YES']:
            print(Fore.CYAN + "\nPlease update your information:" + Style.RESET_ALL)

            # Update tester name
            new_name = input(Fore.YELLOW + 'Enter your name:\n>> ' + Style.RESET_ALL).strip()
            if new_name:
                input_name = new_name
                print_status('success', f"Tester name updated to: {input_name}")
            else:
                print_status('warning', "Name not changed (empty input)")

            # Update email address
            new_email = input(Fore.YELLOW + 'Enter your email address:\n>> ' + Style.RESET_ALL).strip()
            if new_email and '@' in new_email:
                receiver = new_email
                print_status('success', f"Email updated to: {receiver}")
                update_email_receiver_in_config(receiver)
            elif new_email:
                print_status('warning', "Invalid email format, keeping current email")
            else:
                print_status('warning', "Email not changed (empty input)")

            print(Fore.GREEN + f"\n✓ Shifter information updated:" + Style.RESET_ALL)
            print(Fore.CYAN + f"  Tester: {input_name}" + Style.RESET_ALL)
            print(Fore.CYAN + f"  Email: {receiver}" + Style.RESET_ALL)
            break
        else:
            print_status('warning', "Please enter 'Y' for Yes or 'N' for No")

    cts_config = {}
    try:
        with open(technician_csv, mode='r', newline='', encoding='utf-8-sig') as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 2:
                    key, value = row
                    cts_config[key.strip()] = value.strip()
    except Exception as e:
        print(Fore.YELLOW + f"⚠ Warning: Could not load CTS configuration: {e}" + Style.RESET_ALL)

    ## Get CTS wait times from config (in seconds)
    try:
        cts_ln2_fill_wait = int(cts_config.get('CTS_LN2_Fill_Wait', 1800))  # Default 30 min
        cts_warmup_wait = int(cts_config.get('CTS_Warmup_Wait', 3600))     # Default 60 min
        # Optional warm gas pre-conditioning before Cold QC — purges ambient
        # moisture from the CTS chamber so it does not freeze into ice when
        # cold gas immediately follows. Default 0 (skip) preserves the BNL
        # workflow; UC sets 300 s in init_setup.csv.
        cts_warmup_precool_wait = int(cts_config.get('CTS_Warmup_PreCool_Wait', 0))
    except ValueError:
        cts_ln2_fill_wait = 1800
        cts_warmup_wait = 3600
        cts_warmup_precool_wait = 0
        print(Fore.YELLOW + "⚠ Invalid CTS wait time values in config, using defaults" + Style.RESET_ALL)
    ps_manual_mode = cts_config.get('PS_Mode', 'auto').strip().lower() == 'manual'
    if ps_manual_mode:
        print_status('info', "Power supply mode: MANUAL (operator will control power supply manually)")
    else:
        print_status('info', "Power supply mode: AUTO (Rigol power supply controller)")
    cts_manual_mode = cts_config.get('CTS_Mode', 'auto').strip().lower() == 'manual'
    if cts_manual_mode:
        print_status('info', "CTS UART mode: MANUAL (operator will control CTS manually)")
    else:
        print_status('info', "CTS UART mode: AUTO (cts_cryo_uart controller)")

    ## Initialize CTS cryogenic control box
    print(Fore.CYAN + "\n" + "=" * 70)
    print("  CTS CRYOGENIC SYSTEM INITIALIZATION")
    print("=" * 70 + Style.RESET_ALL)

    if cts_manual_mode:
        cryo = None
        cryo_auto_mode = False
        print_status('info', "Manual mode: operator will control CTS cryogenic system")
    else:
        cryo = cts_cryo_uart.cryobox()
        _cryo_connected = False
        while not _cryo_connected:
            cryo_initialized = cryo.cts_init_setup()
            if cryo_initialized:
                cryo_auto_mode = True
                _cryo_connected = True
                print_status('success', "CTS cryogenic box connected via USB - automatic control enabled")
            else:
                if cryo.manual_flg:
                    print_status('warning', "CTS cryogenic box not found")
                else:
                    print_status('error', "CTS initialization failed")
                print(Fore.YELLOW + "\nOptions:" + Style.RESET_ALL)
                print("  M - Switch to manual mode (operator controls CTS)")
                print("  R - Retry connection")
                _cryo_choice = input(Fore.YELLOW + "Enter choice (M/R) >> " + Style.RESET_ALL).strip().upper()
                if _cryo_choice == 'M':
                    cts_manual_mode = True
                    cryo_auto_mode = False
                    _cryo_connected = True
                    print_status('info', "Switched to MANUAL CTS mode - operator will control CTS manually")
                else:
                    print_status('info', "Retrying CTS connection...")

    print(Fore.CYAN + "=" * 70 + Style.RESET_ALL + "\n")

    # Step 2: LN2 Dewar Level Check (same as startup)
    print(Fore.CYAN + "\n" + "-" * 70)
    print("  LN₂ DEWAR LEVEL CHECK")
    print("-" * 70 + Style.RESET_ALL)

    print(Fore.CYAN + f"Current Shift: {shift_name}" + Style.RESET_ALL)
    print(Fore.CYAN + f"Required Dewar Level: >= 1000" + Style.RESET_ALL)

    if cryo_auto_mode:
        # Automatic mode - check dewar level via CTS
        refill_needed = True
        refill_performed = False

        while refill_needed:
            print_status('info', "Checking dewar level via CTS...")
            tc_level, dewar_level = cryo.cts_status()
            if cryo.manual_flg:
                cts_fallback_to_manual("Dewar level check")
                break
            print(Fore.CYAN + f"Current Dewar Level: {dewar_level}" + Style.RESET_ALL)

            if dewar_level < DEWAR_LEVEL_THRESHOLD:
                print_status('warning', f"Dewar level ({dewar_level}) is below threshold ({DEWAR_LEVEL_THRESHOLD})")
                print(Fore.YELLOW + "⚠️  Dewar refill may be needed!" + Style.RESET_ALL)

                while True:
                    print(Fore.CYAN + "\nWhat would you like to do?" + Style.RESET_ALL)
                    print("Enter " + Fore.GREEN + "'R'" + Style.RESET_ALL + " (Refill) - Refill dewar and verify")
                    print("Enter " + Fore.YELLOW + "'J'" + Style.RESET_ALL + " (Jump) - Skip and continue anyway")
                    result = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)

                    if result.upper() == 'R':
                        pop.show_image_popup(
                            title="LN2 Filling (STOP if you are NOT trained)",
                            image_path=popup_png(3)
                        )
                        input(Fore.YELLOW + "Press Enter when refill is complete..." + Style.RESET_ALL)
                        refill_performed = True
                        break  # Will re-check level
                    elif result.upper() == 'J':
                        print_status('warning', f"Dewar level ({dewar_level}) bypass - continuing")
                        refill_needed = False
                        break
                    else:
                        print_status('error', "Invalid input. Please enter 'R' or 'J'")
            else:
                print_status('success', f"Dewar level ({dewar_level}) is sufficient (>= {DEWAR_LEVEL_THRESHOLD})")
                refill_needed = False

        # If refill was performed, start warm gas purge
        if refill_performed and cryo_auto_mode:
            print_status('info', "Starting warm gas purge (20 minutes)...")
            cts_ready_time = cryo.cryo_warmgas_start(waitminutes=20)
            if cts_ready_time:
                print_status('success', "Warm gas purge started")
                background_timer_reminder(
                    wait_seconds=20*60,
                    task_name="CTS Warm Gas Purge",
                    ready_message="CTS WARM GAS PURGE COMPLETE - CTS is ready for testing!",
                    cryo=cryo
                )
            else:
                print_status('warning', "Warm gas purge failed to start")
                cts_fallback_to_manual("Warm gas purge start")
    if not cryo_auto_mode:
        # Manual mode (or auto failed above)
        print_status('warning', "Manual mode - please check dewar level manually")
        refill_performed = globals().get('refill_performed', False)
        while True:
            print(Fore.CYAN + "\nIs the dewar level sufficient for testing?" + Style.RESET_ALL)
            print("Enter " + Fore.GREEN + "'Y'" + Style.RESET_ALL + " (Yes) or " + Fore.RED + "'N'" + Style.RESET_ALL + " (No)")
            result = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
            if result.upper() == 'Y':
                print_status('success', "Dewar level confirmed sufficient")
                break
            elif result.upper() == 'N':
                pop.show_image_popup(
                    title="LN2 Filling (STOP if you are NOT trained)",
                    image_path=popup_png(3)
                )
                input(Fore.YELLOW + "Press Enter when refill is complete..." + Style.RESET_ALL)
                refill_performed = True
            else:
                print_status('error', "Invalid input. Please enter 'Y' or 'N'")
        if refill_performed:
            manual_warm_gas_purge(20)

    print(Fore.CYAN + "=" * 70 + Style.RESET_ALL + "\n")

# ----------------------------------------------------------------------------
# CTS Warm-up Time Check (Before Phase 2)
# ----------------------------------------------------------------------------
# Check if warm-up time from Phase 0 is complete before proceeding to Phase 2
if 'cts_ready_time' in locals() and cts_ready_time is not None:
    print_separator()
    # print(Fore.CYAN + "🌡️  Checking CTS Warm-up Time..." + Style.RESET_ALL)

    # Calculate remaining time
    current_time = time.time()
    remaining_time = cts_ready_time - current_time

    if remaining_time > 0:
        # Still waiting - show remaining time and wait
        remaining_min = int(remaining_time // 60)
        remaining_sec = int(remaining_time % 60)
        print_status('warning', f"Warm-up still in progress: {remaining_min} min {remaining_sec} sec remaining")
        # print()
        # print(Fore.YELLOW + "  ⏳ Please wait for warm-up to complete before placing CE into chamber." + Style.RESET_ALL)
        # print()
        # Wait for remaining time with countdown
        # print_status('info', "Waiting for warm-up to complete...")
        countdown_timer(
            total_seconds=remaining_time,
            message="CTS Warm-up - Waiting for completion",
            allow_skip=True
        )
        # print_status('success', "Warm-up time complete!")
    # else:
        # Warm-up time already completed
        # print_status('success', "Warm-up time complete!")

    # Set CTS to IDLE state after warm-up
    print_status('info', "Setting CTS to IDLE state...")
    if cryo_auto_mode:
        if cryo.cryo_warmgas_finish():
            print_status('success', "CTS is now in IDLE state - Ready to place CRP Patch Panel into chamber")
        else:
            cts_fallback_to_manual("Set CTS to IDLE")
    if not cryo_auto_mode:
        # Manual mode - prompt user to set to IDLE
        print(Fore.YELLOW + "\n⚠️  Please set CTS to STATE 1 (IDLE)" + Style.RESET_ALL)
        while True:
            confirm_idle = input(Fore.YELLOW + "Enter 'Y' when CTS is in IDLE state >> " + Style.RESET_ALL)
            if confirm_idle.upper() == 'Y':
                print_status('success', "CTS is now in IDLE state - Ready to place CE into chamber")
                break

    # Clear cts_ready_time since warm-up is complete
    cts_ready_time = None

    print_separator()

# ============================================================================
## PHASE 2: CONNECT WITH CTS
# ============================================================================
if 2 in state_list:
    print("CTS Initial")
    print_phase_header(2, 6, "Connect Patch Panel to CTS")
    ### 18. CTS Chamber Safety Check
    while True:
        print(Fore.YELLOW + "\n⚠️  SAFETY CHECK:" + Style.RESET_ALL)
        print("Please confirm the CTS chamber is empty and begin the test.")
        print("Type " + Fore.GREEN + "'I confirm that CTS is EMPTY'" + Style.RESET_ALL + " to proceed")
        com = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
        if com.lower() == 'i confirm that cts is empty':
            print(
                Fore.GREEN + '✓ Safety confirmed. Please open the cover of CTS.' + Style.RESET_ALL)
            break
    ### Step 1: Set CTS to IDLE mode automatically
    print_step("Setting CTS to IDLE mode", 1, 3)
    if cryo_auto_mode:
        if cryo.cryo_idle():
            print_status('success', "CTS is now in IDLE state")
        else:
            cts_fallback_to_manual("Set CTS to IDLE")
    if not cryo_auto_mode:
        confirm_cts_state("STATE 1 (IDLE)")

    ### Step 2: Turn off WIB power supply
    print_step("Turning OFF WIB power supply", 2, 3)
    if ps_manual_mode:
        print_status('warning', "MANUAL: Please turn OFF the WIB 12V power supply and check the current is zero")
        confirm_function("Confirm 12V power supply is OFF and current is zero")
        print_status('success', "12V power supply OFF confirmed (manual)")
    else:
        try:
            psu_temp = rigol.PowerSupplyController()
            psu_temp.output_off(1)
            psu_temp.output_off(2)
            psu_temp.close()
            print_status('success', "WIB_12V power supply is OFF")
        except Exception as e:
            print_status('warning', f"Could not control power supply automatically: {e}")
            print_status('info', "Please ensure WIB power supply is OFF manually")
            confirm_function("Confirm WIB power supply is OFF")

    ### Step 3: User confirmation
    print_step("Safety confirmation", 3, 3)
    while True:
        print(Fore.YELLOW + "\n⚠️  SAFETY CHECK:" + Style.RESET_ALL)
        print("Please confirm the CTS chamber is empty.")
        print("Type " + Fore.GREEN + "'CTS IDLE and WIB_12V OFF'" + Style.RESET_ALL + " to proceed")
        com = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
        if com.lower() == 'cts idle and wib_12v off':
            print(
                Fore.GREEN + '✓ Safety confirmed. Please install the CRP Patch Panel test structure into CTS.' + Style.RESET_ALL)
            break

    ### 19. Install test structure into the CTS (close lid, connect WIB/FEMB data cables)
    print(Fore.CYAN + '\nOpening installation instructions...' + Style.RESET_ALL)
    show_popup_pages("Install test structure into the CTS", [18, 19, 20])
    # confirm_function("Confirm the test structure is installed into the CTS and data cables are connected")

    ### 21. Close CTS Cover
    # NOTE: no dedicated PDF slide for closing the CTS cover yet.
    print(Fore.CYAN + "Cover closing instructions..." + Style.RESET_ALL)
    print(Fore.YELLOW + "Please close the CTS cover now." + Style.RESET_ALL)
    confirm_function("Confirm the CTS cover is closed")

    ### 22. Copy configuration file to implementation file
    with open(csv_file, 'r', encoding='utf-8-sig') as source:
        with open(csv_file_implement, 'w', encoding='utf-8-sig') as destination:
            destination.write(source.read())

    ### 22a. Send email notification - Assembly Complete
    print_separator()
    print(Fore.CYAN + "📧 Sending assembly completion notification..." + Style.RESET_ALL)
    try:
        pre_info_temp = cts.read_csv_to_dict(csv_file_implement, 'RT')
        email_body = f"""Initial Assembly Complete - QC Start

Test Site: {pre_info_temp.get('test_site', 'N/A')}
Tester: {pre_info_temp.get('tester', 'N/A')}

CRP Patch Panels Installed:
  - Slot 0: {pre_info_temp.get('SLOT0', 'N/A')}
  - Slot 1: {pre_info_temp.get('SLOT1', 'N/A')}
  - Slot 2: {pre_info_temp.get('SLOT2', 'N/A')}
  - Slot 3: {pre_info_temp.get('SLOT3', 'N/A')}

Next Step: Warm QC Test

Script: {MAIN_SCRIPT}
"""
        send_email.send_email(sender, password, receiver,
                            f"Assembly Complete - {pre_info_temp.get('test_site', 'N/A')}",
                            email_body)
        print_status('success', "Assembly completion email sent")
    except Exception as e:
        print_status('warning', f"Failed to send email: {e}")
    print_separator()

else:
    ### Set CTS to IDLE mode (even if Phase 2 skipped)
    print_status('info', "Setting CTS to IDLE mode...")
    if cryo_auto_mode:
        if cryo.cryo_idle():
            print_status('success', "CTS is now in IDLE state")
        else:
            cts_fallback_to_manual("Set CTS to IDLE")
    if not cryo_auto_mode:
        confirm_cts_state("STATE 1 (IDLE)")

    ### Turn off WIB power supply (even if Phase 2 skipped)
    print_status('info', "Turning OFF WIB power supply...")
    if ps_manual_mode:
        print_status('warning', "MANUAL: Please turn OFF the WIB 12V power supply and check the current is zero")
        confirm_function("Confirm 12V power supply is OFF and current is zero")
        print_status('success', "12V power supply OFF confirmed (manual)")
    else:
        try:
            psu_temp = rigol.PowerSupplyController()
            psu_temp.output_off(1)
            psu_temp.output_off(2)
            psu_temp.close()
            print_status('success', "WIB_12V power supply is OFF")
        except Exception as e:
            print_status('warning', f"Could not control power supply automatically: {e}")
            print_status('info', "Please ensure WIB power supply is OFF manually")
            confirm_function("Confirm WIB power supply is OFF")

    ### 23. Load configuration directly (if Phase 2 skipped)
    # Skip entirely when this unit failed visual inspection -- there is no
    # assembly/QC run to configure, and csv_file_implement would only hold
    # stale data from a previous unit.
    if visual_inspection_passed:
        print()
        csv_data = {}
        inform = cts.read_csv_to_dict(csv_file_implement, 'RT', True)
        while True:
            print(Fore.CYAN + 'Current configuration loaded.' + Style.RESET_ALL)
            print("Enter " + Fore.YELLOW + "'m'" + Style.RESET_ALL + " to modify the info")
            print("Enter " + Fore.GREEN + "'confirm'" + Style.RESET_ALL + " if info is correct")
            phase_2_2 = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
            if phase_2_2 == 'm':
                subprocess.Popen(['gedit', csv_file_implement])
                inform = cts.read_csv_to_dict(csv_file_implement, 'RT', True)
            elif phase_2_2 == 'confirm':
                inform = cts.read_csv_to_dict(csv_file_implement, 'RT')
                break
            else:
                print_status('error', "Invalid input. Please enter 'm' or 'confirm'")

### 24. Send test start email notification
pre_info = cts.read_csv_to_dict(csv_file_implement, 'RT')
if 'cts_ready_time' in locals() and cts_ready_time is not None:
    print_separator()
    print(Fore.CYAN + "🌡️  Checking CTS status..." + Style.RESET_ALL)

    # Calculate remaining time
    current_time = time.time()
    remaining_time = cts_ready_time - current_time

    if remaining_time > 0:
        # Still waiting - use countdown_timer with skip option
        print_status('info', f"CTS Warm Gas still in progress ({int(remaining_time//60)} min {int(remaining_time%60)} sec remaining)")
        countdown_timer(
            total_seconds=remaining_time,
            message="CTS Warm Gas Purge - Waiting for completion",
            allow_skip=True
        )

    # Finish warm gas (set to IDLE)
    # print_status('info', "Completing CTS Warm Gas procedure...")
    if cryo_auto_mode:
        if cryo.cryo_warmgas_finish():
            print_status('success', "CTS Warm Gas completed - CTS is now in IDLE state")
        else:
            cts_fallback_to_manual("Set CTS to IDLE")
    if not cryo_auto_mode:
        # Manual mode - prompt user to set to IDLE
        print(Fore.YELLOW + "\n⚠️  Please set CTS to STATE 1 (IDLE)" + Style.RESET_ALL)
        while True:
            confirm_idle = input(Fore.YELLOW + "Enter 'Y' when CTS is in IDLE state >> " + Style.RESET_ALL)
            if confirm_idle.upper() == 'Y':
                print_status('success', "CTS is now in IDLE state")
                break
    print_separator()
if any(x in state_list for x in [3, 4, 5]):
    if ps_manual_mode:
        psu = ManualPowerSupply(email_info={'sender': sender, 'password': password, 'receiver': receiver})
        print_status('info', "Power supply: MANUAL mode - operator will control power supply")
    else:
        _psu_connected = False
        while not _psu_connected:
            try:
                psu = rigol.PowerSupplyController(email_info={
                    'sender': sender, 'password': password,
                    'receiver': receiver, 'test_site': pre_info.get('test_site', 'CTS')
                })
                _psu_connected = True
                print_status('success', "Power supply controller connected (auto mode)")
            except Exception as _psu_err:
                print_status('error', f"Failed to connect to power supply: {_psu_err}")
                print(Fore.YELLOW + "\nOptions:" + Style.RESET_ALL)
                print("  M - Switch to manual mode (operator controls power supply)")
                print("  R - Retry auto connection")
                _psu_choice = input(Fore.YELLOW + "Enter choice (M/R) >> " + Style.RESET_ALL).strip().upper()
                if _psu_choice == 'M':
                    ps_manual_mode = True
                    psu = ManualPowerSupply(email_info={'sender': sender, 'password': password, 'receiver': receiver})
                    print_status('info', "Switched to MANUAL power supply mode")
                    _psu_connected = True
                else:
                    print_status('info', "Retrying power supply connection...")
if 3 in state_list:
    inform = cts.read_csv_to_dict(csv_file_implement, 'RT')
    while True:
        if True:
            if True:
                print_phase_header(3, 6, "Warm QC Test", "~35 min")
                # NOTE: the PDF's "Warm QC" slide has no photos/checklist yet
                # (electrical test performed via WIB, not a physical assembly
                # step) — this text banner stands in until one is added.
                print(Fore.CYAN + "This step runs the WIB/FEMB electrical checkout at room temperature," + Style.RESET_ALL)
                print(Fore.CYAN + "before the Patch Panel is cooled down. No hands-on steps are needed" + Style.RESET_ALL)
                print(Fore.CYAN + "here besides monitoring — the test runs automatically below.\n" + Style.RESET_ALL)
                ##### 27a. Power ON WIB
                print_step("Powering ON WIB", 1, 4)
                psu.set_channel(1, 12.0, 3.0, on=True)
                psu.set_channel(2, 12.0, 3.0, on=True)
                print_status('info', "Establishing Ethernet communication (35 seconds)...")
                time.sleep(35)

                ##### 27b. Ping WIB
                print_step("Testing WIB connection", 2, 4)
                QC_Process(path=inform['QC_data_root_folder'], QC_TST_EN=77, input_info=inform)
                print_status('success', 'WIB connection established')

                ##### 27c. WIB Initialization (Step C1, <2 min)
                print_step("WIB initialization", 3, 4, "<2 min")
                QC_Process(path=inform['QC_data_root_folder'], QC_TST_EN=0, input_info=inform)
                QC_Process(path=inform['QC_data_root_folder'], QC_TST_EN=1, input_info=inform)

                ##### 27d. FEMB Warm Checkout with Auto-Retry (Step C2, <3 min)
                print_step("FEMB warm checkout", 4, 4, "<3 min")
                max_checkout_attempts = 3
                checkout_attempt = 0
                checkout_passed = False
                first_auto_retry_done = False  # Track if we've done initial auto-retry
                while checkout_attempt < max_checkout_attempts:
                    checkout_attempt += 1
                    if checkout_attempt > 1 and not first_auto_retry_done:
                        print_status('warning', f"Checkout Retry {checkout_attempt - 1}/2")
                    # Run checkout
                    wcdata_path, wcreport_path = QC_Process(
                        path=inform['QC_data_root_folder'],
                        QC_TST_EN=2,
                        input_info=inform
                    )
                    # Save paths to shared file for CTS_Real_Time_Monitor.py
                    if wcdata_path and wcreport_path:
                        save_qc_paths(wcdata_path, wcreport_path, "Warm_Checkout")

                    # Wait for test files to be fully written
                    time.sleep(2)

                    # Check result using the specific paths returned by QC_Process
                    checkout_passed = check_checkout_result(wcdata_path, wcreport_path)

                    # Tester exited with 'e': keep FAILED and continue to next step, no more retries
                    if wcdata_path == CHECKOUT_USER_EXIT:
                        print_status('error', "Warm Checkout FAILED (exited by tester) - continue to next step")
                        break

                    if checkout_passed:
                        print_status('success', f"Checkout PASSED (attempt {checkout_attempt})")
                        break
                    else:
                        print_status('error', f"Checkout FAILED (attempt {checkout_attempt})")

                        # Only auto-retry during first 3 attempts
                        if checkout_attempt < max_checkout_attempts and not first_auto_retry_done:
                            print(Fore.YELLOW + f"  Automatically retrying... ({max_checkout_attempts - checkout_attempt} attempts remaining)" + Style.RESET_ALL)
                            time.sleep(2)  # Brief pause before retry
                        else:
                            # After 3 automatic attempts failed, switch to manual retry mode
                            first_auto_retry_done = True

                            # Send email notification (only once after initial 3 failures)
                            if checkout_attempt == max_checkout_attempts:
                                print(Fore.RED + "\n" + "=" * 70)
                                print("  ⚠️  CHECKOUT FAILED AFTER 3 ATTEMPTS")
                                print("=" * 70 + Style.RESET_ALL)
                                print(Fore.YELLOW + "📧 Sending failure notification email..." + Style.RESET_ALL)
                                send_email.send_email(
                                    sender, password, receiver,
                                    f"Warm Checkout Failed - {pre_info.get('test_site', 'Unknown')}",
                                    f"Warm Checkout failed after {max_checkout_attempts} attempts. Awaiting operator decision.\n\nTest Data Path: {wcdata_path}\nTest Report Path: {wcreport_path}\nScript: {MAIN_SCRIPT}"
                                )

                            # User decision with retry option
                            print("\n" + Fore.YELLOW + "⚠️  What would you like to do?" + Style.RESET_ALL)
                            print("  " + Fore.CYAN + "'r'" + Style.RESET_ALL + " - Retry checkout once more")
                            print("  " + Fore.GREEN + "'c'" + Style.RESET_ALL + " - Continue with QC test anyway (not recommended)")
                            print("  " + Fore.RED + "'e'" + Style.RESET_ALL + " - Exit and disassemble test structure")

                            while True:
                                decision = input(Fore.CYAN + ">> " + Style.RESET_ALL).lower()
                                if decision == 'r':
                                    print(Fore.CYAN + "🔄 Retrying checkout once..." + Style.RESET_ALL)
                                    # Continue the while loop for one more attempt
                                    max_checkout_attempts += 1  # Extend the limit by 1
                                    break
                                elif decision == 'c':
                                    # Confirm before continuing despite failure
                                    if confirm_function("⚠️  Are you sure you want to continue despite checkout failure?"):
                                        print(Fore.YELLOW + "⚠️  Continuing despite checkout failure..." + Style.RESET_ALL)
                                        # Exit checkout loop and continue to QC
                                        checkout_attempt = max_checkout_attempts  # Force exit
                                        break
                                    else:
                                        print(Fore.YELLOW + "Cancelled. Please choose another option." + Style.RESET_ALL)
                                        continue
                                elif decision == 'e':
                                    # Confirm before exiting to disassembly
                                    if confirm_function("⚠️  Are you sure you want to exit and skip to disassembly?"):
                                        print(Fore.RED + "Exiting QC test. Proceeding to disassembly..." + Style.RESET_ALL)
                                        goto_disassembly = True
                                        checkout_attempt = max_checkout_attempts  # Force exit
                                        break
                                    else:
                                        print(Fore.YELLOW + "Cancelled. Please choose another option." + Style.RESET_ALL)
                                        continue
                                else:
                                    print(Fore.RED + "Invalid input. Please enter 'r', 'c', or 'e'" + Style.RESET_ALL)

                            # If user chose to exit, break out of checkout loop
                            if goto_disassembly:
                                break

                # Only continue to QC if checkout passed or user chose to continue
                if goto_disassembly:
                    # Skip remaining QC steps - will jump to disassembly
                    print(Fore.YELLOW + "⚠️  Skipping Warm QC Test due to checkout failure..." + Style.RESET_ALL)
                else:
                    ##### 27e. FEMB Warm QC Test (Step C3, <30 min) with Manual Retry Only
                    # print_separator()
                    # print_step("FEMB Warm Quality Control Test", estimated_time="<30 min")
                    #
                    # # Manual retry loop - NO automatic retries (test is too long ~30 min)
                    # qc_passed = False
                    # wqdata_path = None
                    # wqreport_path = None
                    # while True:
                    #     # Run QC test (single attempt)
                    #     wqdata_path, wqreport_path = QC_Process(
                    #         path=inform['QC_data_root_folder'],
                    #         QC_TST_EN=3,
                    #         input_info=inform
                    #     )
                    #     # Save paths to shared file for CTS_Real_Time_Monitor.py
                    #     if wqdata_path and wqreport_path:
                    #         save_qc_paths(wqdata_path, wqreport_path, "Warm_QC")
                    #     paths = []
                    #     if wqdata_path:
                    #         paths.append(wqdata_path)
                    #     if wqreport_path:
                    #         paths.append(wqreport_path)
                    #     if paths:
                    #         qc_passed, _, failed_slots = handle_qc_results(
                    #             paths=paths,
                    #             inform=inform,
                    #             test_phase="Warm QC",
                    #             allow_retry=False,
                    #             verbose=True
                    #         )
                    #     else:
                    #         qc_passed = False
                    #     if qc_passed:
                    #         break
                    #     else:
                    #         # Automatically re-run judgement up to 3 times before asking user
                    #         auto_rejudge_attempts = 0
                    #         while not qc_passed and auto_rejudge_attempts < 3:
                    #             auto_rejudge_attempts += 1
                    #             print(Fore.CYAN + f"🔄 Auto re-judgement {auto_rejudge_attempts}/3 ..." + Style.RESET_ALL)
                    #             if paths:
                    #                 qc_passed, _, failed_slots = handle_qc_results(
                    #                     paths=paths,
                    #                     inform=inform,
                    #                     test_phase="Warm QC",
                    #                     allow_retry=False,
                    #                     verbose=True
                    #                 )
                    #             if qc_passed:
                    #                 print(Fore.GREEN + f"✓ Auto re-judgement {auto_rejudge_attempts}/3: PASS" + Style.RESET_ALL)
                    #             else:
                    #                 print(Fore.RED + f"✗ Auto re-judgement {auto_rejudge_attempts}/3: FAIL" + Style.RESET_ALL)
                    #                 if auto_rejudge_attempts < 3:
                    #                     print(Fore.CYAN + "  Waiting 60 seconds before next attempt..." + Style.RESET_ALL)
                    #                     time.sleep(60)
                    #
                    #         if qc_passed:
                    #             break  # passed during auto re-judgement, exit outer loop
                    #
                    #         # All 3 auto re-judgements failed — now ask the tester
                    #         failed_slot_names = ', '.join(
                    #             [f"Slot{s} ({fid})" for s, fid in failed_slots]
                    #         )
                    #         print(Fore.RED + "\n" + "=" * 70)
                    #         print(f"  ⚠️  WARM QC TEST FAILED (3 auto re-judgements exhausted) - {failed_slot_names}")
                    #         print("=" * 70 + Style.RESET_ALL)
                    #
                    #         if len(failed_slots) >= 2:
                    #             # Both boards failed - must disassemble
                    #             print(Fore.RED + "\n  Both boards failed Warm QC." + Style.RESET_ALL)
                    #             print(Fore.YELLOW + "  Please disassemble the failed boards." + Style.RESET_ALL)
                    #             print("\n" + Fore.YELLOW + "⚠️  What would you like to do?" + Style.RESET_ALL)
                    #             print("  " + Fore.CYAN + "'r'" + Style.RESET_ALL + " - Retry Warm QC once more (~30 min)")
                    #             print("  " + Fore.YELLOW + "'a'" + Style.RESET_ALL + " - Re-run judgement on existing results (no retest)")
                    #             print("  " + Fore.RED + "'e'" + Style.RESET_ALL + " - Exit and disassemble test structure")
                    #
                    #             while True:
                    #                 decision = input(Fore.CYAN + ">> " + Style.RESET_ALL).lower()
                    #                 if decision == 'r':
                    #                     if confirm_function("⚠️  Retry will take ~30 minutes. Are you sure?"):
                    #                         print(Fore.CYAN + "🔄 Retrying Warm QC (this will take ~30 min)..." + Style.RESET_ALL)
                    #                         break  # Continue outer while loop for retry
                    #                     else:
                    #                         print(Fore.YELLOW + "Cancelled. Please choose another option." + Style.RESET_ALL)
                    #                         continue
                    #                 elif decision == 'a':
                    #                     print(Fore.CYAN + "🔄 Re-running judgement on existing results..." + Style.RESET_ALL)
                    #                     if paths:
                    #                         qc_passed, _, failed_slots = handle_qc_results(
                    #                             paths=paths,
                    #                             inform=inform,
                    #                             test_phase="Warm QC",
                    #                             allow_retry=False,
                    #                             verbose=True
                    #                         )
                    #                     if qc_passed:
                    #                         print(Fore.GREEN + "✓ Judgement: PASS" + Style.RESET_ALL)
                    #                         break  # break inner; outer will also break via qc_passed check
                    #                     else:
                    #                         failed_slot_names = ', '.join(
                    #                             [f"Slot{s} ({fid})" for s, fid in failed_slots]
                    #                         )
                    #                         print(Fore.RED + f"✗ Judgement: FAIL - {failed_slot_names}. Please choose again." + Style.RESET_ALL)
                    #                         print("\n" + Fore.YELLOW + "⚠️  What would you like to do?" + Style.RESET_ALL)
                    #                         print("  " + Fore.CYAN + "'r'" + Style.RESET_ALL + " - Retry Warm QC once more (~30 min)")
                    #                         print("  " + Fore.YELLOW + "'a'" + Style.RESET_ALL + " - Re-run judgement on existing results (no retest)")
                    #                         print("  " + Fore.RED + "'e'" + Style.RESET_ALL + " - Exit and disassemble test structure")
                    #                         continue
                    #                 elif decision == 'e':
                    #                     if confirm_function("⚠️  Are you sure you want to exit and skip to disassembly?"):
                    #                         print(Fore.RED + "Exiting QC test. Will cleanup then proceed to disassembly..." + Style.RESET_ALL)
                    #                         goto_disassembly = True
                    #                         break
                    #                     else:
                    #                         print(Fore.YELLOW + "Cancelled. Please choose another option." + Style.RESET_ALL)
                    #                         continue
                    #                 else:
                    #                     print(Fore.RED + "Invalid input. Please enter 'r', 'a', or 'e'" + Style.RESET_ALL)
                    #
                    #             # Break out of outer while loop if user chose 'e', or judgement passed
                    #             if decision == 'e' or (decision == 'a' and qc_passed):
                    #                 break
                    #
                    #         else:
                    #             # Only one board failed - can continue to cold
                    #             print(Fore.YELLOW + "\n  One board failed Warm QC. Can continue to cold testing." + Style.RESET_ALL)
                    #             print("\n" + Fore.YELLOW + "⚠️  What would you like to do?" + Style.RESET_ALL)
                    #             print("  " + Fore.CYAN + "'r'" + Style.RESET_ALL + " - Retry Warm QC once more (~30 min)")
                    #             print("  " + Fore.YELLOW + "'a'" + Style.RESET_ALL + " - Re-run judgement on existing results (no retest)")
                    #             print("  " + Fore.GREEN + "'c'" + Style.RESET_ALL + " - Continue to cold testing")
                    #             print("  " + Fore.RED + "'e'" + Style.RESET_ALL + " - Exit and disassemble test structure")
                    #
                    #             while True:
                    #                 decision = input(Fore.CYAN + ">> " + Style.RESET_ALL).lower()
                    #                 if decision == 'r':
                    #                     if confirm_function("⚠️  Retry will take ~30 minutes. Are you sure?"):
                    #                         print(Fore.CYAN + "🔄 Retrying Warm QC (this will take ~30 min)..." + Style.RESET_ALL)
                    #                         break  # Continue outer while loop for retry
                    #                     else:
                    #                         print(Fore.YELLOW + "Cancelled. Please choose another option." + Style.RESET_ALL)
                    #                         continue
                    #                 elif decision == 'a':
                    #                     print(Fore.CYAN + "🔄 Re-running judgement on existing results..." + Style.RESET_ALL)
                    #                     if paths:
                    #                         qc_passed, _, failed_slots = handle_qc_results(
                    #                             paths=paths,
                    #                             inform=inform,
                    #                             test_phase="Warm QC",
                    #                             allow_retry=False,
                    #                             verbose=True
                    #                         )
                    #                     if qc_passed:
                    #                         print(Fore.GREEN + "✓ Judgement: PASS" + Style.RESET_ALL)
                    #                         break  # break inner; outer will also break via qc_passed check
                    #                     else:
                    #                         failed_slot_names = ', '.join(
                    #                             [f"Slot{s} ({fid})" for s, fid in failed_slots]
                    #                         )
                    #                         print(Fore.RED + f"✗ Judgement: FAIL - {failed_slot_names}. Please choose again." + Style.RESET_ALL)
                    #                         print("\n" + Fore.YELLOW + "⚠️  What would you like to do?" + Style.RESET_ALL)
                    #                         print("  " + Fore.CYAN + "'r'" + Style.RESET_ALL + " - Retry Warm QC once more (~30 min)")
                    #                         print("  " + Fore.YELLOW + "'a'" + Style.RESET_ALL + " - Re-run judgement on existing results (no retest)")
                    #                         print("  " + Fore.GREEN + "'c'" + Style.RESET_ALL + " - Continue to cold testing")
                    #                         print("  " + Fore.RED + "'e'" + Style.RESET_ALL + " - Exit and disassemble test structure")
                    #                         continue
                    #                 elif decision == 'c':
                    #                     print(Fore.YELLOW + "⚠️  Continuing to cold testing despite one board failure..." + Style.RESET_ALL)
                    #                     qc_passed = False  # Mark as not passed but continue
                    #                     break
                    #                 elif decision == 'e':
                    #                     if confirm_function("⚠️  Are you sure you want to exit and skip to disassembly?"):
                    #                         print(Fore.RED + "Exiting QC test. Will cleanup then proceed to disassembly..." + Style.RESET_ALL)
                    #                         goto_disassembly = True
                    #                         break
                    #                     else:
                    #                         print(Fore.YELLOW + "Cancelled. Please choose another option." + Style.RESET_ALL)
                    #                         continue
                    #                 else:
                    #                     print(Fore.RED + "Invalid input. Please enter 'r', 'a', 'c', or 'e'" + Style.RESET_ALL)
                    #
                    #             # Break out of outer while loop if user chose 'c', 'e', or judgement passed
                    #             if decision in ['c', 'e'] or (decision == 'a' and qc_passed):
                    #                 break

                    ##### 27f. Close WIB Linux (cleanup before power-off)
                    # NOTE: previously gated on `wqdata_path is not None`, but
                    # wqdata_path is never assigned now that the separate
                    # "Warm QC test" step (as opposed to Warm Checkout) is
                    # disabled above -- that guard was always False, so this
                    # cleanup + power-off never actually ran. Made
                    # unconditional so the WIB always gets shut down here.
                    print(Fore.CYAN + "🔄 Shutting down WIB Linux system..." + Style.RESET_ALL)
                    QC_Process(path=inform['QC_data_root_folder'], QC_TST_EN=6, input_info=inform)

                    ##### 27g. Power OFF WIB (always run after Warm QC for safety)
                    print(Fore.YELLOW + "⚡ Powering OFF WIB..." + Style.RESET_ALL)
                    safe_power_off(psu)
                if not goto_disassembly:
                    time.sleep(2)
                    # paths = []
                    # if wqdata_path:
                    #     paths.append(wqdata_path)
                    # if wqreport_path:
                    #     paths.append(wqreport_path)
                    # if paths:
                    #     all_passed, should_retry, failed_slots = handle_qc_results(
                    #         paths=paths,
                    #         inform=inform,
                    #         test_phase="Warm QC Final Report",
                    #         allow_retry=False,  # Retry already handled in Checkout and QC Test
                    #         verbose=True
                    #     )
                    break
                else:
                    break

        else:
            print_status('error', "Invalid input. Please enter 'y', 's', or 'e'")


    ### 30. Warm QC Completion
    print_separator()
    print_status('success', "Warm QC completed!")
    print_separator()

    ### 30a. QC Summary Email
    # QC summary email will be sent automatically by CTS_Real_Time_Monitor.py
    # after t16 analysis completes (waits 500 seconds then sends summary)
    print_status('info', "QC summary will be sent by Real-Time Monitor after report generation")

# ============================================================================
## PHASE 4: COLD QC TEST
# ============================================================================
# Skip if checkout failed in Phase 3
if 4 in state_list and not goto_disassembly:
    print_phase_header(4, 6, "Cold QC Test (LN₂)", "~90 min")
    # NOTE: the PDF's "Cold QC" slide has no photos/checklist yet (electrical
    # test performed via WIB after LN2 cool-down, not a physical assembly
    # step) — this text banner stands in until one is added.
    print(Fore.CYAN + "This step cools the Patch Panel down with LN₂ and re-runs the WIB/FEMB" + Style.RESET_ALL)
    print(Fore.CYAN + "electrical checkout at cold temperature. No hands-on steps are needed" + Style.RESET_ALL)
    print(Fore.CYAN + "here besides monitoring the cool-down below.\n" + Style.RESET_ALL)

    ### 32. CTS Cool Down Procedure
    print(Fore.CYAN + "🌡️  Initiating CTS cool down procedure..." + Style.RESET_ALL)

    _cool_done = set()   # cool-down steps completed automatically
    if cryo_auto_mode:
        # Automatic CTS Control Mode
        print_status('info', "Automatic CTS control enabled")

        # Dynamic step count — warm-gas pre-conditioning becomes step 1 of 4
        # when CTS_Warmup_PreCool_Wait > 0, otherwise the count stays at 3.
        n_cold_steps = 4 if cts_warmup_precool_wait > 0 else 3
        step_idx = 1

        ### 32.pre  Optional Warm Gas Pre-conditioning
        # Not executed on Cold QC retry (this cool-down block only runs once
        # per Cold QC entry; retries re-run the tests but not the cool-down).
        # A failed step switches to manual; the manual steps below then start
        # from the step that failed (_cool_done lists the steps already done).
        if cts_warmup_precool_wait > 0:
            print_step("Warm gas pre-conditioning", step_idx, n_cold_steps,
                       f"~{cts_warmup_precool_wait//60} min "
                       f"({cts_warmup_precool_wait} s)")
            if cryo.cryo_warmgas_start(waitminutes=cts_warmup_precool_wait//60):
                time.sleep(cts_warmup_precool_wait)
                print_status('success', "Warm gas pre-conditioning completed")
                _cool_done.add('warm')
            else:
                cts_fallback_to_manual("Warm gas pre-conditioning")
            step_idx += 1

        ### 32a. Cold Gas Pre-cooling (5 minutes)
        if cryo_auto_mode:
            print_step("Cold gas pre-cooling", step_idx, n_cold_steps, "~5 min")
            if cryo.cryo_coldgas(waitminutes=5):
                print_status('success', "Cold gas pre-cooling completed")
                _cool_done.add('cold')
            else:
                cts_fallback_to_manual("Cold gas pre-cooling")
            step_idx += 1

        ### 32b. LN₂ Immersion with Automatic Level Monitoring
        if cryo_auto_mode:
            print_step("LN₂ immersion with level monitoring", step_idx, n_cold_steps, f"~{cts_ln2_fill_wait//60} min")
            # Prepare email info for timeout notification
            email_info = {
                'sender': sender,
                'password': password,
                'receiver': receiver,
                'test_site': pre_info.get('test_site', 'CTS')
            }
            if cryo.cryo_immerse(waitminutes=cts_ln2_fill_wait//60, email_info=email_info):
                print_status('success', "LN₂ immersion complete - Level 3 or 4 reached")
                _cool_done.add('immerse')
            else:
                cts_fallback_to_manual("LN₂ immersion")
            step_idx += 1

        ### 32c. Final Status Check
        if cryo_auto_mode:
            print_step("Checking CTS status", step_idx, n_cold_steps)
            tc_level, dewar_level = cryo.cts_status()
            if cryo.manual_flg:
                cts_fallback_to_manual("CTS status check")
            elif tc_level >= 3:
                print_status('success', f"Chamber Level: {tc_level}, Dewar Level: {dewar_level}")
            else:
                print_status('warning', f"Chamber Level: {tc_level}, Dewar Level: {dewar_level}")
                print(Fore.YELLOW + "⚠️  Level may be insufficient for cold testing" + Style.RESET_ALL)

    if not cryo_auto_mode:
        # Manual CTS Control Mode (or auto failed above: skip the steps already done)
        print_status('warning', "Manual CTS control mode - follow instructions below")

        ### Manual Instructions
        print("\n" + Fore.YELLOW + "=" * 70)
        print("  MANUAL CTS CONTROL INSTRUCTIONS")
        print("=" * 70 + Style.RESET_ALL)

        # Dynamic step numbering — warm gas becomes manual step 1 when
        # CTS_Warmup_PreCool_Wait > 0, otherwise numbering stays the same
        # as before (BNL config, default 0, sees the original two steps).
        manual_step_idx = 1

        ### Optional Warm Gas Pre-conditioning
        if cts_warmup_precool_wait > 0 and 'warm' not in _cool_done:
            print(Fore.CYAN
                  + f"Step {manual_step_idx}: Warm Gas Pre-conditioning "
                  + f"(~{cts_warmup_precool_wait//60} min "
                  + f"/ {cts_warmup_precool_wait} s)"
                  + Style.RESET_ALL)
            print("  1. Set CTS to " + Fore.CYAN + "STATE 2 (Warm Gas)" + Style.RESET_ALL)
            print(f"  2. Wait for {cts_warmup_precool_wait//60}-minute countdown")

            # Confirm warm gas mode is set
            while True:
                print(Fore.YELLOW + "\nHave you set CTS to STATE 2 (Warm Gas)?" + Style.RESET_ALL)
                print("Enter " + Fore.GREEN + "'Y'" + Style.RESET_ALL + " when ready")
                confirm_warmgas = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
                if confirm_warmgas.upper() == 'Y':
                    print_status('success', "Warm gas mode confirmed")
                    break
                else:
                    print_status('error', "Invalid input. Please enter 'Y'")

            # Display countdown timer (cannot be skipped so we always
            # give the chamber the requested pre-conditioning time)
            countdown_timer(
                total_seconds=cts_warmup_precool_wait,
                message=f"CTS Warm Gas Pre-conditioning ({cts_warmup_precool_wait//60} min)",
                allow_skip=False
            )
            manual_step_idx += 1

        if 'cold' not in _cool_done:
            print(Fore.CYAN + f"Step {manual_step_idx}: Cold Gas Pre-cooling (~5 minutes)" + Style.RESET_ALL)
            print("  1. Set CTS to " + Fore.CYAN + "STATE 3 (Cold Gas)" + Style.RESET_ALL)
            print("  2. Wait for 5-minute countdown")

            # Confirm cold gas mode is set
            while True:
                print(Fore.YELLOW + "\nHave you set CTS to STATE 3 (Cold Gas)?" + Style.RESET_ALL)
                print("Enter " + Fore.GREEN + "'Y'" + Style.RESET_ALL + " when ready")
                confirm_coldgas = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
                if confirm_coldgas.upper() == 'Y':
                    print_status('success', "Cold gas mode confirmed")
                    break
                else:
                    print_status('error', "Invalid input. Please enter 'Y'")

            # Display countdown timer (can be skipped with 'j')
            countdown_timer(
                total_seconds=5*60,
                message="CTS Cold Gas Pre-cooling (5 min)",
                allow_skip=False
            )
            manual_step_idx += 1

        if 'immerse' not in _cool_done:
            print("\n" + Fore.CYAN + f"Step {manual_step_idx}: LN₂ Immersion (~{cts_ln2_fill_wait//60} minutes)" + Style.RESET_ALL)
            print("  1. Set CTS to " + Fore.CYAN + "STATE 4 (LN₂ Immersion)" + Style.RESET_ALL)
            print(f"  2. Wait for LN₂ to reach " + Fore.CYAN + "LEVEL 3 or 4" + Style.RESET_ALL)
            print(f"  3. Monitor level sensors every few minutes")
            print(f"  4. Expected wait time: ~{cts_ln2_fill_wait//60} minutes")

            ### LN2 Refill Wait Timer
            timer_count(
                start_message=f"⏰ Wait for LN2 Refill (~{cts_ln2_fill_wait//60} min)!",
                exit_hint="Type 's' to stop",
                end_message="✅ Timer complete!",
                auto_exit_seconds=cts_ln2_fill_wait,
                exit_chars=['s', 'stop']
            )

        # Confirm LN2 Level
        print("\n" + Fore.CYAN + "=" * 70)
        print("  CTS COLD DOWN STATUS CHECK")
        print("=" * 70 + Style.RESET_ALL)
        print(Fore.YELLOW + "⚠️  Please ensure:" + Style.RESET_ALL)
        print("   • LN2 level has reached " + Fore.CYAN + "LEVEL 3 or 4" + Style.RESET_ALL)
        print("   • Heat LED is " + Fore.GREEN + "OFF" + Style.RESET_ALL)

        print(Fore.YELLOW + "\n⚠️  Please verify CTS is fully cooled down:" + Style.RESET_ALL)
        print("   • LN₂ level has reached LEVEL 3 or 4")
        print("   • Heat LED is OFF")
        print("\nType " + Fore.GREEN + "'confirm'" + Style.RESET_ALL + " to continue, or " + Fore.CYAN + "'j'" + Style.RESET_ALL + " to skip")

        while True:
            com = input(Fore.YELLOW + '>> ' + Style.RESET_ALL).strip().lower()
            if com == 'confirm':
                print(Fore.GREEN + "✓ CTS cool down confirmed." + Style.RESET_ALL)
                break
            elif com == 'j':
                print_status('warning', "⚠️  Skipping CTS cool down confirmation - ensure conditions are met!")
                break
            else:
                print(Fore.RED + "Invalid input. Type 'confirm' or 'j'" + Style.RESET_ALL)

    # Load Cold QC Info
    infoln = cts.read_csv_to_dict(csv_file_implement, 'LN')

    # Cold QC Action Selection
    while True:
        if True:
            if True:
                print_separator()
                # Power ON WIB
                print_step("Powering ON WIB", 1, 4)
                psu.set_channel(1, 12.0, 3.0, on=True)
                psu.set_channel(2, 12.0, 3.0, on=True)
                print_status('info', "Initializing ethernet link (35 seconds)...")
                time.sleep(35)

                # Cold QC Steps
                print_step("Testing WIB connection", 2, 4)
                QC_Process(path=infoln['QC_data_root_folder'], QC_TST_EN=77, input_info=infoln)

                print_step("WIB initialization", 3, 4, "<2 min")
                QC_Process(path=infoln['QC_data_root_folder'], QC_TST_EN=0, input_info=infoln)
                QC_Process(path=infoln['QC_data_root_folder'], QC_TST_EN=1, input_info=infoln)

                ##### Cold Checkout with Auto-Retry (Step C2, <3 min)
                print_step("FEMB cold checkout", 4, 4, "<3 min")

                # Auto-retry loop: max 3 attempts (1 initial + 2 retries)
                max_cold_checkout_attempts = 3
                cold_checkout_attempt = 0
                cold_checkout_passed = False
                lcdata_path = None
                lcreport_path = None

                while cold_checkout_attempt < max_cold_checkout_attempts:
                    cold_checkout_attempt += 1

                    if cold_checkout_attempt > 1:
                        print(Fore.YELLOW + f"\n🔄 Cold Checkout Retry {cold_checkout_attempt - 1}/2" + Style.RESET_ALL)

                    # Run cold checkout
                    lcdata_path, lcreport_path = QC_Process(
                        path=infoln['QC_data_root_folder'],
                        QC_TST_EN=2,
                        input_info=infoln
                    )
                    # Save paths to shared file for CTS_Real_Time_Monitor.py
                    if lcdata_path and lcreport_path:
                        save_qc_paths(lcdata_path, lcreport_path, "Cold_Checkout")

                    # Wait for test files to be fully written
                    time.sleep(2)

                    # Check result using the specific paths returned by QC_Process
                    cold_checkout_passed = check_checkout_result(lcdata_path, lcreport_path)

                    # Tester exited with 'e': keep FAILED and continue to next step, no more retries
                    if lcdata_path == CHECKOUT_USER_EXIT:
                        print_status('error', "Cold Checkout FAILED (exited by tester) - continue to next step")
                        break

                    if cold_checkout_passed:
                        print_status('success', f"Cold Checkout PASSED (attempt {cold_checkout_attempt})")
                        break
                    else:
                        print_status('error', f"Cold Checkout FAILED (attempt {cold_checkout_attempt})")

                        if cold_checkout_attempt < max_cold_checkout_attempts:
                            print(Fore.YELLOW + f"  Automatically retrying... ({max_cold_checkout_attempts - cold_checkout_attempt} attempts remaining)" + Style.RESET_ALL)
                            time.sleep(2)  # Brief pause before retry

                # Handle cold checkout failure after all retries
                if not cold_checkout_passed:
                    print(Fore.RED + "\n" + "=" * 70)
                    print("  ⚠️  COLD CHECKOUT FAILED AFTER 3 ATTEMPTS")
                    print("  ➡️  Proceeding to Cold QC anyway...")
                    print("=" * 70 + Style.RESET_ALL)

                    # Print fault file paths
                    print(Fore.YELLOW + "\n" + "-" * 70)
                    print("  📋 Checking for fault files in Cold Checkout results...")
                    print("-" * 70 + Style.RESET_ALL)
                    check_fault_files(
                        paths=[lcdata_path, lcreport_path],
                        show_p_files=False,
                        inform=infoln,
                        time_limit_hours=None
                    )

                    # Send email notification
                    print(Fore.YELLOW + "\n📧 Sending failure notification email..." + Style.RESET_ALL)
                    send_email.send_email(
                        sender, password, receiver,
                        f"Cold Checkout Failed - {pre_info.get('test_site', 'Unknown')}",
                        f"Cold Checkout failed after {max_cold_checkout_attempts} attempts. Proceeding to Cold QC test.\n\nTest Data Path: {lcdata_path}\nTest Report Path: {lcreport_path}\nScript: {MAIN_SCRIPT}"
                    )

                # # CTS Level Monitoring (if automatic mode)
                # if cryo_auto_mode:
                #     print_step("Checking CTS LN₂ level", estimated_time="<5 sec")
                #     tc_level, dewar_level = cryo.cts_status()
                #     if tc_level >= 3:
                #         print_status('success', f"LN₂ Level OK - Chamber: Level {tc_level}, Dewar: {dewar_level}")
                #     else:
                #         print_status('warning', f"LN₂ Level Low - Chamber: Level {tc_level}, Dewar: {dewar_level}")
                #         print(Fore.YELLOW + "⚠️  Consider refilling before continuing" + Style.RESET_ALL)
                #
                # print_separator()
                # print_step("FEMB Cold Quality Control Test", estimated_time="<30 min")
                # lqdata_path, lqreport_path = QC_Process(path=infoln['QC_data_root_folder'], QC_TST_EN=3, input_info=infoln)
                # # time.sleep(120)
                # # Save paths to shared file for CTS_Real_Time_Monitor.py
                # if lqdata_path and lqreport_path:
                #     save_qc_paths(lqdata_path, lqreport_path, "Cold_QC")
                #
                # # Network sync is handled by CTS_Real_Time_Monitor.py
                #
                # print(Fore.CYAN + "🔄 Closing WIB Linux system..." + Style.RESET_ALL)
                # QC_Process(path=infoln['QC_data_root_folder'], QC_TST_EN=6, input_info=infoln)
                #
                # # Power Off WIB (with retries)
                # print(Fore.YELLOW + "⚡ Powering OFF WIB..." + Style.RESET_ALL)
                # max_attempts = 5
                # attempt = 0
                #
                # while True:
                #     total_i = 0
                #     print("\n" + Fore.CYAN + "Checking WIB current..." + Style.RESET_ALL)
                #     psu.turn_off_all()
                #     for ch in (1, 2):
                #         v, i = psu.measure(ch)
                #         print(f"  CH{ch}: {v:.3f} V, {i:.3f} A")
                #         total_i += i
                #
                #     print(Fore.CYAN + f"  Total current: {total_i:.3f} A" + Style.RESET_ALL)
                #
                #
                #     if total_i < 0.2:
                #         print(Fore.GREEN + "✓ WIB power OFF successful." + Style.RESET_ALL)
                #         break
                #
                #     attempt += 1
                #     print(Fore.YELLOW + f"⚠️  Power off attempt {attempt}/{max_attempts} failed." + Style.RESET_ALL)
                #
                #     if attempt >= max_attempts:
                #         print(Fore.RED + "\n" + "=" * 60)
                #         print("⚠️  MANUAL INTERVENTION REQUIRED")
                #         print("=" * 60 + Style.RESET_ALL)
                #         while True:
                #             print(Fore.YELLOW + "Please manually power off the WIB." + Style.RESET_ALL)
                #             print('Type ' + Fore.GREEN + '"confirm"' + Style.RESET_ALL + ' when done')
                #             com = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
                #             if com.lower() == "confirm":
                #                 print(Fore.GREEN + "✓ Manual confirmation received." + Style.RESET_ALL)
                #                 break
                #         break

                print_separator()
                print_status('success', "Cold QC completed!")

                ##### Close WIB Linux + Power OFF (always run after Cold QC for safety)
                # NOTE: the retry-driven power-off loop (and the separate
                # "Cold QC test" QC_Process call above it) that used to live
                # here was commented out in a past refactor and never
                # replaced -- the WIB was staying powered on straight
                # through the LN2 chamber warm-up that follows this phase.
                print(Fore.CYAN + "🔄 Shutting down WIB Linux system..." + Style.RESET_ALL)
                QC_Process(path=infoln['QC_data_root_folder'], QC_TST_EN=6, input_info=infoln)
                print(Fore.YELLOW + "⚡ Powering OFF WIB..." + Style.RESET_ALL)
                safe_power_off(psu)

                # CTS Level Monitoring after Cold QC (if automatic mode)
                if cryo_auto_mode:
                    print_step("Final CTS LN₂ level check", estimated_time="<5 sec")
                    tc_level, dewar_level = cryo.cts_status()
                    if cryo.manual_flg:
                        cts_fallback_to_manual("Final CTS LN₂ level check")
                    elif tc_level >= 3:
                        print_status('success', f"LN₂ Level maintained - Chamber: Level {tc_level}, Dewar: {dewar_level}")
                    else:
                        print_status('warning', f"LN₂ Level depleted - Chamber: Level {tc_level}, Dewar: {dewar_level}")
                print_separator()
            time.sleep(2)

            print(Fore.GREEN + "\n🎉 Cold QC completed!" + Style.RESET_ALL)
            # QC summary email will be sent automatically by CTS_Real_Time_Monitor.py
            # after t16 analysis completes (waits 500 seconds then sends summary)
            print_status('info', "QC summary will be sent by Real-Time Monitor after report generation")

            break

        # else:
        #     print_status('error', "Invalid input. Please enter 'y', 's', or 'e'")

    # Warm Up CTS - Direct control without notices
    print_status('info', f"CTS warm-up starting (~{cts_warmup_wait//60} min)")

    _warm_started = False
    if cryo_auto_mode:
        # Automatic CTS Warm-up - direct control
        if cryo.cryo_warmgas_start(waitminutes=cts_warmup_wait//60):
            _warm_started = True
            countdown_timer(
                total_seconds=cts_warmup_wait,
                message=f"CTS Warm-up (~{cts_warmup_wait//60} min)",
                allow_skip=True
            )
            if cryo.cryo_warmgas_finish():
                print_status('success', "CTS warm-up completed - CTS set to IDLE state")
            else:
                cts_fallback_to_manual("Set CTS to IDLE after warm-up")
        else:
            cts_fallback_to_manual("Start CTS warm-up")

    if not cryo_auto_mode:
        # Manual mode (or auto failed above)
        if not _warm_started:
            confirm_cts_state("STATE 2 (Warm Gas)")
            timer_count(
                start_message=f"Warm-up timer ({cts_warmup_wait//60} min)",
                exit_hint="'s' to stop",
                end_message="Timer complete",
                auto_exit_seconds=cts_warmup_wait,
                exit_chars=['s', 'stop']
            )
        confirm_cts_state("STATE 1 (IDLE)")

# ============================================================================
## PHASE 5: FINAL CHECKOUT
# ============================================================================
# Skip if checkout failed in Phase 3
if 5 in state_list and not goto_disassembly:
    print_phase_header(5, 6, "Final Checkout", "<35 min")
    inform = cts.read_csv_to_dict(csv_file_implement, 'RT')
    while True:
        if True:
            print_separator()
            # Power on WIB
            print_step("Powering ON WIB", 1, 4)
            psu.set_channel(1, 12.0, 3.0, on=True)
            psu.set_channel(2, 12.0, 3.0, on=True)

            print_status('info', "Establishing Ethernet communication (35 seconds)...")
            time.sleep(35)

            # Ping WIB
            print_step("Testing WIB connection", 2, 4)
            QC_Process(path=inform['QC_data_root_folder'], QC_TST_EN=77, input_info=inform)

            # WIB Initial
            print_step("WIB initialization", 3, 4, "<2 min")
            QC_Process(path=inform['QC_data_root_folder'], QC_TST_EN=0, input_info=inform)
            QC_Process(path=inform['QC_data_root_folder'], QC_TST_EN=1, input_info=inform)

            ##### Final Checkout with Auto-Retry (Step C2, <3 min)
            print_step("FEMB final checkout", 4, 4, "<3 min")

            # Auto-retry loop: max 3 attempts (1 initial + 2 retries)
            max_final_checkout_attempts = 3
            final_checkout_attempt = 0
            final_checkout_passed = False
            first_final_auto_retry_done = False
            fcdata_path = None
            fcreport_path = None

            while final_checkout_attempt < max_final_checkout_attempts:
                final_checkout_attempt += 1

                if final_checkout_attempt > 1 and not first_final_auto_retry_done:
                    print(Fore.YELLOW + f"\n🔄 Final Checkout Retry {final_checkout_attempt - 1}/2" + Style.RESET_ALL)

                # Run final checkout
                fcdata_path, fcreport_path = QC_Process(
                    path=inform['QC_data_root_folder'],
                    QC_TST_EN=5,
                    input_info=inform
                )
                # Save paths to shared file for CTS_Real_Time_Monitor.py
                if fcdata_path and fcreport_path:
                    save_qc_paths(fcdata_path, fcreport_path, "Final_Checkout")

                # Wait for test files to be fully written
                time.sleep(2)

                # Check result using the specific paths returned by QC_Process
                final_checkout_passed = check_checkout_result(fcdata_path, fcreport_path)

                # Tester exited with 'e': keep FAILED and continue to next step, no more retries
                if fcdata_path == CHECKOUT_USER_EXIT:
                    print_status('error', "Final Checkout FAILED (exited by tester) - continue to next step")
                    break

                if final_checkout_passed:
                    print_status('success', f"Final Checkout PASSED (attempt {final_checkout_attempt})")
                    break
                else:
                    print_status('error', f"Final Checkout FAILED (attempt {final_checkout_attempt})")

                    # Only auto-retry during first 3 attempts
                    if final_checkout_attempt < max_final_checkout_attempts and not first_final_auto_retry_done:
                        print(Fore.YELLOW + f"  Automatically retrying... ({max_final_checkout_attempts - final_checkout_attempt} attempts remaining)" + Style.RESET_ALL)
                        time.sleep(2)
                    else:
                        # After 3 automatic attempts failed, switch to manual retry mode
                        first_final_auto_retry_done = True

                        # Send email notification (only once after initial 3 failures)
                        if final_checkout_attempt == max_final_checkout_attempts:
                            print(Fore.RED + "\n" + "=" * 70)
                            print("  ⚠️  FINAL CHECKOUT FAILED AFTER 3 ATTEMPTS")
                            print("=" * 70 + Style.RESET_ALL)
                            print(Fore.YELLOW + "📧 Sending failure notification email..." + Style.RESET_ALL)
                            send_email.send_email(
                                sender, password, receiver,
                                f"Final Checkout Failed - {pre_info.get('test_site', 'Unknown')}",
                                f"Final Checkout failed after {max_final_checkout_attempts} attempts. Awaiting operator decision.\n\nTest Data Path: {fcdata_path}\nTest Report Path: {fcreport_path}\nScript: {MAIN_SCRIPT}"
                            )

                        # User decision with retry option
                        print("\n" + Fore.YELLOW + "⚠️  What would you like to do?" + Style.RESET_ALL)
                        print("  " + Fore.CYAN + "'r'" + Style.RESET_ALL + " - Retry final checkout once more")
                        print("  " + Fore.GREEN + "'c'" + Style.RESET_ALL + " - Continue anyway (not recommended)")
                        print("  " + Fore.RED + "'e'" + Style.RESET_ALL + " - Exit test program")

                        while True:
                            decision = input(Fore.CYAN + ">> " + Style.RESET_ALL).lower()
                            if decision == 'r':
                                print(Fore.CYAN + "🔄 Retrying final checkout once..." + Style.RESET_ALL)
                                # Continue the while loop for one more attempt
                                max_final_checkout_attempts += 1
                                break
                            elif decision == 'c':
                                # Confirm before continuing despite failure
                                if confirm_function("⚠️  Are you sure you want to continue despite final checkout failure?"):
                                    print(Fore.YELLOW + "⚠️  Continuing despite final checkout failure..." + Style.RESET_ALL)
                                    # Exit checkout loop and continue
                                    final_checkout_attempt = max_final_checkout_attempts
                                    break
                                else:
                                    print(Fore.YELLOW + "Cancelled. Please choose another option." + Style.RESET_ALL)
                                    continue
                            elif decision == 'e':
                                # Confirm before exiting
                                if confirm_function("⚠️  Are you sure you want to exit the test program?"):
                                    print(Fore.RED + "Exiting test program..." + Style.RESET_ALL)
                                    sys.exit()
                                else:
                                    print(Fore.YELLOW + "Cancelled. Please choose another option." + Style.RESET_ALL)
                                    continue
                            else:
                                print(Fore.RED + "Invalid input. Please enter 'r', 'c', or 'e'" + Style.RESET_ALL)

            # Final QC
            print_separator()
            print_step("Shutting down WIB Linux system")
            QC_Process(path=inform['QC_data_root_folder'], QC_TST_EN=6, input_info=inform)

            # Finish
            print_separator("=")
            print_status('success', "FINAL CHECKOUT COMPLETED!")
            print_separator("=")

            ### Send Final QC Summary Email
            print(Fore.CYAN + "📧 Generating overall QC summary and sending final notification..." + Style.RESET_ALL)
            try:
                # Overall pass/fail is based on the Checkout results already
                # captured at runtime (Warm/Cold/Final Checkout). QC test
                # result files are no longer analyzed on the PC side.
                checkout_ok = checkout_passed if 'checkout_passed' in locals() else True
                cold_checkout_ok = cold_checkout_passed if 'cold_checkout_passed' in locals() else True
                final_checkout_ok = final_checkout_passed if 'final_checkout_passed' in locals() else True
                overall_passed = checkout_ok and cold_checkout_ok and final_checkout_ok

                email_body = f"""QC Testing Complete - Ready for Disassembly

Test Site: {pre_info.get('test_site', 'N/A')}
Completion Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

OVERALL TEST SUMMARY:
=====================
  Warm Checkout:  {'✓ PASS' if checkout_ok else '✗ FAIL'}
  Cold Checkout:  {'✓ PASS' if cold_checkout_ok else '✗ FAIL'}
  Final Checkout: {'✓ PASS' if final_checkout_ok else '✗ FAIL'}
  Overall Result: {'✓ PASS' if overall_passed else '✗ FAIL'}

Test Paths:
"""
                if wcdata_path:
                    email_body += f"  Warm Checkout Data: {wcdata_path}\n"
                    email_body += f"  Warm Checkout Report: {wcreport_path}\n"
                if lcdata_path:
                    email_body += f"  Cold Checkout Data: {lcdata_path}\n"
                    email_body += f"  Cold Checkout Report: {lcreport_path}\n"
                if fcdata_path:
                    email_body += f"  Final Checkout Data: {fcdata_path}\n"
                    email_body += f"  Final Checkout Report: {fcreport_path}\n"

                email_body += f"""
Next Steps:
  1. Power OFF the WIB
  2. Proceed to disassembly
  3. Store CRP Patch Panels according to test results

Script: {MAIN_SCRIPT}
"""
                send_email.send_email(
                    sender, password, receiver,
                    f"QC Complete - Please Disassemble CRP Patch Panels - {pre_info.get('test_site', 'N/A')}",
                    email_body
                )
                print_status('success', "QC summary email sent")
            except Exception as e:
                print_status('warning', f"Failed to send final QC summary email: {e}")

            print_status('warning', "IMPORTANT: Please power OFF the WIB!")

            # Auto/manual power off
            safe_power_off(psu)

            break

        else:
            print_status('error', "Invalid input. Please enter 'y', 's', or 'e'")

# ============================================================================
## PHASE 6: DISASSEMBLY
# ============================================================================
# Always execute Phase 6 if selected, or if goto_disassembly flag is set
if 6 in state_list or goto_disassembly:
    # Display reason for entering disassembly phase
    if goto_disassembly:
        print_separator("=")
        print_status('warning', "ENTERING DISASSEMBLY DUE TO TEST FAILURE")
        print_separator("=")
        print(Fore.YELLOW + "\nTest failed and user chose to exit. Proceeding to disassembly...\n" + Style.RESET_ALL)

    print_phase_header(6, 6, "Disassembly")
    print(Fore.YELLOW + "\n⚠️  Please:" + Style.RESET_ALL)
    print("   • Remove and disassemble the Patch Panel test structure\n")

    ### Step 1: Remove the test structure from the CTS
    print_step("Remove the test structure from the CTS", 1, 6)
    show_popup_pages("Remove from CTS", [21, 22, 23])
    # confirm_function("Confirm the test structure has been moved out of the CTS chamber")

    ### Step 2: Remove the cable bundle
    print_step("Remove the cable bundle", 2, 6)
    show_popup_pages("Bundle off", [24, 25])
    # confirm_function("Confirm the cable bundle has been disassembled")

    ### Step 3: Remove the data daisy chain
    print_step("Remove the data daisy chain", 3, 6)
    show_popup_pages("Data chain off", [26, 27])
    # confirm_function("Confirm the Data Daisy Chain has been removed")

    ### Step 4: Remove the adaptor boards
    print_step("Remove the adaptor boards", 4, 6)
    show_popup_pages("Boards off", [28, 29])
    # confirm_function("Confirm all 6 adaptor boards have been removed")

    ### Step 5: Remove the power cables
    print_step("Remove the power cables", 5, 6)
    show_popup_pages("Power cables off", [30, 31])
    # confirm_function("Confirm the power cables have been removed")

    ### Step 6: Patch Panel SN Verification & Packaging
    print_step("Patch Panel SN verification & packaging", 6, 6)
    print_separator("=")
    print(Fore.CYAN + "PATCH PANEL SN VERIFICATION & PACKAGING" + Style.RESET_ALL)
    print_separator("=")

    # Read assembly data from csv_data
    csv_data_dis = {}
    if os.path.exists(csv_file_implement):
        with open(csv_file_implement, mode='r', newline='', encoding='utf-8-sig') as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 2:
                    key, value = row
                    csv_data_dis[key.strip()] = value.strip()

    # Parse assembly data
    comment_str = csv_data_dis.get('comment', '')
    print(comment_str)
    if comment_str and comment_str != 'QC test':
        assembly_data = parse_assembly_data_from_comment(comment_str)
        patch_panel_sn_recorded = assembly_data.get('patch_panel_sn', '')

        # Pass/fail for the disassembly sticker is based on the Checkout
        # results already captured at runtime (Warm/Cold/Final Checkout).
        checkout_ok = checkout_passed if 'checkout_passed' in locals() else True
        cold_checkout_ok = cold_checkout_passed if 'cold_checkout_passed' in locals() else True
        final_checkout_ok = final_checkout_passed if 'final_checkout_passed' in locals() else True
        overall_checkout_passed = checkout_ok and cold_checkout_ok and final_checkout_ok

        # Show disassembly validation popup: re-scan Patch Panel SN to confirm
        # this is the same unit that was assembled in Phase 1.
        pp_validation = pop.show_patch_panel_disassembly_popup(
            title="Patch Panel Disassembly Validation",
            image_path=popup_png(32 if overall_checkout_passed else 33),
            test_passed=overall_checkout_passed,
            original_sn=patch_panel_sn_recorded
        )

        if pp_validation['all_valid']:
            print_status('success', "Patch Panel SN verification complete - SN matches!")
        else:
            print_status('warning', "Patch Panel SN verification - SN may not match")

        ### Package Patch Panel
        # The packaging slide (page 32 PASS / page 33 FAIL) is shown in the
        # validation popup above; this banner repeats the sticker decision.
        print(Fore.CYAN + f"\n         Patch Panel SN: {patch_panel_sn_recorded}" + Style.RESET_ALL)
        if overall_checkout_passed:
            print("")
            print(Fore.GREEN + "📋📋📋 LABEL >> Decision <<<" + Style.RESET_ALL)
            print(Fore.GREEN + "📋📋📋 LABEL >> Put on Green 'PASS' sticker near the Patch Panel QR <<<" + Style.RESET_ALL)
        else:
            print("")
            print(Fore.RED + "⚠️⚠️⚠️ LABEL >> Decision <<<" + Style.RESET_ALL)
            print(Fore.RED + "⚠️⚠️⚠️ LABEL >> Put on Red 'NG' sticker near the Patch Panel QR <<<" + Style.RESET_ALL)
        print(Fore.YELLOW + "\n         Package the Patch Panel and store it in the designated location." + Style.RESET_ALL)

        print_separator("=")
        print_status('success', "Patch Panel disassembly and packaging complete!")
        print_separator("=")

    else:
        print_status('warning', "No assembly data found - skipping disassembly and packaging validation")
        print(Fore.YELLOW + "         (This may be an older test run without assembly tracking)\n" + Style.RESET_ALL)

    ### Accessory Return Confirmation
    print_separator("=")
    print(Fore.CYAN + "ACCESSORY RETURN CONFIRMATION" + Style.RESET_ALL)
    print_separator("=")
    pop.show_image_popup(
        title="Put Accessories Back - Clean the Test Site",
        image_path=popup_png(34)
    )
    while True:
        print(Fore.YELLOW + "\n⚠️  Please confirm all accessories have been returned to their original positions." + Style.RESET_ALL)
        print('Type ' + Fore.GREEN + '"confirm"' + Style.RESET_ALL + ' to continue')
        order = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)

        if order.lower() == "confirm":
            print(Fore.GREEN + "✓ Accessories check completed. Thank you!" + Style.RESET_ALL)
            break
        else:
            print(Fore.RED + "Not confirmed. Please verify again." + Style.RESET_ALL)

if any(x in state_list for x in [3, 4, 5]):
    psu.close()

### 52. Display Completion Message
# print("\n" + Fore.GREEN + "=" * 70)
# print_status('success', "QC TEST CYCLE COMPLETED!")
# print("=" * 70 + Style.RESET_ALL)
# print(Fore.CYAN + "\nPlease prepare for the next test cycle.\n" + Style.RESET_ALL)

### 53. Final Comprehensive Result Check (Optional)
time.sleep(2)

paths = []

print(Fore.CYAN + "\n" + "=" * 70)
print("  FINAL COMPREHENSIVE RESULTS REVIEW")
print("=" * 70 + Style.RESET_ALL)

print(Fore.YELLOW + "\n📁 Collecting test result paths from this run..." + Style.RESET_ALL)

# Add warm checkout paths (Phase 3)
if wcdata_path:
    paths.extend([wcdata_path, wcreport_path])
    print(Fore.CYAN + f"  ✓ Warm Checkout Data:   {wcdata_path}" + Style.RESET_ALL)
    print(Fore.CYAN + f"  ✓ Warm Checkout Report: {wcreport_path}" + Style.RESET_ALL)

# Add warm QC paths (Phase 3)
if wqdata_path:
    paths.extend([wqdata_path, wqreport_path])
    print(Fore.CYAN + f"  ✓ Warm QC Data:         {wqdata_path}" + Style.RESET_ALL)
    print(Fore.CYAN + f"  ✓ Warm QC Report:       {wqreport_path}" + Style.RESET_ALL)

# Add cold checkout paths (Phase 4)
if lcdata_path:
    paths.extend([lcdata_path, lcreport_path])
    print(Fore.CYAN + f"  ✓ Cold Checkout Data:   {lcdata_path}" + Style.RESET_ALL)
    print(Fore.CYAN + f"  ✓ Cold Checkout Report: {lcreport_path}" + Style.RESET_ALL)

# Add cold QC paths (Phase 4)
if lqdata_path:
    paths.extend([lqdata_path, lqreport_path])
    print(Fore.CYAN + f"  ✓ Cold QC Data:         {lqdata_path}" + Style.RESET_ALL)
    print(Fore.CYAN + f"  ✓ Cold QC Report:       {lqreport_path}" + Style.RESET_ALL)

# Add final checkout paths (Phase 5)
if fcdata_path:
    paths.extend([fcdata_path, fcreport_path])
    print(Fore.CYAN + f"  ✓ Final Checkout Data:  {fcdata_path}" + Style.RESET_ALL)
    print(Fore.CYAN + f"  ✓ Final Checkout Report: {fcreport_path}" + Style.RESET_ALL)

if len(paths) == 0:
    print(Fore.YELLOW + "  ⚠️  No test paths were generated during this run" + Style.RESET_ALL)
else:
    print(Fore.GREEN + f"\n✓ Total paths collected: {len(paths)}" + Style.RESET_ALL)

# ----------------------------------------------------------------------------
# Upload Test Data to Network Drive
# ----------------------------------------------------------------------------
### 53a. Upload all test data and reports to network drive
print("\n" + Fore.CYAN + "Preparing to upload test data to network drive..." + Style.RESET_ALL)

# Load network upload path from config
try:
    with open(technician_csv, mode='r', newline='', encoding='utf-8-sig') as file:
        reader = csv.reader(file)
        upload_config = {}
        for row in reader:
            if len(row) == 2:
                key, value = row
                upload_config[key.strip()] = value.strip()

    network_upload_path = upload_config.get('Network_Upload_Path', '/data/femb')
    qc_root = upload_config.get('QC_data_root_folder', '/mnt/data')
except Exception as e:
    print_status('warning', f"Could not load upload configuration: {e}")
    network_upload_path = '/data/femb'
    qc_root = '/mnt/data'

femb_ids = []
try:
    # Try to read from csv_file_implement to get FEMB IDs
    if os.path.exists(csv_file_implement):
        with open(csv_file_implement, mode='r', newline='', encoding='utf-8-sig') as file:
            reader = csv.reader(file)
            temp_data = {}
            for row in reader:
                if len(row) == 2:
                    key, value = row
                    temp_data[key.strip()] = value.strip()

            # Extract FEMB IDs from SLOT0 and SLOT1
            for slot_key in ['SLOT0', 'SLOT1', 'SLOT2', 'SLOT3']:
                if slot_key in temp_data:
                    femb_id = temp_data[slot_key]
                    if femb_id and femb_id not in ['EMPTY', 'N/A', '', ' ']:
                        femb_ids.append(femb_id)
except Exception as e:
    print_status('warning', f"Could not read FEMB IDs: {e}")

print(Fore.CYAN + f"Network upload path: {network_upload_path}" + Style.RESET_ALL)
print(Fore.CYAN + f"FEMB IDs: {', '.join(femb_ids) if femb_ids else 'None'}" + Style.RESET_ALL)
while True:
    print(Fore.CYAN + "Please confirm the CTS is power off" + Style.RESET_ALL)
    com = input(Fore.YELLOW + "  Type 'CTS off' to confirm >> " + Style.RESET_ALL)
    if com.strip().lower() == 'cts off':
        break
    print(Fore.RED + "  Invalid input. Please type 'CTS off'." + Style.RESET_ALL)
### 55. Close CTS and Exit
while True:
    print("Enter 'exit' to exit ...")
    com = input(Fore.YELLOW + '>> ' + Style.RESET_ALL)
    if com.lower() == "exit":
        break
    else:
        print(Fore.RED + "Invalid input. Please try again." + Style.RESET_ALL)

# ============================================================================
## MAIN PROGRAM ENTRY POINT
# ============================================================================
### 56. Main Entry - Close Terminal Window
if __name__ == "__main__":
    print(Fore.CYAN + "Process ongoing..." + Style.RESET_ALL)
    print(Fore.GREEN + "✓ Completed. Enter 'exit' in the last line to exit ..." + Style.RESET_ALL)
    time.sleep(1)
    # close_terminal()