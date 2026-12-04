# -*- coding: utf-8 -*-
"""
Created on Mon Sep  9 11:00:21 2019

"""

import os
import sys
import time
import os.path
import serial

from colorama import just_fix_windows_console, Fore, Style
just_fix_windows_console()

# Ubuntu / Linux  (e.g. '/dev/ttyACM0', '/dev/ttyACM1', '/dev/ttyUSB0')
CTS_PORT_LINUX   = None   # <-- fill in, e.g. '/dev/ttyACM1'

# Windows         (e.g. 'COM3', 'COM4')
CTS_PORT_WINDOWS = 'COM5'   # <-- fill in, e.g. 'COM3'

# Import send_email for timeout notifications
try:
    import GUI.send_email as send_email
    EMAIL_AVAILABLE = True
except ImportError:
    EMAIL_AVAILABLE = False

# Import countdown timer for visual wait display
try:
    from qc_utils import countdown_timer
except ImportError:
    # Fallback if qc_utils not available
    def countdown_timer(total_seconds, message="Waiting", allow_skip=True):
        """Fallback countdown using simple sleep"""
        print(f"{message} - {total_seconds//60} minutes...")
        time.sleep(total_seconds)
        return True
#from sendemail import sendemail
####### Input test information #######
#Red = '\033[91m'
#Green = '\033[92m'
#Blue = '\033[94m'
#Cyan = '\033[96m'
#White = '\033[97m'
#Yellow = '\033[93m'
#Magenta = '\033[95m'
#Grey = '\033[90m'
#Black = '\033[90m'
#Default = '\033[99m'

# ============================================================
# CTS Serial Port Configuration
# Fill in the port for your platform and leave the other None.
# ============================================================



import platform as _platform
_os = _platform.system()
if _os == "Windows" and CTS_PORT_WINDOWS:
    CTS_PORT = CTS_PORT_WINDOWS
elif _os != "Windows" and CTS_PORT_LINUX:
    CTS_PORT = CTS_PORT_LINUX
else:
    CTS_PORT = None   # auto-detect via get_serial_ports()

# ============================================================

from serial.tools import list_ports

def get_serial_ports():
    ports = []
    for port in list_ports.comports():
        dev = port.device
        if dev.startswith("/dev/ttyACM") or dev.startswith("/dev/ttyUSB") or dev.startswith("COM"):
            ports.append(dev)
    return ports


def parse_uart_bytes(data: bytes) -> dict:
    """
    Parse UART byte data into a structured dictionary.
    """
    # Decode bytes to string
    text = data.decode("utf-8", errors="ignore")

    # Normalize line endings and split
    lines = text.replace("\r\r\n", "\r\n").strip().split("\r\n")

    result = {}
    level_sensors = {}

    for line in lines:
        if "=" in line:
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()

            # Handle indexed LevelSensor entries
            if key.startswith("LevelSensor["):
                index = int(key[key.find("[") + 1 : key.find("]")])
                level_sensors[index] = int(value)
            else:
                result[key] = int(value) if value.isdigit() else value
        else:
            # Store non key=value lines
            result["status"] = line.strip()

    if level_sensors:
        result["LevelSensor"] = level_sensors

    return result

class cryobox:
    def __init__(self):
        self.cmd_dict={}
        self.cmd_dict[b'0'] = b'Do not use'
        self.cmd_dict[b'1'] = b'Setting STATE to 1 (IDLE)'
        self.cmd_dict[b'2'] = b'Setting STATE to 2 (Warm Gas)'
        self.cmd_dict[b'3'] = b'Setting STATE to 3 (Cold Gas)'
        self.cmd_dict[b'4'] = b'Setting STATE to 4 (LN2 Immersion)'
        self.portno = CTS_PORT if CTS_PORT else '/dev/ttyACM1'
        self.ser = None
        self.manual_flg = False
        self.email_info = None  # set by cryo_create() when caller supplies it

    def _load_email_info(self):
        """Email settings from init_setup.csv (None if unavailable)."""
        try:
            _cfg = {}
            _csv = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'init_setup.csv')
            with open(_csv, encoding='utf-8-sig') as _f:
                for _line in _f:
                    if ',' in _line:
                        _k, _v = _line.strip().split(',', 1)
                        _cfg[_k.strip()] = _v.strip()
            return {'sender': _cfg['Email_Sender'], 'password': _cfg['Email_Password'],
                    'receiver': _cfg['email_receiver'],
                    'test_site': _cfg.get('Test_Site', _cfg.get('karTest_Site', _cfg.get('test_site', 'CTS')))}
        except Exception:
            return None

    def _ask_fixed_or_manual(self):
        """
        Ask the tester after a link failure.
        Returns True to retry (issue fixed), False when the tester takes over
        manually (manual_flg is set).
        """
        while True:
            yorn = input("Fixed the issue? (Y/N): ").strip().lower()
            if yorn == 'y':
                return True
            elif yorn == 'n':
                yorn = input("Take over manually (y/n)").strip().lower()
                if yorn == 'y':
                    self.manual_flg = True
                    return False
            else:
                print("Invalid input. Please enter 'Y' or 'N'.")

    def cryo_create(self, email_info=None, interactive=True):
        """
        Open the CTS serial link.
        Returns True when connected, False when the tester took over manually
        (or, with interactive=False, when the link can't be opened -- used by
        the background thread, which must not prompt).
        """
        if email_info:
            self.email_info = email_info  # persist for uart_write error notifications
        if self.manual_flg:
            return False
        while True:
            try:
                self.ser = serial.Serial(self.portno,  115200, timeout=5, write_timeout=5, parity=serial.PARITY_NONE)
                print("CTS Cryogenic box is connected.")
                time.sleep(0.5)  # Optional: allow hardware to stabilize
                return True
            except serial.SerialException:
                if not interactive:
                    print("CTS Cryogenic box connection failed.")
                    return False
                print("Communication error, re-initilize.")
                # Auto-retry raw serial connection 5 times (10 s apart)
                for attempt in range(1, 6):
                    print(Fore.YELLOW + f"  CTS no connection — retry {attempt}/5 in 10 s..." + Style.RESET_ALL)
                    time.sleep(10)
                    try:
                        self.ser = serial.Serial(self.portno, 115200, timeout=5, write_timeout=5, parity=serial.PARITY_NONE)
                        print(Fore.GREEN + f"  CTS reconnected on attempt {attempt}/5." + Style.RESET_ALL)
                        time.sleep(0.5)
                        return True
                    except serial.SerialException:
                        print(Fore.RED + f"  Attempt {attempt}/5 failed." + Style.RESET_ALL)

                # Retries failed — send email, then scan the ports / ask tester
                print(Fore.RED + "\nCan't build communication with CTS." + Style.RESET_ALL)
                email_info = email_info or self.email_info or self._load_email_info()
                if EMAIL_AVAILABLE and email_info:
                    try:
                        send_email.send_email(
                            email_info['sender'],
                            email_info['password'],
                            email_info['receiver'],
                            f"CTS Connection FAILED - {email_info.get('test_site', 'CTS')}",
                            f"CTS Cryogenic box connection failed.\n"
                            f"Port: {self.portno}\nManual intervention required."
                        )
                        print(Fore.YELLOW + "📧 Failure notification email sent." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.YELLOW + f"⚠️  Failed to send email: {e}" + Style.RESET_ALL)
                # Already retried 5 times above, so scan without auto-retries.
                # cts_init_setup() returns False only when the tester takes over manually
                if self.cts_init_setup(auto_retries=0):
                    print ("COM port for CTS is located")
                else:
                    return False

    def cryo_close(self):
        try: 
            self.ser.close()
            print ("cryogenic box is disconnected")
        except Exception as e:
            print(f"Cryo Control Box Serial close error: {e}")

    def uart_write(self, mode=b'1', interactive=True):
        """Returns True when written, False when the tester took over manually."""
        attempt = 0
        while True:
            try:
                self.ser.write(mode+b'\r')
                return True
            except Exception as e:
                attempt += 1
                if attempt < 5 and not isinstance(e, serial.SerialTimeoutException):
                    print(f"Cryo Control Box Unexpected Serial error (attempt {attempt}/5): {e}, retrying...")
                    time.sleep(1)
                    continue
                attempt = 0
                print(f"Cryo Control Box Serial write error: {e}")
                if not interactive:
                    return False
                _ei = self.email_info or self._load_email_info()
                if EMAIL_AVAILABLE and _ei:
                    try:
                        send_email.send_email(
                            _ei['sender'],
                            _ei['password'],
                            _ei['receiver'],
                            f"CTS Serial ERROR - {_ei.get('test_site', 'CTS')}",
                            f"CTS Cryogenic box encountered a serial error after 5 retries.\n"
                            f"Port: {self.portno}\nError: {e}\nManual intervention required."
                        )
                        print(Fore.YELLOW + "📧 Serial error notification email sent." + Style.RESET_ALL)
                    except Exception as mail_err:
                        print(Fore.YELLOW + f"⚠️  Failed to send email: {mail_err}" + Style.RESET_ALL)
                print("Please call the tech coordinator to fix it.")
                if not self._ask_fixed_or_manual():
                    return False
                self.cryo_close()
                if not self.cryo_create():
                    return False

    def uart_read(self):
        try:
            val = self.ser.read(4096)
        except Exception as e:
            print(f"Cryo Control Box Serial read error: {e}")
            val = b''
        return val

    def cryo_cmd(self, mode=b'1', max_tries=5, interactive=True):
        """
        Send a command. For b'm' (status) read until the 'Pressure=' reply.
        Returns the parsed status ({} for other commands), or None when the
        link failed and the tester took over manually (with interactive=False:
        when the write failed or no status reply came after max_tries).
        """
        rd = b''
        tries = 0
        while True:
            if not self.uart_write(mode, interactive=interactive):
                return None
            if mode != b'm':
                return {}
            time.sleep(2)
            rd = rd + self.uart_read()
            if b'Pressure=' in rd:
                return parse_uart_bytes(data=rd)
            tries += 1
            if tries >= max_tries:
                print(Fore.RED + f"No status reply from CTS after {tries} tries." + Style.RESET_ALL)
                if not interactive or not self._ask_fixed_or_manual():
                    return None
                tries = 0
                rd = b''

    def chamber_level(self, parsed):
        levelstats=[0,0,0,0,0,0,0,0]
        dewar_level = parsed['LevelSensor'][1]-25400
        for i in range(8):
            adc0 = parsed['LevelSensor'][i]
            if adc0 < 10000:
                levelstats[i]= 1 #too low -- shorted out?                   
            elif adc0 < 16000:
                levelstats[i]= 2 #~room temperature                 
            elif adc0 < 18400:
                levelstats[i]= 3 #in cold gas                
            elif adc0 < 25000:
                levelstats[i]= 4 #immersed                
            else:
                levelstats[i]= 5 #Too high -- open circuit?            
        TC_level = 0
        if (levelstats[3] ==4 ): TC_level = 1
        if (levelstats[4] ==4 ): TC_level = 2
        if (levelstats[5] ==4 ): TC_level = 3
        if (levelstats[6] ==4 ): TC_level = 4
        if (levelstats[7] ==4 ): TC_level = 5 #overfill#error
        return TC_level, dewar_level

    def cts_init_setup(self, auto_retries=5):
        """
        Scan the serial ports for the CTS box.
        If no serial port exists, rescan auto_retries times (10 s apart) before
        emailing and asking the tester.
        Returns True when found (manual_flg is cleared), False only when the
        tester takes over manually.
        """
        first_scan = True
        while True:
            try:
                # If port is hardcoded, skip scan and use it directly
                if CTS_PORT:
                    portnos = [CTS_PORT]
                else:
                    portnos = get_serial_ports()
                print (portnos)
            except Exception as e:
                print (f"Can't locate CTS COM port, please contact tech coordiantor: {e}")
                yorn = input ("Take over manually (y/n)")
                if 'Y' in yorn or 'y' in yorn:
                    self.manual_flg = True
                    return False
                continue

            # First scan found nothing: retry automatically before asking the tester
            if len(portnos) == 0 and first_scan:
                for attempt in range(1, auto_retries + 1):
                    print(Fore.YELLOW + f"  No CTS serial port found — retry {attempt}/{auto_retries} in 10 s..." + Style.RESET_ALL)
                    time.sleep(10)
                    portnos = get_serial_ports()
                    if portnos:
                        print(Fore.GREEN + f"  Serial port found on attempt {attempt}/{auto_retries}: {portnos}" + Style.RESET_ALL)
                        break
                    print(Fore.RED + f"  Attempt {attempt}/{auto_retries} failed." + Style.RESET_ALL)
            first_scan = False

            if len(portnos) == 0:
                print ("No available serial port exists, please check connection")
                email_info = self._load_email_info()
                if EMAIL_AVAILABLE and email_info:
                    try:
                        send_email.send_email(
                            email_info['sender'], email_info['password'], email_info['receiver'],
                            "ACTION REQUIRED: CTS lost connection - no serial port found",
                            "No available serial port found for CTS.\nPlease check the USB connection and power cycle the CTS control box."
                        )
                        print(Fore.CYAN + "  ✉ Email notification sent to tester." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"  ✗ Failed to send email: {e}" + Style.RESET_ALL)
                print("step 1: Power off cold control box ")
                print("step 2: Unplug USB cable from cold control box ")
                print("step 3: Wait 5 seconds ")
                print("step 4: Turn cold control box back on")
                print("step 5: Replug USB cable to cold control box")
                print("step 6: Call tech coordinator if you can't  fix it")
                fixedflg = input("fixed? (y/n): ")
                if 'Y' in fixedflg or 'y' in fixedflg:
                    continue
                else:
                    yorn = input ("Take over manually (y/n)")
                    if 'Y' in yorn or 'y' in yorn:
                        self.manual_flg = True
                        return False
                    continue
 
            for portno in portnos:
                self.portno = portno
                try:
                    self.ser = serial.Serial(self.portno,  115200, timeout=5, write_timeout=5, parity=serial.PARITY_NONE)
                    print(f"COM port {self.portno} is connected.")
                    time.sleep(0.5)  # Optional: allow hardware to stabilize
                    # Non-interactive: a port that is not the CTS must not hang or prompt
                    parsed = self.cryo_cmd(mode = b'm', max_tries=3, interactive=False)
                    self.cryo_close()
                    if parsed and 'LevelSensor' in parsed.keys():
                        print("CTS Cryogenic box is identified.")
                        self.manual_flg = False
                        return True
                    print(f"COM port {self.portno} is not for CTS control box.")
                except serial.SerialException:
                    print(f"COM port {self.portno} is not for CTS control box.")
                    pass

            yorn = input ("Take over manually (y/n)")
            if 'Y' in yorn or 'y' in yorn:
                self.manual_flg = True
                return False
 
    def cryo_idle(self, interactive=True):
        """Set CTS to STATE 1 (IDLE). False if the link failed / tester took over manually."""
        if self.manual_flg:
            return False
        if self.cryo_create(interactive=interactive):
            parsed = self.cryo_cmd(mode=b'1', interactive=interactive)
            self.cryo_close()
            return parsed is not None
        return False

    def cryo_warmgas(self, waitminutes=1, email_info=None):
        if self.manual_flg:
            return False

        if self.cryo_create(email_info=email_info):
            parsed = self.cryo_cmd(mode=b'2')
            self.cryo_close()
            if parsed is None:
                return False

            # Use countdown timer with animation
            completed = countdown_timer(
                total_seconds=waitminutes*60,
                message=f"CTS Warm Gas Purge (~{waitminutes} min)",
                allow_skip=True
            )

            return self.cryo_idle()
        else:
            return False

    def cryo_warmgas_start(self, waitminutes=1, email_info=None):
        """
        Start warm gas mode and return immediately (non-blocking).
        Returns the end timestamp when CTS will be ready.

        Returns:
            float: Timestamp when CTS will be ready, or None if failed
        """
        if self.manual_flg:
            return None

        if self.cryo_create(email_info=email_info):
            parsed = self.cryo_cmd(mode=b'2')
            self.cryo_close()
            if parsed is None:
                return None
            print(f"CTS Warm Gas started - will be ready in {waitminutes} minutes")
            # Return the timestamp when CTS will be ready
            ready_time = time.time() + (waitminutes * 60)
            return ready_time
        else:
            return None

    def cryo_warmgas_finish(self, email_info=None, interactive=True):
        """
        Finish warm gas mode by setting CTS to IDLE state.
        Call this after the wait time has elapsed.

        Returns:
            bool: True if successful, False otherwise
        """
        if email_info:
            self.email_info = email_info
        if self.cryo_idle(interactive=interactive):
            print("CTS Warm Gas completed - CTS is now in IDLE state")
            return True
        return False

    def cryo_coldgas(self, waitminutes = 5):
        if self.manual_flg:
            return False

        if self.cryo_create():
            parsed = self.cryo_cmd(mode=b'3')
            self.cryo_close()
            if parsed is None:
                return False

            # Use countdown timer with animation
            completed = countdown_timer(
                total_seconds=waitminutes*60,
                message=f"CTS Cold Gas Pre-cooling (~{waitminutes} min)",
                allow_skip=True
            )

            return True
        else:
            return False

    def cryo_immerse(self, waitminutes=30, email_info=None):
        """
        LN2 immersion with automatic level monitoring.

        Args:
            waitminutes: Maximum wait time in minutes (default 30)
            email_info: Dict with email settings {'sender', 'password', 'receiver', 'test_site'}
                       If provided, sends email notification when timeout occurs
        """
        if self.manual_flg:
            return False

        print(Fore.CYAN + f"\n{'='*70}" + Style.RESET_ALL)
        print(Fore.YELLOW + f"  CTS LN₂ Immersion (~{waitminutes} min)" + Style.RESET_ALL)
        print(Fore.CYAN + f"  Monitoring level every 20 seconds..." + Style.RESET_ALL)
        print(Fore.CYAN + f"{'='*70}\n" + Style.RESET_ALL)

        t0 = time.time_ns()//1e9
        if self.cryo_create():
            parsed = self.cryo_cmd(mode=b'4')
            self.cryo_close()
            if parsed is None:
                return False
        else:
            return False

        check_count = 0
        timeout_email_sent = False  # Track if timeout email was already sent

        while True:
            time.sleep(20)
            check_count += 1

            if not self.cryo_create():
                return False  # tester took over manually
            parsed =  self.cryo_cmd(mode=b'm')
            self.cryo_close()
            if not parsed or 'LevelSensor' not in parsed:
                return False  # tester took over manually
            if True:
                tc_level, dewar_level = self.chamber_level(parsed)
                tgap = time.time_ns()//1e9 - t0

                # Display progress with color coding
                mins_elapsed = tgap // 60
                progress_pct = min(100, (tgap / (waitminutes * 60)) * 100)

                if tc_level >= 3:
                    level_color = Fore.GREEN
                    level_status = "✓ Ready"
                elif tc_level >= 2:
                    level_color = Fore.YELLOW
                    level_status = "In Progress"
                else:
                    level_color = Fore.RED
                    level_status = "Filling"

                print(f"{Fore.CYAN}[Check {check_count}] {mins_elapsed} min elapsed | "
                      f"{level_color}Chamber Level: {tc_level} ({level_status}) | "
                      f"{Fore.CYAN}Dewar: {dewar_level}{Style.RESET_ALL}")

                if (tc_level ==3) or (tc_level ==4):
                    print(Fore.GREEN + "\n✓ LN₂ in chamber reached Level 3 - Ready for cold test!" + Style.RESET_ALL)
                    return True

                if tgap > waitminutes*60:
                    # Send timeout email notification (only once)
                    if not timeout_email_sent and email_info and EMAIL_AVAILABLE:
                        try:
                            email_body = f"""LN₂ Immersion Timeout Alert

Test Site: {email_info.get('test_site', 'N/A')}

WARNING: LN₂ immersion has exceeded {waitminutes} minutes without reaching Level 3.

Current Status:
  - Time Elapsed: {int(mins_elapsed)} minutes
  - Chamber Level: {tc_level}
  - Dewar Level: {dewar_level}

Please check the CTS system and LN₂ supply.

This is an automated notification from the CTS QC system.

Script: {os.path.basename(__file__)} (called by CTS_FEMB_QC_top.py)
"""
                            send_email.send_email(
                                email_info['sender'],
                                email_info['password'],
                                email_info['receiver'],
                                f"LN₂ Immersion TIMEOUT - {email_info.get('test_site', 'CTS')}",
                                email_body
                            )
                            print(Fore.YELLOW + "📧 Timeout notification email sent" + Style.RESET_ALL)
                            timeout_email_sent = True
                        except Exception as e:
                            print(Fore.YELLOW + f"⚠️  Failed to send timeout email: {e}" + Style.RESET_ALL)

                    while True:
                        print(Fore.RED + f"\n⚠️  TIMEOUT: Over {waitminutes} minutes, LN₂ still not at Level 3!" + Style.RESET_ALL)
                        yorn = input(Fore.YELLOW + "Fixed? (y/n): " + Style.RESET_ALL)
                        if 'Y' in yorn or 'y' in yorn:
                            t0 = (time.time_ns()//1e9)
                            timeout_email_sent = False  # Reset for next timeout cycle
                            break
                        else:
                            yorn = input(Fore.YELLOW + "Take over manually? (y/n): " + Style.RESET_ALL)
                            if 'Y' in yorn or 'y' in yorn:
                                self.manual_flg = True
                                return False

    def cts_status(self):
        if self.manual_flg:
            return -1, -1

        if self.cryo_create():
            parsed = self.cryo_cmd(mode = b'm')
            self.cryo_close()
            if parsed and 'LevelSensor' in parsed:
                tc_level, dewar_level = self.chamber_level(parsed)
                return tc_level, dewar_level
        return -1, -1  # link failed -- tester took over manually


if __name__=="__main__":
    cryo=cryobox()
    t0 =  time.time_ns()//1e9
    cryo.cts_init_setup() #use only once before checking liquid nitrogen level..
##    print (cryo.manual_flg)
#    print ("Time:", time.time_ns()//1e9 - t0)
#
#    t0 =  time.time_ns()//1e9
    tc_level, dewar_level = cryo.cts_status() #use it to check liquid nitorgen level
    print (tc_level, dewar_level)
#    print ("Time:", time.time_ns()//1e9 - t0)
#
#    t0 =  time.time_ns()//1e9
#    cryo.cryo_coldgas(waitminutes = 1)
#    print ("Time:", time.time_ns()//1e9 - t0)
#
#    t0 =  time.time_ns()//1e9
#    cryo.cryo_immerse(waitminutes = 30)
#    print ("Time:", time.time_ns()//1e9 - t0)

#    t0 =  time.time_ns()//1e9
#    cryo.cryo_warmgas(waitminutes = 1)
#    print ("Time:", time.time_ns()//1e9 - t0)
# 
