import csv

import pyvisa
import time
import usb.core
import usb.util

import os
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

technician_csv = os.path.join(ROOT_DIR, "../init_setup.csv")
print(technician_csv)


# Minimum current limit (in amps) applied ONLY by the KeysightE3632A driver.
# The Rigol path uses two channels at 3 A each (6 A total). The Keysight has a
# single output that must carry the full WIB load on its own, so its set_current
# floors any request below this value up to MIN_CURRENT. Other drivers
# (RigolDP800, ManualPowerSupply) pass the requested current through unchanged.
MIN_CURRENT = 6.0


class RigolDP800:

    csv_data = {}
    with open(technician_csv, mode='r', newline='', encoding='utf-8-sig') as file:
        reader = csv.reader(file)
        for row in reader:
            if len(row) == 2:
                key, value = row
                csv_data[key.strip()] = value.strip()

    def __init__(self, resource=csv_data['Rigol_PS_ID'], timeout=5000):
        self.rm = pyvisa.ResourceManager()

        self._release_usb_device()

        try:
            self.inst = self.rm.open_resource(resource)
            self.inst.timeout = timeout
            self.resource = resource

            idn = self.inst.query("*IDN?").strip()
            print(f"✅ Power Supply Connected: {idn}")
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            raise

    def _release_usb_device(self):
        # Detaching kernel drivers is only needed on Linux (the usbtmc driver
        # holds the interface and must be released before libusb can claim it).
        # On Windows, pyvisa-py uses WinUSB/libusb directly — calling
        # is_kernel_driver_active() or dev.reset() raises Errno 13 and can
        # leave the device unavailable, so skip entirely.
        import platform
        if platform.system() == "Windows":
            return

        try:
            RIGOL_VID = 0x1AB1
            RIGOL_PID = 0x0E11

            dev = usb.core.find(idVendor=RIGOL_VID, idProduct=RIGOL_PID)

            if dev is None:
                print("⚠️ Rigol device not found via USB")
                return

            for cfg in dev:
                for intf in cfg:
                    if dev.is_kernel_driver_active(intf.bInterfaceNumber):
                        try:
                            dev.detach_kernel_driver(intf.bInterfaceNumber)
                            print(f"🔓 Detached kernel driver from interface {intf.bInterfaceNumber}")
                        except usb.core.USBError as e:
                            print(f"⚠️ Could not detach kernel driver: {e}")

            try:
                dev.reset()
                time.sleep(1)
                print("🔄 USB device reset")
            except usb.core.USBError as e:
                print(f"⚠️ Could not reset device: {e}")

        except Exception as e:
            print(f"⚠️ USB release error: {e}")



    # ---------------------------------------------------------------------
    # Core control methods
    # ---------------------------------------------------------------------
    def select_channel(self, ch):
        """Select channel 1, 2, or 3."""
        self.inst.write(f"INST:NSEL {ch}")
        time.sleep(0.05)

    def set_voltage(self, ch, voltage):
        """Set voltage for channel."""
        self.select_channel(ch)
        self.inst.write(f"SOUR:VOLT {voltage}")
        time.sleep(0.05)

    def set_current(self, ch, current):
        """Set current limit for channel."""
        self.select_channel(ch)
        self.inst.write(f"SOUR:CURR {current}")
        time.sleep(0.05)

    def output_on(self, ch):
        """Turn output ON for channel."""
        self.select_channel(ch)
        self.inst.write("OUTP ON")

    def output_off(self, ch):
        """Turn output OFF for channel."""
        self.select_channel(ch)
        self.inst.write("OUTP OFF")

    def measure(self, ch):
        """Measure voltage and current from channel."""
        self.select_channel(ch)
        v = float(self.inst.query("MEAS:VOLT?"))
        i = float(self.inst.query("MEAS:CURR?"))
        return v, i

    def set_channel(self, ch, voltage, current, on=True):
        """Convenience function to set and enable a channel."""
        self.set_voltage(ch, voltage)
        self.set_current(ch, current)
        if on:
            self.output_on(ch)
        else:
            self.output_off(ch)

    def turn_off_all(self):
        """Turn off all outputs safely."""
        for ch in (1, 2, 3):
            self.output_off(ch)

    def close(self):
        """Close VISA session."""
        self.turn_off_all()
        self.inst.close()
        self.rm.close()
        # Give libusb time to fully release the interface before next open
        time.sleep(1)
        print("🔌 Connection closed.")


class ManualPowerSupply:
    """Mock power supply that prompts user for manual operations."""

    def __init__(self):
        # No USB connection needed
        self.channel_state = {
            1: {'v': 0, 'i': 0, 'on': False},
            2: {'v': 0, 'i': 0, 'on': False},
            3: {'v': 0, 'i': 0, 'on': False}
        }
        print("[MANUAL MODE] Power supply in manual control mode")

    def set_voltage(self, ch, voltage):
        """Store voltage setting for later display."""
        self.channel_state[ch]['v'] = voltage

    def set_current(self, ch, current):
        """Store current limit for later display."""
        self.channel_state[ch]['i'] = current

    def output_on(self, ch):
        """Prompt user to configure and turn ON the channel."""
        state = self.channel_state[ch]
        print(f"\n{'='*70}")
        print(f"[MANUAL POWER CONTROL] Please configure power supply:")
        print(f"  Channel: CH{ch}")
        print(f"  Voltage: {state['v']:.1f} V")
        print(f"  Current Limit: {state['i']:.1f} A")
        print(f"  Action: Turn OUTPUT ON")
        print(f"{'='*70}")
        input("Press ENTER after you have completed this configuration >> ")
        self.channel_state[ch]['on'] = True

    def output_off(self, ch):
        """Prompt user to turn OFF the channel."""
        print(f"\n{'='*70}")
        print(f"[MANUAL POWER CONTROL] Please turn OFF CH{ch}")
        print(f"{'='*70}")
        input("Press ENTER after output is OFF >> ")
        self.channel_state[ch]['on'] = False

    def measure(self, ch):
        """Prompt user to read and input measurements from power supply."""
        print(f"\n{'='*70}")
        print(f"[MANUAL MEASUREMENT] Please read from power supply:")
        print(f"  Channel: CH{ch}")
        print(f"{'='*70}")

        while True:
            try:
                v_str = input(f"Enter measured voltage (V) for CH{ch}: ")
                v = float(v_str)
                i_str = input(f"Enter measured current (A) for CH{ch}: ")
                i = float(i_str)
                return v, i
            except ValueError:
                print("[ERROR] Invalid number. Please try again.")

    def set_channel(self, ch, voltage, current, on=True):
        """Convenience function combining set_voltage, set_current, and output control."""
        self.set_voltage(ch, voltage)
        self.set_current(ch, current)
        if on:
            self.output_on(ch)
        else:
            self.output_off(ch)

    def turn_off_all(self):
        """Prompt user to turn OFF all channels."""
        print(f"\n{'='*70}")
        print(f"[MANUAL POWER CONTROL] Please turn OFF ALL channels")
        print(f"{'='*70}")
        input("Press ENTER after all outputs are OFF >> ")
        for ch in [1, 2, 3]:
            self.channel_state[ch]['on'] = False

    def close(self):
        """Close manual power supply session."""
        print("[MANUAL MODE] Closing manual power supply session")
        self.turn_off_all()


class KeysightE3632A:
    """Driver for Keysight E3632A single-output programmable DC power supply via VISA.

    Talks to the supply through pyvisa, so any VISA address pointing at the
    instrument works: a serial resource ('ASRL3::INSTR'), a GPIB resource
    ('GPIB0::5::INSTR'), or a LAN gateway ('TCPIP0::host::INSTR').

    The E3632A has a single output, while the QC system addresses CH1 and CH2.
    This driver maps CH1 to the physical output; calls with ch=2 or ch=3 are
    treated as no-ops for set_*/output_* and measure() returns (0.0, 0.0) for
    those channels. This is appropriate when the WIB is wired to one supply only.

    For ASRL (serial) resources, the class configures the port to the E3632A's
    factory defaults: 9600 baud, 8 data bits, no parity, 2 stop bits, DTR/DSR
    handshaking. Override these via the keyword arguments if the front panel
    has been reconfigured.
    """

    # Only ch=1 maps to a real output on the E3632A.
    _ACTIVE_CHANNEL = 1

    def __init__(self, resource, timeout=5000,
                 baudrate=9600, parity='none', stop_bits=2, flow_control='dtr_dsr'):
        """Open a VISA session to the E3632A and place it in remote mode.

        Parameters
        ----------
        resource : str
            VISA resource string, e.g. 'ASRL3::INSTR' (serial),
            'GPIB0::5::INSTR', or 'TCPIP0::host::INSTR'. Reused from the
            'Rigol_PS_ID' config key.
        timeout : int
            VISA I/O timeout in milliseconds.
        baudrate, parity, stop_bits, flow_control :
            ASRL-specific settings; ignored for non-serial resources.
            parity:        'none' | 'even' | 'odd'
            flow_control:  'none' | 'xon_xoff' | 'rts_cts' | 'dtr_dsr'
            stop_bits:     1 | 1.5 | 2
        """
        self.resource = resource
        self.rm = pyvisa.ResourceManager()
        try:
            self.inst = self.rm.open_resource(resource)
            self.inst.timeout = timeout

            # Configure ASRL-specific port parameters if this is a serial resource.
            if str(resource).upper().startswith("ASRL"):
                self._configure_serial(baudrate, parity, stop_bits, flow_control)

            # E3632A returns lines terminated with CR LF; '\n' read termination
            # is sufficient (any trailing '\r' is removed by .strip()).
            self.inst.read_termination = "\n"
            self.inst.write_termination = "\n"

            # Place supply in remote mode (required to accept commands over
            # RS-232) and clear the status/error queue.
            self.inst.write("SYST:REM")
            time.sleep(0.1)
            self.inst.write("*CLS")
            time.sleep(0.1)

            # Force the 15 V / 7 A range ("P15V"). The E3632A remembers
            # whichever range was last selected across power cycles; if it
            # came up in the 30 V / 4 A range ("P30V"), any CURR request
            # above 4 A gets silently clipped, which manifests as a stuck
            # low current limit when the QC script asks for the 6 A floor.
            # Forcing P15V at init means the CURR 6 A programmed by the
            # driver is always in range.
            self.inst.write("VOLT:RANG P15V")
            time.sleep(0.2)

            idn = self.inst.query("*IDN?").strip()
            print(f"✅ Power Supply Connected: {idn}")
            self._log_state("after init")
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            try:
                self.inst.close()
            except Exception:
                pass
            try:
                self.rm.close()
            except Exception:
                pass
            raise

    # ---------------------------------------------------------------------
    # ASRL configuration helper
    # ---------------------------------------------------------------------
    def _configure_serial(self, baudrate, parity, stop_bits, flow_control):
        """Apply ASRL-specific VISA attributes to match the E3632A defaults."""
        from pyvisa import constants as _vc

        self.inst.baud_rate = baudrate
        self.inst.data_bits = 8

        parity_map = {
            'none': _vc.Parity.none,
            'even': _vc.Parity.even,
            'odd':  _vc.Parity.odd,
        }
        self.inst.parity = parity_map.get(str(parity).lower(), _vc.Parity.none)

        stop_map = {
            1:   _vc.StopBits.one,
            1.5: _vc.StopBits.one_and_a_half,
            2:   _vc.StopBits.two,
        }
        self.inst.stop_bits = stop_map.get(stop_bits, _vc.StopBits.two)

        flow_map = {
            'none':     _vc.VI_ASRL_FLOW_NONE,
            'xon_xoff': _vc.VI_ASRL_FLOW_XON_XOFF,
            'rts_cts':  _vc.VI_ASRL_FLOW_RTS_CTS,
            'dtr_dsr':  _vc.VI_ASRL_FLOW_DTR_DSR,
        }
        flow_value = flow_map.get(str(flow_control).lower(),
                                  _vc.VI_ASRL_FLOW_DTR_DSR)
        try:
            self.inst.flow_control = flow_value
        except Exception as e:
            # Some VISA backends don't expose flow_control as a property;
            # fall back to the low-level VISA attribute setter.
            print(f"⚠️ Could not set flow_control via attribute ({e}); "
                  f"trying set_visa_attribute.")
            self.inst.set_visa_attribute(_vc.VI_ATTR_ASRL_FLOW_CNTRL, flow_value)

    # ---------------------------------------------------------------------
    # Required interface methods
    # ---------------------------------------------------------------------
    def _refresh_display(self):
        """Nudge the front panel out of 'show limit' back into metering mode.

        After a VOLT or CURR write the E3632A briefly shows the new setpoint
        and will only revert to displaying the measured value once it sees
        another command that touches the meter. Issuing a measurement query
        and discarding the result reliably refreshes the display.
        """
        try:
            self._safe_query("MEAS:VOLT?")
        except Exception as e:
            print(f"⚠️ _refresh_display MEAS:VOLT? failed even after retry: {e}")

    def _log_state(self, label=""):
        """Query the PS for its programmed range and setpoints and print
        them. Useful for spotting when a CURR/VOLT write was dropped or
        silently clipped. All failures are swallowed with a diagnostic
        print so callers never break because of a debug log.
        """
        def _q(cmd):
            try:
                return self._safe_query(cmd).strip()
            except Exception as e:
                return f"?? ({e})"
        rng  = _q("VOLT:RANG?")
        setV = _q("VOLT?")
        setI = _q("CURR?")
        outp = _q("OUTP?")
        print(f"🔧 E3632A state [{label}]: range={rng} setV={setV} "
              f"setI={setI} OUTP={outp}")

    def _safe_query(self, cmd):
        """Query the PS with automatic REMOTE re-assertion + one retry.

        The E3632A drops into LOCAL mode any time an operator presses the
        front-panel Local button. Its documented behaviour is to
        auto-transition back to REMOTE whenever it next sees a bus
        command, but over RS-232 the first query after the mode change
        can time out because the PS is still in the transition when we
        try to read the response. We catch that specific case, reassert
        SYST:REM and *CLS to guarantee we're back in a known state, and
        retry the query once. If the second attempt also fails, the
        error propagates to the caller which can decide whether to
        continue with a fallback value or bubble it up.
        """
        try:
            return self.inst.query(cmd)
        except pyvisa.errors.VisaIOError as e:
            print(f"⚠️ query({cmd!r}) timed out ({e}); "
                  "reasserting SYST:REM + *CLS and retrying once")
            try:
                self.inst.write("SYST:REM")
                time.sleep(0.3)
                self.inst.write("*CLS")
                time.sleep(0.3)
            except Exception as recovery_err:
                print(f"⚠️ Recovery writes failed: {recovery_err}")
            return self.inst.query(cmd)

    def set_voltage(self, ch, voltage):
        """Set output voltage. Only ch=1 controls the E3632A; other channels are ignored."""
        if ch != self._ACTIVE_CHANNEL:
            return
        self.inst.write(f"VOLT {voltage}")
        time.sleep(0.1)
        # Read back and warn if the PS didn't accept the requested value.
        try:
            readback = float(self._safe_query("VOLT?"))
            if abs(readback - voltage) > 0.05:
                print(f"⚠️ VOLT readback mismatch: requested {voltage} V, "
                      f"PS reports {readback} V")
        except Exception as e:
            print(f"⚠️ VOLT readback failed after retry: {e}")
        self._refresh_display()

    def set_current(self, ch, current):
        """Set output current limit. Only ch=1 controls the E3632A; other channels are ignored.

        Requests below MIN_CURRENT are floored up to MIN_CURRENT.
        """
        if ch != self._ACTIVE_CHANNEL:
            return
        if current < MIN_CURRENT:
            print(f"⚠️ CH{ch}: requested {current} A < floor {MIN_CURRENT} A; using {MIN_CURRENT} A")
            current = MIN_CURRENT
        self.inst.write(f"CURR {current}")
        time.sleep(0.1)
        # Read back and warn if the PS didn't accept the requested value
        # (dropped write, out-of-range clip, or partial parse).
        try:
            readback = float(self._safe_query("CURR?"))
            if abs(readback - current) > 0.01:
                print(f"⚠️ CURR readback mismatch: requested {current} A, "
                      f"PS reports {readback} A")
        except Exception as e:
            print(f"⚠️ CURR readback failed after retry: {e}")
        self._refresh_display()

    def output_on(self, ch):
        """Turn output ON. Only ch=1 controls the E3632A; other channels are ignored."""
        if ch != self._ACTIVE_CHANNEL:
            return
        self.inst.write("OUTP ON")
        time.sleep(0.2)  # give the output relay time to engage
        # Query actual measured V/I so we (a) drain the serial response
        # buffer — some E3632A firmware wedges if OUTP ON is written and
        # nothing subsequent triggers a read — and (b) log whether the
        # PS came up in CV mode at the expected voltage or is stuck in
        # CC mode with the WIB pulling to the current limit.
        try:
            v = float(self._safe_query("MEAS:VOLT?"))
            i = float(self._safe_query("MEAS:CURR?"))
            print(f"🔌 Output ON: measured V={v:.3f} V, I={i:.3f} A")
        except Exception as e:
            print(f"⚠️ Output verification queries failed after retry: {e}")
        self._log_state("after output_on")

    def output_off(self, ch):
        """Turn output OFF. Only ch=1 controls the E3632A; other channels are ignored."""
        if ch != self._ACTIVE_CHANNEL:
            return
        self.inst.write("OUTP OFF")
        time.sleep(0.2)  # give the output relay time to release before
                         # any subsequent query hits the PS's serial port

    def set_channel(self, ch, voltage, current, on=True):
        """Convenience function to set voltage/current and toggle output."""
        self.set_voltage(ch, voltage)
        self.set_current(ch, current)
        if on:
            self.output_on(ch)
        else:
            self.output_off(ch)

    def measure(self, ch):
        """Return (voltage_V, current_A). For ch != 1 returns (0.0, 0.0).

        Uses `_safe_query` so a stray operator-triggered LOCAL/REMOTE
        transition (e.g. someone pressed the front-panel Local button
        while the QC script was mid-run) doesn't crash the QC pipeline.
        If both attempts inside `_safe_query` fail, we log the error and
        return (0.0, 0.0) so the caller can keep going with a sentinel
        value rather than aborting the QC campaign.
        """
        if ch != self._ACTIVE_CHANNEL:
            return 0.0, 0.0
        try:
            v = float(self._safe_query("MEAS:VOLT?"))
            i = float(self._safe_query("MEAS:CURR?"))
        except (pyvisa.errors.VisaIOError, ValueError) as e:
            print(f"⚠️ measure() failed even after REMOTE retry on CH{ch}: {e}")
            print("   Returning (0.0, 0.0) so the QC script can continue.")
            return 0.0, 0.0
        return v, i

    def turn_off_all(self):
        """Turn off the output channel."""
        self.output_off(self._ACTIVE_CHANNEL)

    def close(self):
        """Disable output, return supply to local mode, and close the VISA session."""
        try:
            self.turn_off_all()
            self.inst.write("SYST:LOC")
        except Exception as e:
            print(f"⚠️ Error during close: {e}")
        finally:
            try:
                self.inst.close()
            except Exception:
                pass
            try:
                self.rm.close()
            except Exception:
                pass
            time.sleep(0.5)
            print("🔌 Connection closed.")


class PowerSupplyController:
    """
    Wrapper that routes to either USB or Manual power supply
    based on configuration in init_setup.csv.
    """

    def __init__(self, email_info=None):
        # Read configuration
        ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
        technician_csv = os.path.join(ROOT_DIR, "../init_setup.csv")

        csv_data = {}
        with open(technician_csv, mode='r', newline='', encoding='utf-8-sig') as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 2:
                    key, value = row
                    csv_data[key.strip()] = value.strip()

        # Determine mode (default to USB for backward compatibility)
        mode = csv_data.get('PS_Control_Mode', 'USB').upper()

        if mode == 'MANUAL':
            print("[CONFIG] Power supply mode: MANUAL")
            self._psu = ManualPowerSupply()
        elif mode == 'SERIAL':
            print("[CONFIG] Power supply mode: SERIAL (Keysight E3632A)")
            resource = csv_data.get('Rigol_PS_ID', '')
            self._psu = self._connect_keysight_with_retry(resource, email_info)
        else:
            print("[CONFIG] Power supply mode: USB")
            resource = csv_data.get('Rigol_PS_ID', '')
            self._psu = self._connect_with_retry(resource, email_info)

        self._mode = mode

    def _connect_with_retry(self, resource, email_info, max_attempts=5, delay=10):
        """Try to connect to RigolDP800, retry up to max_attempts times."""
        for attempt in range(1, max_attempts + 1):
            try:
                psu = RigolDP800(resource=resource)
                return psu
            except Exception as e:
                print(f"  PSU connection attempt {attempt}/{max_attempts} failed: {e}")
                if attempt < max_attempts:
                    print(f"  Retrying in {delay} s...")
                    time.sleep(delay)

        # All attempts failed
        print(f"\n❌ Power supply connection failed after {max_attempts} attempts.")

        # Send email notification
        if email_info:
            try:
                import sys, os
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                import send_email as _send_email
                _send_email.send_email(
                    email_info['sender'],
                    email_info['password'],
                    email_info['receiver'],
                    f"PSU Connection FAILED - {email_info.get('test_site', 'CTS')}",
                    f"Rigol DP800 connection failed after {max_attempts} auto-retry attempts.\n"
                    f"Resource: {resource}\nManual intervention required."
                )
                print("📧 Failure notification email sent.")
            except Exception as mail_err:
                print(f"⚠️  Failed to send email: {mail_err}")

        # Prompt tester
        while True:
            yorn = input("Switch to MANUAL power supply mode? (y/n): ").strip().lower()
            if yorn == 'y':
                print("[CONFIG] Switching to MANUAL power supply mode.")
                return ManualPowerSupply()
            elif yorn == 'n':
                raise RuntimeError("Power supply unavailable and manual mode declined.")

    def _connect_keysight_with_retry(self, resource, email_info, max_attempts=5, delay=10):
        """Try to connect to KeysightE3632A, retry up to max_attempts times."""
        for attempt in range(1, max_attempts + 1):
            try:
                psu = KeysightE3632A(resource=resource)
                return psu
            except Exception as e:
                print(f"  PSU connection attempt {attempt}/{max_attempts} failed: {e}")
                if attempt < max_attempts:
                    print(f"  Retrying in {delay} s...")
                    time.sleep(delay)

        # All attempts failed
        print(f"\n❌ Power supply connection failed after {max_attempts} attempts.")

        # Send email notification
        if email_info:
            try:
                import sys, os
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                import send_email as _send_email
                _send_email.send_email(
                    email_info['sender'],
                    email_info['password'],
                    email_info['receiver'],
                    f"PSU Connection FAILED - {email_info.get('test_site', 'CTS')}",
                    f"Keysight E3632A connection failed after {max_attempts} auto-retry attempts.\n"
                    f"Resource: {resource}\nManual intervention required."
                )
                print("📧 Failure notification email sent.")
            except Exception as mail_err:
                print(f"⚠️  Failed to send email: {mail_err}")

        # Prompt tester
        while True:
            yorn = input("Switch to MANUAL power supply mode? (y/n): ").strip().lower()
            if yorn == 'y':
                print("[CONFIG] Switching to MANUAL power supply mode.")
                return ManualPowerSupply()
            elif yorn == 'n':
                raise RuntimeError("Power supply unavailable and manual mode declined.")

    # Delegate all methods to underlying implementation
    def set_voltage(self, ch, voltage):
        """Set voltage for channel."""
        return self._psu.set_voltage(ch, voltage)

    def set_current(self, ch, current):
        """Set current limit for channel."""
        return self._psu.set_current(ch, current)

    def output_on(self, ch):
        """Turn output ON for channel."""
        return self._psu.output_on(ch)

    def output_off(self, ch):
        """Turn output OFF for channel."""
        return self._psu.output_off(ch)

    def measure(self, ch):
        """Measure voltage and current from channel."""
        return self._psu.measure(ch)

    def set_channel(self, ch, voltage, current, on=True):
        """Convenience function to set and enable a channel."""
        return self._psu.set_channel(ch, voltage, current, on)

    def turn_off_all(self):
        """Turn off all outputs safely."""
        return self._psu.turn_off_all()

    def close(self):
        """Close power supply session."""
        return self._psu.close()


# ---------------------------------------------------------------------
# Example usage (test block)
# ---------------------------------------------------------------------
if __name__ == "__main__":
    psu = RigolDP800()

    print("\n⚙️ Configuring channels...")
    psu.set_channel(1, 12.0, 3.0, on=True)
    psu.set_channel(2, 12.0, 3.0, on=True)
    psu.set_channel(3, 5.0, 1.0, on=False)

    time.sleep(15)
    total_i = 0.0
    print("\n📏 Measurements:")
    for ch in (1, 2):
        v, i = psu.measure(ch)
        print(f"CH{ch}: {v:.3f} V, {i:.3f} A")
        total_i += i
    print(f"Total current: {total_i:.3f} A")
    psu.turn_off_all()

    while True:
        total_i = 0
        for ch in (1, 2):
            v, i = psu.measure(ch)
            print(f"CH{ch}: {v:.3f} V, {i:.3f} A")
            total_i += i  # 累加电流
        print(f"Total current: {total_i:.3f} A")
        psu.turn_off_all()
        if total_i < 0.2:
            break
        else:
            print('power off again')
            time.sleep(0.5)
    psu.close()
