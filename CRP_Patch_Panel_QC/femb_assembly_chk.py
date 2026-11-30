import time
from wib_cfgs import WIB_CFGS
import sys
import pickle
import datetime
import components.assembly_parameter as paras
import components.assembly_log as log
import components.assembly_function as a_func
import components.assembly_report as a_repo
import components.assembly_CSV_report as a_CSV

# Simplified Patch Panel assembly check: report/test only covers
#   1. Power Measurement
#   2. Pulse Response (single-ended)
#   3. Monitor Path
# (no RMS/noise, register check, DIFF pulse, or LDO power-rail sections)

LAr_Dalay = 3.5

t1 = time.time()
if len(sys.argv) < 2:
    print('Please specify at least one Patch_Panel slot # to test')
    print('e.g. python3 femb_assembly_chk.py 0')
    exit()

if 'save' in sys.argv:
    save = True
    for i in range(len(sys.argv)):
        if sys.argv[i] == 'save':
            pos = i
            break
    sample_N = int(sys.argv[pos+1])
    sys.argv.remove('save')
    fembs = [int(a) for a in sys.argv[1:pos]]
else:
    save = False
    sample_N = 1
    fembs = [int(a) for a in sys.argv[1:]]

if 'OW' in sys.argv:
    NewWIB = False
else:
    NewWIB = True

env = ""
if save:
    logs = {}
    tester = input("please input your name:  ")
    logs['Operator'] = tester

    env_cs = input("Test is performed at cold(LN2) (Y/N)? : ")
    if ("Y" in env_cs) or ("y" in env_cs):
        env = "LN"
        logs['env'] = "Cold"
    else:
        env = "RT"
        logs['env'] = "Warm"

    ToyTPC_en = input("ToyTPC at FE inputs (Y/N) : ")
    if ("Y" in ToyTPC_en) or ("y" in ToyTPC_en):
        toytpc = "PCB_Based"
    else:
        toytpc = "No"
    logs['Toy_TPC'] = toytpc

    note = input("A short note (<200 letters):")
    logs['Note'] = note

    # CTS_Patch_Panel_top.py's Phase 1 QR scan reliably fills the 'comment'
    # field as 'PatchPanel_SN=<value>,HWDB_QR=<value>' and pipes it in here
    # as the answer to the note prompt above. Parse it out and use the SN
    # as the definitive Patch Panel SN for this report -- a mistyped/
    # placeholder answer at the interactive ID prompt below (e.g. during
    # manual bench debugging) can then no longer mislabel the report's
    # name/title. HWDB QR ID is recorded in the report's input info table.
    parsed_sn = None
    parsed_hwdb = None
    for _part in note.split(','):
        if '=' in _part:
            _key, _value = _part.split('=', 1)
            _key = _key.strip()
            _value = _value.strip()
            if _key == 'PatchPanel_SN' and _value:
                parsed_sn = _value
            elif _key == 'HWDB_QR' and _value:
                parsed_hwdb = _value
    logs['HWDB QR ID'] = parsed_hwdb if parsed_hwdb else ''

    fembName = {}
    fembNo = {}
    for i in fembs:
        typed_id = input("Patch_Panel{}ID:".format(i)).strip()
        fembName['slot{}'.format(i)] = parsed_sn if parsed_sn else typed_id
        fembNo['slot{}'.format(i)] = fembName['slot{}'.format(i)]
    logs['Patch_Panel ID'] = fembName
    logs['Date UTC'] = datetime.datetime.now().strftime("%m_%d_%Y_%H_%M_%S")

    datadir = a_func.Create_data_folders(fembName, env, toytpc)
    fp = datadir + "logs_env.bin"
    with open(fp, 'wb') as fn:
        pickle.dump(logs, fn)

outfile = open(datadir+"chk_logs.txt", "w")
t1 = time.time()

log.report_log01["ITEM"] = "01 Initial Information"
log.report_log01["Detail"] = logs


chk = WIB_CFGS()
chk.wib_fw()

print("Power off Patch_Panel to initial the test")
chk.femb_powering([])

chk.fembs_vol_set(vfe=3.0, vcd=3.0, vadc=3.5)
print("Power on Patch_Panel")
chk.femb_power_com_on(fembs)
time.sleep(0.5)

chk.femb_cd_rst()
for i in range(8):
    chk.adcs_paras[i][8] = 1
for femb_id in fembs:
    chk.femb_cfg(femb_id, False)

datareport = a_func.Create_report_folders(fembs, fembName, env, toytpc, datadir)

# ============================================================================
# 1. Power Measurement
#    Also acts as the safety gate: a Patch_Panel drawing current far outside
#    the safe range is powered off and dropped before any further step.
# ============================================================================
print("Take Power Measurement")
log.report_log02["ITEM"] = "1. Power Measurement"
pwr_meas = chk.get_sensors()

fembs_remove = []
for ifemb in fembs:
    bias_i = round(pwr_meas['FEMB%d_BIAS_I' % ifemb], 3)
    fe_i   = round(pwr_meas['FEMB%d_DC2DC0_I' % ifemb], 3)
    cd_i   = round(pwr_meas['FEMB%d_DC2DC1_I' % ifemb], 3)

    hasERROR = False
    if abs(bias_i) > paras.bias_i_low:
        print("ERROR: Patch_Panel{} BIAS current |{}| out of range".format(ifemb, bias_i))
        hasERROR = True
    if fe_i < paras.fe_i_low:
        print("ERROR: Patch_Panel{} LArASIC current {} out of range".format(ifemb, fe_i))
        hasERROR = True
    if cd_i > paras.cd_i_high:
        print("ERROR: Patch_Panel{} COLDATA current {} out of range".format(ifemb, cd_i))
        hasERROR = True

    if hasERROR:
        print("Patch_Panel ID {} failed power safety check, powering off and skipping".format(fembNo['slot%d' % ifemb]))
        fembs_remove.append(ifemb)
        fembNo.pop('slot%d' % ifemb)
        chk.femb_powering_single(ifemb, 'off')
    else:
        print("Patch_Panel ID {} Pass power safety check".format(fembNo['slot%d' % ifemb]))

for ifemb in fembs_remove:
    fembs.remove(ifemb)

if len(fembs) == 0:
    print("All Patch_Panel units failed power safety check, exit anyway")
    exit()

for ifemb in range(len(fembs)):
    femb_id = "Patch_Panel ID {}".format(fembNo['slot%d' % fembs[ifemb]])
    a_func.power_ana(fembs, ifemb, femb_id, pwr_meas, env)
    pwr1 = dict(log.tmp_log)
    check1 = dict(log.check_log)
    log.report_log02.update(pwr1)
    log.report_log021.update(check1)

    coldata_SN_CD0 = chk.dat_coldata_efuse_rd(femb_id=fembs[ifemb], cd_id="CD1", efuseid=1)
    coldata_SN_CD1 = chk.dat_coldata_efuse_rd(femb_id=fembs[ifemb], cd_id="CD2", efuseid=2)
    log.report_log00[femb_id]["COLDATA_SN_CD0"] = coldata_SN_CD0
    log.report_log00[femb_id]["COLDATA_SN_CD1"] = coldata_SN_CD1

if save:
    fp = datadir + "PWR_{}_{}_{}_0x{:02x}.bin".format("200mVBL", "14_0mVfC", "2_0us", 0x00)
    with open(fp, 'wb') as fn:
        pickle.dump([pwr_meas, fembs], fn)

chk.wib_femb_link_en(fembs)

# ============================================================================
# 2. Pulse Response (single-ended, 900mV baseline, 14mV/fC, 2us peaking time)
# ============================================================================
print("Take Pulse Response data")
fname = "Raw_SE_{}_{}_{}_0x{:02x}.bin".format("900mVBL", "14_0mVfC", "2_0us", 0x10)
snc = 0
sg0 = 0; sg1 = 0
st0 = 1; st1 = 1
log.report_log07["ITEM"] = "2. Pulse Response [900mV 14mV/fC 2us]"
chk.femb_cd_rst()
for i in range(8):
    chk.adcs_paras[i][8] = 1
for femb_id in fembs:
    chk.set_fe_board(sts=1, snc=snc, sg0=sg0, sg1=sg1, st0=st0, st1=st1, swdac=1, dac=0x10)
    chk.femb_cfg(femb_id, 1)
time.sleep(LAr_Dalay)
chk.data_align(fembs)
pls_rawdata = chk.spybuf_trig(fembs=fembs, num_samples=sample_N, trig_cmd=0)

if save:
    fp = datadir + fname
    with open(fp, 'wb') as fn:
        pickle.dump([pls_rawdata, fembs], fn)

a_func.se_pulse_ana(pls_rawdata, fembs, fembNo, datareport, fname)

# ============================================================================
# 3. Monitor Path
# ============================================================================
print("Take Monitor Path data")
log.report_log11["ITEM"] = "3. Monitor Path"
mon_refs, mon_temps, mon_adcs = a_func.monitoring_path(fembs, snc, sg0, sg1, datadir, save)
# mon_path_ana() picks its pass/fail reference voltages based on `env`
# ('LN' vs 'RT'). In this Patch Panel CTS setup only the patch panel/cables
# sit in LN2 -- the FEMB itself stays at room temperature even during the
# "Cold QC" run -- so Monitor Path should always be judged against the
# warm/RT reference set, regardless of which env the operator selected for
# this test (used elsewhere for logging/folder naming only).
a_func.mon_path_ana(fembs, mon_refs, mon_temps, mon_adcs, datareport, fembNo, 'RT', NewWIB)

# ============================================================================
# Final report
# ============================================================================
a_repo.simple_report(datareport, fembs, fembNo)
a_CSV.simple_CSV(datareport, fembs, fembNo)

t2 = time.time()
print('Time Consumption: {} s'.format(round(t2 - t1, 2)))

print("Turning off Patch_Panel")
chk.femb_powering([])
print("\n\n\n\n\n\n")
