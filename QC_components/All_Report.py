import os
import re
import pickle
from colorama import Fore, Style, init
import QC_components.qc_log as log
import subprocess
import matplotlib.pyplot as plt
from tabulate import tabulate
import QC_components.report_style as rs

def dict_to_markdown_table(dictionary, KEY = "KEY", VALUE = "RECORD"):
    # 获取字典的键和值
    keys = list(dictionary.keys())
    values = list(dictionary.values())

    if VALUE == "PWRVALUE":
        # 构建表格头部
        table = "| {} | {} |\n| --- | --- | --- | --- | --- |\n".format(KEY, " | | | ")
        for key, value in zip(keys, values):
            table += f"| {key} | {value} |\n"
    elif VALUE == "RMS":
        # 构建表格头部
        table = "| | {} |\n| --- | --- | --- | --- | --- | --- | --- | --- |\n".format(" | | | | | |")
        for key, value in zip(keys, values):
            table += f"| {key} | {value} |\n"
    elif VALUE == "ADC_MON":
        table = "| Voltage Type| Chip 0 | Chip 1 | Chip 2 | Chip 3 | Chip 4 | Chip 5 | Chip 6 | Chip 7 |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        for key, value in zip(keys, values):
            table += f"| {key} | {value} |\n"
    elif VALUE == "Horizontal":
        table = '|' + '|'.join(dictionary.keys()) + '|' + '\n'
        table += '|' + '|'.join(['---' for _ in dictionary.keys()]) + '|' + '\n'
        table += '|' + '|'.join(str(dictionary[key]).strip() for key in dictionary.keys()) + '|' + '\n'
    elif VALUE == "Rail":
        table = "| {} | {} |\n| --- | --- |\n".format(KEY, VALUE)
        for key, value in zip(keys, values):
            table += f"| {key} | {value} |\n"
    elif VALUE == "Pulse":
        table = "| {} | {} |\n| --- | --- |\n".format(KEY, 'VALUE')
        for key, value in zip(keys, values):
            table += f"| {key} | {value} |\n"
    else:
        table = "| {} | {} |\n| --- | --- |\n".format(KEY, VALUE)
        for key, value in zip(keys, values):
            table += f"| {key} | {value} |\n"

    return table


def write_issue_list(file, issue_list, title="Fail Detail", img_dir=None, img_fname=None):
    if not issue_list:
        return
    file.write('\n**{}:**\n\n'.format(title))
    for issue in issue_list:
        file.write('- ' + str(issue).strip() + '\n')
    file.write('\n')

    if img_dir and img_fname:
        #   pull the failing channel numbers (every issue string starts with
        #   "ch <n> ...") and embed each channel's standalone debug plot
        #   (QC_tools.GetGain saves these as fail_gain_ch<n>_<img_fname>.png)
        seen = set()
        for issue in issue_list:
            m = re.match(r'^ch (\d+)\b', str(issue).strip())
            if not m:
                continue
            ch = int(m.group(1))
            if ch in seen:
                continue
            seen.add(ch)
            file.write('<img src="./{}/fail_gain_ch{}_{}.png" alt="picture" height="230">\n\n'.format(
                img_dir, ch, img_fname))



def section_report(datareport, fembs, fembNo, fembsName):
    global fpmd
    print("\n\n\n")
    print("==================================================================================")
    print("+++++++               GENERAL REPORT for FEMB BOARDS TESTING               +++++++")
    print("+++++++                                                                    +++++++")
    print("==================================================================================")
    print("\n")
    print(log.report_log01["ITEM"])
    for key, value in log.report_log01["Detail"].items():
        print(f"{key}: {value}")

    print('\n')

    all_true = {}
    PH = 250
    for ifemb in fembs:
        femb_id = "FEMB ID {}".format(fembNo['femb%d' % ifemb])
###======================== Whole judgement =============================
#   item 01 Power Consumption
        check_list = []
        check_status01 = True
        check_status02 = True
        check_status03 = True
        check_status04 = True
        check_status05 = True
        check_status06 = True
        check_status07 = True
        check_status08 = True
        check_status09 = True
        check_status10 = True
        check_status11 = True
        check_status12 = True
        check_status13 = True
        check_status14 = True
        check_status15 = True
        check_status16 = True
        check_status17 = True
        Status = 'P'
        if 1 in log.test_label:
            dict_list01 = [log.check_log01_11[femb_id], log.check_log01_12[femb_id], log.check_log01_13[femb_id], log.check_log01_21[femb_id], log.check_log01_22[femb_id], log.check_log01_23[femb_id], log.check_log01_31[femb_id], log.check_log01_32[femb_id], log.check_log01_33[femb_id]]

            check_list01 = []
            for dict_i in dict_list01:
                if dict_i['Result'] == False:
                    check_status01 = False
                    Status = 'F'
            check_list.append(check_status01)
        if 2 in log.test_label:
            # dict_list01 = [log.check_log01_11[femb_id], log.check_log01_12[femb_id], log.check_log01_13[femb_id], log.check_log01_21[femb_id], log.check_log01_22[femb_id], log.check_log01_23[femb_id], log.check_log01_31[femb_id], log.check_log01_32[femb_id], log.check_log01_33[femb_id]]

            check_list02 = []
            check_status02 = True
            check_list.append(check_status02)

        if 3 in log.test_label:
            dict_list03 = [log.check_log03_01[femb_id], log.check_log03_02[femb_id], log.check_log03_03[femb_id], log.check_log03_04[femb_id]]

            check_list03 = []
            for dict_i in dict_list03:
                if dict_i['Result'] == False:
                    check_status03 = False
                    Status = 'F'
            check_list.append(check_status03)

        if 4 in log.test_label:
            dict_list04 = [log.check_log04_01[femb_id]]

            check_list04 = []
            for dict_i in dict_list04:
                if dict_i['Result'] == False:
                    check_status04 = False
                    Status = 'F'
            check_list.append(check_status04)

        if 5 in log.test_label:
            print(log.report_log0500[ifemb]['Result'])
            print(log.report_log0500[ifemb]['Result'])
            print(log.report_log0500[ifemb]['Result'])
            print(log.report_log0500[ifemb]['Result'])
            if log.report_log0500[ifemb]['Result'] == False:
                print(log.report_log0500[ifemb]['Result'])
                check_status05 = False
                Status = 'F'
            check_list.append(check_status05)

        if 6 in log.test_label:
            dict_list06 = [log.check_log0601[femb_id], log.check_log0602[femb_id], log.check_log0603[femb_id], log.check_log0604[femb_id]]#, log.check_log0605[femb_id]]
            for dict_i in dict_list06:
                if dict_i['Result'] == False:
                    check_status06 = False
                    Status = 'F'
            check_list.append(check_status06)

        if 7 in log.test_label:
            dict_list07 = [log.check_log0701[femb_id]]#, log.check_log0702[femb_id]]

            check_list07 = []
            for dict_i in dict_list07:
                if dict_i['Result'] == False:
                    check_status07 = False
                    Status = 'F'
                    # check_list07.append(str(dict_i['Label']) + "\n")
                    check_list07.append(str(dict_i['Issue List']) + "\n")
            check_list.append(check_status07)

        if 8 in log.test_label:
            dict_list08 = [log.check_log0801[femb_id]]

            check_list08 = []
            for dict_i in dict_list08:
                if dict_i['Result'] == False:
                    check_status08 = False
                    Status = 'F'
                    print(log.check_log0801[femb_id])
                    # check_list07.append(str(dict_i['Label']) + "\n")
                    check_list08.append(str(dict_i['Issue List']) + "\n")
            check_list.append(check_status08)

        if 9 in log.test_label:
            dict_list09 = [log.check_log0901[femb_id]]

            check_list09 = []
            for dict_i in dict_list09:
                if dict_i['Result'] == False:
                    check_status09 = False
                    Status = 'F'
                    # check_list07.append(str(dict_i['Label']) + "\n")
                    check_list09.append(str(dict_i['Issue List']) + "\n")
            check_list.append(check_status09)

        if 10 in log.test_label:
            dict_list10 = [log.check_log1001[femb_id]]

            check_list10 = []
            for dict_i in dict_list10:
                if dict_i['Result'] == False:
                    check_status10 = False
                    Status = 'F'
                    # check_list07.append(str(dict_i['Label']) + "\n")
                    # check_list10.append(str(dict_i['Issue List']) + "\n")
            check_list.append(check_status10)


        if 11 in log.test_label:
            dict_list11 = [log.check_log1101[femb_id]]

            check_list11 = []
            for dict_i in dict_list11:
                if dict_i['Result'] == False:
                    check_status11 = False
                    Status = 'F'
                    # check_list07.append(str(dict_i['Label']) + "\n")
                    # check_list11.append(str(dict_i['Issue List']) + "\n")
            check_list.append(check_status11)

        if 12 in log.test_label:
            dict_list12 = [log.check_log1201[femb_id]]

            check_list12 = []
            for dict_i in dict_list12:
                if dict_i['Result'] == False:
                    check_status12 = False
                    Status = 'F'
                    # check_list07.append(str(dict_i['Label']) + "\n")
                    # check_list12.append(str(dict_i['Issue List']) + "\n")
            check_list.append(check_status12)

        if 13 in log.test_label:
            dict_list13 = [log.check_log1301[femb_id]]

            check_list13 = []
            for dict_i in dict_list13:
                if dict_i['Result'] == False:
                    check_status13 = False
                    Status = 'F'
                    # check_list07.append(str(dict_i['Label']) + "\n")
                    # check_list13.append(str(dict_i['Issue List']) + "\n")
            check_list.append(check_status13)

        if 14 in log.test_label:
            dict_list14 = [log.check_log1401[femb_id]]

            check_list14 = []
            for dict_i in dict_list14:
                if dict_i['Result'] == False:
                    check_status14 = False
                    Status = 'F'
            check_list.append(check_status14)

        if 15 in log.test_label:
            dict_list15 = [log.check_log1501[femb_id], log.check_log1502[femb_id], log.check_log1503[femb_id]]

            for dict_i in dict_list15:
                if dict_i['Result'] == False:
                    check_status15 = False
                    Status = 'F'
            check_list.append(check_status15)

        if 16 in log.test_label:
            dict_list16 = [log.check_log1601[femb_id]]
            for dict_i in dict_list16:
                if dict_i['Result'] == False:
                    check_status16 = False
                    Status = 'F'
            check_list.append(check_status16)

        if 17 in log.test_label:
            if log.check_log1701[femb_id].get('Result', True) == False:
                check_status17 = False
                Status = 'F'
            check_list.append(check_status17)

        all_true = all(value for value in check_list)
        if all_true:
            summary = '<span style="color: green;">' + " FEMB # {}\t      PASS\t    ALL Quality Control".format(fembsName['femb%d' % ifemb]) + '</span>'  + '\n'
        else:
            summary = '<span style="color: red;">' + " FEMB # {}\t      Fail\t    ALL Quality Control".format(fembsName['femb%d' % ifemb]) + '</span>'  + '\n'
###======================================================================

#   Start Markdown

        print(Status)
        if Status == 'P':
            print("\033[32m" + "The FEMB {} PASS the ITEM {} QC test".format(fembsName['femb%d' % ifemb], *log.test_label) + "\033[0m")
        else:
            print("\033[31m" + "The FEMB {} fail the ITEM {} QC test".format(fembsName['femb%d' % ifemb], *log.test_label) + "\033[0m")
        print('\n')
        fpmd = datareport[ifemb] + 'report_FEMB_{}_t{}_{}_S{}.md'.format(fembNo['femb%d' % ifemb], *log.test_label, Status, ifemb)
        print(datareport[ifemb])
        with open(fpmd, 'w', encoding = "utf-8") as file:
            # status of every chapter in this report (True / False)
            _loc = locals()
            statuses = {n: _loc['check_status%02d' % n] for n in sorted(set(log.test_label))}
            if len(statuses) == 1:
                title = 'Item {} {}'.format(list(statuses)[0], rs.ITEM_TITLES.get(list(statuses)[0], ''))
            else:
                title = 'Quality Control'
            file.write(rs.report_header(title, fembsName['femb%d' % ifemb], ifemb, log.report_log00, all_true))
            file.write(rs.item_summary_table([(n, st, '#item%d' % n, '') for n, st in statuses.items()]))

            if 1 in log.test_label:
                file.write('<img src="./PWR_Meas/Power_Total.png" alt="picture" height="250">' + "\n\n")  # width="200"
            if 6 in log.test_label:
                file.write('<img src="./{}/SE_Gain.png" alt="picture" height="250">'.format(log.item062) + "\n\n")  # width="200"
                file.write('<img src="./{}/SE_ENC.png" alt="picture" height="250">'.format(log.item062) + "\n\n")  # width="200"
            # if 11 in log.test_label:
            #     file.write('<img src="./{}/mon_LArASIC_DAC_25mVfC.png" alt="picture" height="250">'.format(log.item11) + "\n\n")  # width="200"

            file.write('\n---\n\n')
##  Detail Pages ================================================

# 01        Print <Power Consumption>
            if 1 in log.test_label:
                if check_status01:
                    Head01 = rs.chapter_heading(1, check_status01)
                else:
                    Head01 = rs.chapter_heading(1, check_status01)
                file.write(Head01 + '\n')
                file.write('### 1.1 Power Measurement'  + '\n')
                info = dict_to_markdown_table(log.report_log01_11[femb_id], KEY = "SE OFF [SDF = 0; SDD = 0]", VALUE="PWRVALUE")
                file.write(info + '\n')

                info = dict_to_markdown_table(log.report_log01_21[femb_id], KEY = "SE ON [SDF = 1; SDD = 0]", VALUE="PWRVALUE")
                file.write(info + '\n')

                info = dict_to_markdown_table(log.report_log01_31[femb_id], KEY = "DIFF [SDF = 0; SDD = 1]", VALUE="PWRVALUE")
                file.write(info + '\n')

                file.write('### 1.2 LDO Measurement / mV' + '\n')
                file.write('<div style = "display: flex; justify-content: space-between;">'+'\n\n')
                info = dict_to_markdown_table(log.report_log01_13[femb_id], KEY="SE OFF [SDF = 0; SDD = 0]", VALUE = "Rail")
                file.write(info + '\n\n')
                info = dict_to_markdown_table(log.report_log01_23[femb_id], KEY="SE ON [SDF = 1; SDD = 0]", VALUE = "Rail")
                file.write(info + '\n\n')
                info = dict_to_markdown_table(log.report_log01_33[femb_id], KEY="DIFF [SDF = 0; SDD = 1]", VALUE="Rail")
                file.write(info + '\n\n')
                file.write('</div>' + '\n\n')

                file.write('### 1.3 Initial Pulse Response' + '\n')
                file.write('<div style = "display: flex; justify-content: space-between;">' + '\n\n')
                info = dict_to_markdown_table(log.report_log01_12[femb_id], KEY="SE OFF [SDF = 0; SDD = 0]", VALUE = "Pulse")
                file.write(info + '\n\n')
                info = dict_to_markdown_table(log.report_log01_22[femb_id], KEY="SE ON [SDF = 1; SDD = 0]", VALUE = "Pulse")
                file.write(info + '\n\n')
                info = dict_to_markdown_table(log.report_log01_32[femb_id], KEY="DIFF [SDF = 0; SDD = 1]", VALUE = "Pulse")
                file.write(info + '\n\n')
                file.write('</div>' + '\n\n')
                file.write('<details>'+ '\n\n')
                file.write('<img src="./PWR_Meas/pulse_PWR_SE_OFF_200mVBL_14_0mVfC_2_0us.png" alt="picture" height="200">' + "\n") #width="200"
                file.write('<img src="./PWR_Meas/pulse_PWR_SE_ON_200mVBL_14_0mVfC_2_0us.png" alt="picture" height="200">' + "\n") #width="200"
                file.write('<img src="./PWR_Meas/pulse_PWR_DIFF_200mVBL_14_0mVfC_2_0us.png" alt="picture" height="200">' + "\n") #width="200"
                file.write('</details>'+ '\n\n')

            if 2 in log.test_label:
                if check_status02:
                    Head02 = rs.chapter_heading(2, check_status02)
                else:
                    Head02 = rs.chapter_heading(2, check_status02)
                file.write(Head02 + '\n')
                file.write('### 2.01 cycle0_SE DAC = 0' + '\n')
                file.write('### 1.1 Power Measurement' + '\n')
                info = dict_to_markdown_table(log.tmp_log02_01[femb_id], KEY="SE OFF [SDF = 0; SDD = 0]", VALUE="PWRVALUE")
                file.write(info + '\n')
                file.write("![ped](./PWR_Cycle/Pulse_PWR_cycle0_SE_200mVBL_14_0mVfC_2_0us_0x20_pulse.png)" + "\n\n")
                file.write('### 2.02 cycle1_SE DAC = 0' + '\n')
                file.write('### 1.2 Power Measurement' + '\n')
                info = dict_to_markdown_table(log.tmp_log02_02[femb_id], KEY="SE OFF [SDF = 0; SDD = 0]", VALUE="PWRVALUE")
                file.write(info + '\n')
                file.write("![ped](./PWR_Cycle/Pulse_PWR_cycle1_SE_200mVBL_14_0mVfC_2_0us_0x20_pulse.png)" + "\n\n")
                file.write('### 2.03 cycle2_SE DAC = 0' + '\n')
                file.write('### 1.3 Power Measurement' + '\n')
                info = dict_to_markdown_table(log.tmp_log02_03[femb_id], KEY="SE OFF [SDF = 0; SDD = 0]", VALUE="PWRVALUE")
                file.write(info + '\n')
                file.write("![ped](./PWR_Cycle/Pulse_PWR_cycle2_SE_200mVBL_14_0mVfC_2_0us_0x20_pulse.png)" + "\n\n")
                file.write('### 2.04 SE_SDF' + '\n')
                file.write('### 1.3 Power Measurement' + '\n')
                info = dict_to_markdown_table(log.tmp_log02_04[femb_id], KEY="SE ON [SDF = 1; SDD = 0]", VALUE="PWRVALUE")
                file.write(info + '\n')
                file.write("![ped](./PWR_Cycle/pulse_PWR_SE_SDF_200mVBL_14_0mVfC_2_0us.png)" + "\n\n")
                file.write('### 2.05 DIFF' + '\n')
                file.write('### 1.3 Power Measurement' + '\n')
                info = dict_to_markdown_table(log.tmp_log02_05[femb_id], KEY="DIFF [SDF = 0; SDD = 1]", VALUE="PWRVALUE")
                file.write(info + '\n')
                file.write("![ped](./PWR_Cycle/pulse_PWR_DIFF_200mVBL_14_0mVfC_2_0us.png)" + "\n\n")
# 03
            if 3 in log.test_label:
                if check_status03:
                    Head03 = rs.chapter_heading(3, check_status03)
                else:
                    Head03 = rs.chapter_heading(3, check_status03)
                file.write(Head03 + '\n')
                file.write("![ped](./Leakage_Current/LC_pulse.png)" + "\n\n")

                log.check_log03_table_01[femb_id]['title'] = " | FE Leakage <bar> Current | 100 pA | 500 pA | 1 nA | 5 nA | \n"
                log.check_log03_table_01[femb_id]['table line'] = " | --- | --- | --- | --- | --- | \n"
                log.check_log03_table_01[femb_id]['ppk_mean'] = " | Amplitude Mean | {} | {} | {} | {} | \n".format(log.report_log03_02[femb_id]["ppk_mean"], log.report_log03_01[femb_id]["ppk_mean"], log.report_log03_04[femb_id]["ppk_mean"], log.report_log03_03[femb_id]["ppk_mean"])
                # log.check_log03_table_01[femb_id]['ppk_err'] = " | PPK Std | {} | {} | {} | {} | \n".format(log.report_log03_02[femb_id]["LC_SE_200mVBL_14_0mVfC_2_0us_0x20_100pA_ppk_err0"], log.report_log03_01[femb_id]["LC_SE_200mVBL_14_0mVfC_2_0us_0x20_500pA_ppk_err0"], log.report_log03_04[femb_id]["LC_SE_200mVBL_14_0mVfC_2_0us_0x20_1nA_ppk_err0"], log.report_log03_03[femb_id]["LC_SE_200mVBL_14_0mVfC_2_0us_0x20_5nA_ppk_err0"])
                log.check_log03_table_01[femb_id]['npk_mean'] = " | Pedestal Mean | {} | {} | {} | {} | \n".format(log.report_log03_02[femb_id]["bbl_mean"], log.report_log03_01[femb_id]["bbl_mean"], log.report_log03_04[femb_id]["bbl_mean"], log.report_log03_03[femb_id]["bbl_mean"])
                # log.check_log03_table_01[femb_id]['npk_err'] = " | NPK Std | {} | {} | {} | {} | \n".format(log.report_log03_02[femb_id]["LC_SE_200mVBL_14_0mVfC_2_0us_0x20_100pA_npk_err0"], log.report_log03_01[femb_id]["LC_SE_200mVBL_14_0mVfC_2_0us_0x20_500pA_npk_err0"], log.report_log03_04[femb_id]["LC_SE_200mVBL_14_0mVfC_2_0us_0x20_1nA_npk_err0"], log.report_log03_03[femb_id]["LC_SE_200mVBL_14_0mVfC_2_0us_0x20_5nA_npk_err0"])

                file.write(log.check_log03_table_01[femb_id]['title'])
                file.write(log.check_log03_table_01[femb_id]['table line'])
                file.write(log.check_log03_table_01[femb_id]['ppk_mean'])
                # file.write(log.check_log03_table_01[femb_id]['ppk_err'])
                file.write(log.check_log03_table_01[femb_id]['npk_mean'] + '\n')
                # file.write(log.check_log03_table_01[femb_id]['npk_err'] + '\n')
                file.write('<details>' + '\n\n')
                file.write("------\n")
                file.write('### 3.01 FE Leakage Current = 100 pA' + '\n')
                info = dict_to_markdown_table(log.report_log03_02[femb_id], VALUE="Horizontal")
                file.write(info + '\n')
                file.write("![ped](./Leakage_Current/pulse_LC_SE_200mVBL_14_0mVfC_2_0us_0x20_100pA.png)" + "\n")

                file.write("------\n")
                file.write('### 3.02 FE Leakage Current = 500 pA' + '\n')
                info = dict_to_markdown_table(log.report_log03_01[femb_id], VALUE="Horizontal")
                file.write(info + '\n')
                file.write("![ped](./Leakage_Current/pulse_LC_SE_200mVBL_14_0mVfC_2_0us_0x20_500pA.png)" + "\n")

                file.write("------\n")
                file.write('### 3.03 FE Leakage Current = 1 nA' + '\n')
                info = dict_to_markdown_table(log.report_log03_04[femb_id], VALUE="Horizontal")
                file.write(info + '\n')
                file.write("![ped](./Leakage_Current/pulse_LC_SE_200mVBL_14_0mVfC_2_0us_0x20_1nA.png)" + "\n")

                file.write("------\n")
                file.write('### 3.04 FE Leakage Current = 5 nA' + '\n')
                info = dict_to_markdown_table(log.report_log03_03[femb_id], VALUE="Horizontal")
                file.write(info + '\n')
                file.write("![ped](./Leakage_Current/pulse_LC_SE_200mVBL_14_0mVfC_2_0us_0x20_5nA.png)" + "\n")
                file.write('</details >' + '\n\n')









# 04        print <Check Pulse>
            if 4 in log.test_label:
                if check_status04:
                    Head04 = rs.chapter_heading(4, check_status04)
                else:
                    Head04 = rs.chapter_heading(4, check_status04)
                file.write(Head04 + '\n')
                # SE 200 mV
                file.write('<img src="./CHK/SE_200_Gain_Pulse_ErrorBar.png" alt="picture" height="350">' + "\n")  # width="200"
                file.write('<details>' + '\n\n')
                file.write('### SE OFF    Baseline 200 mV [SDF = 0; SDD = 0; SNC = 1] DAC = 0x10' + '\n')
                log.check_log04_table_01[femb_id]['title'] = " | Gain | PeakTime | PPK Mean | PPK std | Baseline Mean | Baseline std |\n"
                log.check_log04_table_01[femb_id]['table line'] = " | --- | --- | --- | --- | --- | --- | \n"

                log.check_log04_table_01[femb_id]['line1'] = " | 4.7 mV/fC | 0.5 us | {} | {} | {} | {} | \n".format(log.report_log04_01_4705[femb_id]["ppk_mean"], log.report_log04_01_4705[femb_id]["ppk_std"], log.report_log04_01_4705[femb_id]["bbl_mean"], log.report_log04_01_4705[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line2'] = " | 4.7 mV/fC | 1 us | {} | {} | {} | {} | \n".format(log.report_log04_01_4710[femb_id]["ppk_mean"], log.report_log04_01_4710[femb_id]["ppk_std"], log.report_log04_01_4710[femb_id]["bbl_mean"], log.report_log04_01_4710[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line3'] = " | 4.7 mV/fC | 2 us | {} | {} | {} | {} | \n".format(log.report_log04_01_4720[femb_id]["ppk_mean"], log.report_log04_01_4720[femb_id]["ppk_std"], log.report_log04_01_4720[femb_id]["bbl_mean"], log.report_log04_01_4720[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line4'] = " | 4.7 mV/fC | 3 us | {} | {} | {} | {} | \n".format(log.report_log04_01_4730[femb_id]["ppk_mean"], log.report_log04_01_4730[femb_id]["ppk_std"], log.report_log04_01_4730[femb_id]["bbl_mean"], log.report_log04_01_4730[femb_id]["bbl_std"])

                log.check_log04_table_01[femb_id]['line5'] = " 7.8 mV/fC | 0.5 us | {} | {} | {} | {} |\n".format(log.report_log04_01_7805[femb_id]['ppk_mean'], log.report_log04_01_7805[femb_id]["ppk_std"], log.report_log04_01_7805[femb_id]['bbl_mean'], log.report_log04_01_7805[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line6'] = " 7.8 mV/fC | 1 us | {} | {} | {} | {} | \n".format(log.report_log04_01_7810[femb_id]['ppk_mean'], log.report_log04_01_7810[femb_id]["ppk_std"], log.report_log04_01_7810[femb_id]['bbl_mean'], log.report_log04_01_7810[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line7'] = " 7.8 mV/fC | 2 us | {} | {} | {} | {} | \n".format(log.report_log04_01_7820[femb_id]['ppk_mean'], log.report_log04_01_7820[femb_id]["ppk_std"], log.report_log04_01_7820[femb_id]['bbl_mean'], log.report_log04_01_7820[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line8'] = " 7.8 mV/fC | 3 us | {} | {} | {} | {} | \n".format(log.report_log04_01_7830[femb_id]['ppk_mean'], log.report_log04_01_7830[femb_id]["ppk_std"], log.report_log04_01_7830[femb_id]['bbl_mean'], log.report_log04_01_7830[femb_id]["bbl_std"])

                log.check_log04_table_01[femb_id]['line9'] = " 14 mV/fC | 0.5 us | {} | {} | {} | {} | \n".format(log.report_log04_01_1405[femb_id]['ppk_mean'], log.report_log04_01_1405[femb_id]["ppk_std"], log.report_log04_01_1405[femb_id]['bbl_mean'], log.report_log04_01_1405[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line10'] = " 14 mV/fC | 1 us | {} | {} | {} | {} | \n".format(log.report_log04_01_1410[femb_id]['ppk_mean'], log.report_log04_01_1410[femb_id]["ppk_std"],  log.report_log04_01_1410[femb_id]['bbl_mean'], log.report_log04_01_1410[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line11'] = " 14 mV/fC | 2 us | {} | {} | {} | {} | \n".format(log.report_log04_01_1420[femb_id]['ppk_mean'], log.report_log04_01_1420[femb_id]["ppk_std"],  log.report_log04_01_1420[femb_id]['bbl_mean'], log.report_log04_01_1420[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line12'] = " 14 mV/fC | 3 us | {} | {} | {} | {} | \n".format(log.report_log04_01_1430[femb_id]['ppk_mean'], log.report_log04_01_1430[femb_id]["ppk_std"],  log.report_log04_01_1430[femb_id]['bbl_mean'], log.report_log04_01_1430[femb_id]["bbl_std"])

                log.check_log04_table_01[femb_id]['line13'] = " 25 mV/fC | 0.5 us | {} | {} | {} | {} | \n".format(log.report_log04_01_2505[femb_id]['ppk_mean'], log.report_log04_01_2505[femb_id]["ppk_std"], log.report_log04_01_2505[femb_id]['bbl_mean'], log.report_log04_01_2505[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line14'] = " 25 mV/fC | 1 us | {} | {} | {} | {} | \n".format(log.report_log04_01_2510[femb_id]['ppk_mean'], log.report_log04_01_2510[femb_id]["ppk_std"], log.report_log04_01_2510[femb_id]['bbl_mean'], log.report_log04_01_2510[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line15'] = " 25 mV/fC | 2 us | {} | {} | {} | {} | \n".format(log.report_log04_01_2520[femb_id]['ppk_mean'], log.report_log04_01_2520[femb_id]["ppk_std"], log.report_log04_01_2520[femb_id]['bbl_mean'], log.report_log04_01_2520[femb_id]["bbl_std"])
                log.check_log04_table_01[femb_id]['line16'] = " 25 mV/fC | 3 us | {} | {} | {} | {} | \n".format(log.report_log04_01_2530[femb_id]['ppk_mean'], log.report_log04_01_2530[femb_id]["ppk_std"], log.report_log04_01_2530[femb_id]['bbl_mean'], log.report_log04_01_2530[femb_id]["bbl_std"])

                file.write('\n')
                file.write(log.check_log04_table_01[femb_id]['title'])
                file.write(log.check_log04_table_01[femb_id]['table line'])
                file.write(log.check_log04_table_01[femb_id]['line1'])
                file.write(log.check_log04_table_01[femb_id]['line2'])
                file.write(log.check_log04_table_01[femb_id]['line3'])
                file.write(log.check_log04_table_01[femb_id]['line4'])
                file.write(log.check_log04_table_01[femb_id]['line5'])
                file.write(log.check_log04_table_01[femb_id]['line6'])
                file.write(log.check_log04_table_01[femb_id]['line7'])
                file.write(log.check_log04_table_01[femb_id]['line8'])
                file.write(log.check_log04_table_01[femb_id]['line9'])
                file.write(log.check_log04_table_01[femb_id]['line10'])
                file.write(log.check_log04_table_01[femb_id]['line11'])
                file.write(log.check_log04_table_01[femb_id]['line12'])
                file.write(log.check_log04_table_01[femb_id]['line13'])
                file.write(log.check_log04_table_01[femb_id]['line14'])
                file.write(log.check_log04_table_01[femb_id]['line15'])
                file.write(log.check_log04_table_01[femb_id]['line16'])
                file.write('</details>' + '\n\n')

                #   SE 900 mV
                file.write('<img src="./CHK/SE_900_Gain_Pulse_ErrorBar.png" alt="picture" height="350">' + "\n")  # width="200"
                file.write('<details>' + '\n\n')
                file.write('### SE OFF    Baseline 900 mV [SDF = 0; SDD = 0; SNC = 0] DAC = 0x10' + '\n')
                log.check_log04_table_02[femb_id][
                    'title'] = " | Gain | PeakTime | PPK Mean | PPK std | NPK Mean | NPK td |\n"
                log.check_log04_table_02[femb_id]['table line'] = " | --- | --- | --- | --- | --- | --- | \n"

                log.check_log04_table_02[femb_id]['line1'] = " | 4.7 mV/fC | 0.5 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_4705[femb_id]["ppk_mean"], log.report_log04_02_4705[femb_id]["ppk_std"],
                    log.report_log04_02_4705[femb_id]["npk_mean"], log.report_log04_02_4705[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line2'] = " | 4.7 mV/fC | 1 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_4710[femb_id]["ppk_mean"], log.report_log04_02_4710[femb_id]["ppk_std"],
                    log.report_log04_02_4710[femb_id]["npk_mean"], log.report_log04_02_4710[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line3'] = " | 4.7 mV/fC | 2 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_4720[femb_id]["ppk_mean"], log.report_log04_02_4720[femb_id]["ppk_std"],
                    log.report_log04_02_4720[femb_id]["npk_mean"], log.report_log04_02_4720[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line4'] = " | 4.7 mV/fC | 3 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_4730[femb_id]["ppk_mean"], log.report_log04_02_4730[femb_id]["ppk_std"],
                    log.report_log04_02_4730[femb_id]["npk_mean"], log.report_log04_02_4730[femb_id]["npk_std"])

                log.check_log04_table_02[femb_id]['line5'] = " 7.8 mV/fC | 0.5 us | {} | {} | {} | {} |\n".format(
                    log.report_log04_02_7805[femb_id]['ppk_mean'], log.report_log04_02_7805[femb_id]["ppk_std"],
                    log.report_log04_02_7805[femb_id]['npk_mean'], log.report_log04_02_7805[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line6'] = " 7.8 mV/fC | 1 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_7810[femb_id]['ppk_mean'], log.report_log04_02_7810[femb_id]["ppk_std"],
                    log.report_log04_02_7810[femb_id]['npk_mean'], log.report_log04_02_7810[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line7'] = " 7.8 mV/fC | 2 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_7820[femb_id]['ppk_mean'], log.report_log04_02_7820[femb_id]["ppk_std"],
                    log.report_log04_02_7820[femb_id]['npk_mean'], log.report_log04_02_7820[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line8'] = " 7.8 mV/fC | 3 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_7830[femb_id]['ppk_mean'], log.report_log04_02_7830[femb_id]["ppk_std"],
                    log.report_log04_02_7830[femb_id]['npk_mean'], log.report_log04_02_7830[femb_id]["npk_std"])

                log.check_log04_table_02[femb_id]['line9'] = " 14 mV/fC | 0.5 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_1405[femb_id]['ppk_mean'], log.report_log04_02_1405[femb_id]["ppk_std"],
                    log.report_log04_02_1405[femb_id]['npk_mean'], log.report_log04_02_1405[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line10'] = " 14 mV/fC | 1 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_1410[femb_id]['ppk_mean'], log.report_log04_02_1410[femb_id]["ppk_std"],
                    log.report_log04_02_1410[femb_id]['npk_mean'], log.report_log04_02_1410[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line11'] = " 14 mV/fC | 2 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_1420[femb_id]['ppk_mean'], log.report_log04_02_1420[femb_id]["ppk_std"],
                    log.report_log04_02_1420[femb_id]['npk_mean'], log.report_log04_02_1420[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line12'] = " 14 mV/fC | 3 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_1430[femb_id]['ppk_mean'], log.report_log04_02_1430[femb_id]["ppk_std"],
                    log.report_log04_02_1430[femb_id]['npk_mean'], log.report_log04_02_1430[femb_id]["npk_std"])

                log.check_log04_table_02[femb_id]['line13'] = " 25 mV/fC | 0.5 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_2505[femb_id]['ppk_mean'], log.report_log04_02_2505[femb_id]["ppk_std"],
                    log.report_log04_02_2505[femb_id]['npk_mean'], log.report_log04_02_2505[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line14'] = " 25 mV/fC | 1 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_2510[femb_id]['ppk_mean'], log.report_log04_02_2510[femb_id]["ppk_std"],
                    log.report_log04_02_2510[femb_id]['npk_mean'], log.report_log04_02_2510[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line15'] = " 25 mV/fC | 2 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_2520[femb_id]['ppk_mean'], log.report_log04_02_2520[femb_id]["ppk_std"],
                    log.report_log04_02_2520[femb_id]['npk_mean'], log.report_log04_02_2520[femb_id]["npk_std"])
                log.check_log04_table_02[femb_id]['line16'] = " 25 mV/fC | 3 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_02_2530[femb_id]['ppk_mean'], log.report_log04_02_2530[femb_id]["ppk_std"],
                    log.report_log04_02_2530[femb_id]['npk_mean'], log.report_log04_02_2530[femb_id]["npk_std"])

                file.write('\n')
                file.write(log.check_log04_table_02[femb_id]['title'])
                file.write(log.check_log04_table_02[femb_id]['table line'])
                file.write(log.check_log04_table_02[femb_id]['line1'])
                file.write(log.check_log04_table_02[femb_id]['line2'])
                file.write(log.check_log04_table_02[femb_id]['line3'])
                file.write(log.check_log04_table_02[femb_id]['line4'])
                file.write(log.check_log04_table_02[femb_id]['line5'])
                file.write(log.check_log04_table_02[femb_id]['line6'])
                file.write(log.check_log04_table_02[femb_id]['line7'])
                file.write(log.check_log04_table_02[femb_id]['line8'])
                file.write(log.check_log04_table_02[femb_id]['line9'])
                file.write(log.check_log04_table_02[femb_id]['line10'])
                file.write(log.check_log04_table_02[femb_id]['line11'])
                file.write(log.check_log04_table_02[femb_id]['line12'])
                file.write(log.check_log04_table_02[femb_id]['line13'])
                file.write(log.check_log04_table_02[femb_id]['line14'])
                file.write(log.check_log04_table_02[femb_id]['line15'])
                file.write(log.check_log04_table_02[femb_id]['line16'])
                file.write('</details>' + '\n\n')


                #   SGP 200 mV
                file.write('<img src="./CHK/SGP1_200_fC_Pulse.png" alt="picture" height="350">' + "\n")  # width="200"
                file.write('<details>' + '\n\n')
                file.write('### SGP1    Baseline 200 mV [SDF = 0; SDD = 0; SNC = 0] DAC = 0x0C' + '\n')
                file.write('\n')
                log.check_log04_table_06[femb_id][
                    'title'] = " | Gain | PeakTime | PPK Mean | PPK std | Baseline Mean | Baseline std |\n"
                log.check_log04_table_06[femb_id]['table line'] = " | --- | --- | --- | --- | --- | --- |\n"

                log.check_log04_table_06[femb_id]['line1'] = " | 4_7 mV/fC | 2 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_03_4720[femb_id]["ppk_mean"],
                    log.report_log04_03_4720[femb_id]["ppk_std"],
                    log.report_log04_03_4720[femb_id]["bbl_mean"],
                    log.report_log04_03_4720[femb_id]["bbl_std"])
                log.check_log04_table_06[femb_id]['line2'] = " | 7_8 mV/fC | 2 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_03_7820[femb_id]["ppk_mean"],
                    log.report_log04_03_7820[femb_id]["ppk_std"],
                    log.report_log04_03_7820[femb_id]["bbl_mean"],
                    log.report_log04_03_7820[femb_id]["bbl_std"])
                log.check_log04_table_06[femb_id]['line3'] = " | 14 mV/fC | 2 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_03_1420[femb_id]["ppk_mean"],
                    log.report_log04_03_1420[femb_id]["ppk_std"],
                    log.report_log04_03_1420[femb_id]["bbl_mean"],
                    log.report_log04_03_1420[femb_id]["bbl_std"])
                log.check_log04_table_06[femb_id]['line4'] = " | 25 mV/fC | 2 us | {} | {} | {} | {} | \n".format(
                    log.report_log04_03_2520[femb_id]["ppk_mean"],
                    log.report_log04_03_2520[femb_id]["ppk_std"],
                    log.report_log04_03_2520[femb_id]["bbl_mean"],
                    log.report_log04_03_2520[femb_id]["bbl_std"])

                file.write('\n')
                file.write(log.check_log04_table_06[femb_id]['title'])
                file.write(log.check_log04_table_06[femb_id]['table line'])
                file.write(log.check_log04_table_06[femb_id]['line1'])
                file.write(log.check_log04_table_06[femb_id]['line2'])
                file.write(log.check_log04_table_06[femb_id]['line3'])
                file.write(log.check_log04_table_06[femb_id]['line4'])
                file.write('</details>' + '\n\n')



                # file.write(log.check_log04_table_06[femb_id]['line2'])
                file.write('\n\n')
                file.write("[PDF](./{}/report.pdf)".format(log.item04) + "\n")







# 05        RMS configuration
            if 5 in log.test_label:
                if check_status05 == True:
                    file.write(rs.chapter_heading(5, check_status05))
                    if log.report_log05_warning[ifemb]:
                        file.write('\n> **Warning**: the following channels show elevated noise in a single configuration only — treated as pass:\n\n')
                        for ch, fname in sorted(log.report_log05_warning[ifemb].items()):
                            file.write('> - Ch {:3d} &nbsp; `{}`\n'.format(ch, fname))
                        file.write('\n')
                else:
                    file.write(rs.chapter_heading(5, check_status05))
                    _issue = log.report_log0500[ifemb]['Issue List']
                    if _issue and len(_issue) == 2 and _issue[0]:
                        file.write('\n> **Failed channels** (out of range in >= 2 configurations): {}\n>\n'
                                   '> **ASIC**: {}\n\n'.format(', '.join(str(c) for c in _issue[0]),
                                                              ', '.join(str(c) for c in sorted(set(_issue[1])))))
                    else:
                        file.write('\n> **Issue list:** {}\n\n'.format(_issue))
                file.write('### 5.1 Test Conditions & Criteria' + '\n\n')
                file.write('| Parameter | Setting |\n|---|---|\n')
                file.write('| Baseline | 200 mV, 900 mV |\n')
                file.write('| Gain | 4.7 / 7.8 / 14 / 25 mV/fC |\n')
                file.write('| Peaking time | SE OFF: 0.5 / 1 / 2 / 3 us; SE ON, DIFF, SELC: 2 us |\n')
                file.write('| Interface | SE OFF, SE ON, DIFF; SELC = SE leakage 100 pA / 500 pA / 1 nA / 5 nA at 14 mV/fC (200 mV BL only) |\n')
                file.write('| RMS criterion | channel RMS within ±60 % of the FEMB mean for that configuration |\n')
                file.write('| Decision | channel out of range in 1 configuration = Warning (pass); in >= 2 configurations = Fail |\n')
                file.write('| Exempt | SELC 5 nA, SE ON 4.7 mV/fC (not checked) |\n\n')
                file.write('### 5.2 Noise Summary' + '\n\n')
                file.write('<img src="./{}/SE_200_900_mV_RMS_ErrorBar.png" alt="picture" height="350">'.format(log.item05) + "\n\n")  # width="200"
                file.write('*Fig. 5-1: SE OFF, mean RMS ± std vs. peaking time (solid = 200 mV BL, dashed = 900 mV BL)*\n\n')
                file.write('<img src="./{}/SEON_DIFF_200_900_mV_RMS_ErrorBar.png" alt="picture" height="350">'.format(log.item05) + "\n\n")  # width="200"
                file.write('*Fig. 5-2: SE ON and DIFF at 2 us, mean RMS ± std vs. gain*\n\n')
                file.write('<img src="./{}/SELC_200_2us_ErrorBar.png" alt="picture" height="350">'.format(log.item05) + "\n\n")  # width="200"
                file.write('*Fig. 5-3: SE OFF 200 mV BL, 14 mV/fC, 2 us, mean RMS ± std vs. leakage current*\n\n')
                file.write('<details>' + '\n\n')
                file.write('<summary>Detail: per-configuration results and channel plots</summary>' + '\n\n')
                file.write('### 5.3 Result Matrix, 200 mV BL' + '\n\n')
                file.write('*Table 5-1: red = fail, orange = warning*\n\n')
                info = dict_to_markdown_table(log.report_log05_table[femb_id], VALUE="RMS")
                file.write(info + '\n')
                file.write('### 5.4 Result Matrix, 900 mV BL' + '\n\n')
                file.write('*Table 5-2: red = fail, orange = warning*\n\n')
                info = dict_to_markdown_table(log.report_log05_table2[femb_id], VALUE="RMS")
                file.write(info + '\n')
                file.write('### 5.5 RMS Noise vs. Channel, 200 mV BL' + '\n\n')
                file.write("![ped](./{}/200mV_All_Configuration.png)".format(log.item05) + "\n\n")
                file.write('*Fig. 5-4: per-channel RMS, all 200 mV BL configurations; color = gain, × = fail channel, △ = warning channel*\n\n')
                file.write('### 5.6 RMS Noise vs. Channel, 900 mV BL' + '\n\n')
                file.write("![ped](./{}/900mV_All_Configuration.png)".format(log.item05) + "\n\n")
                file.write('*Fig. 5-5: per-channel RMS, all 900 mV BL configurations; color = gain, × = fail channel, △ = warning channel*\n\n')
                file.write('### 5.7 Noise Report' + '\n\n')
                file.write("[PDF](./{}/report.pdf)".format(log.item05) + "\n")
                file.write('</details>' + '\n\n')

# 06        Calibration 01:
            # SE    200 mVBL    4_7 mVfC    2 us
            # SE    200 mVBL    7_8 mVfC    2 us
            # SE    200 mVBL    14 mVfC     2 us
            # SE    200 mVBL    25 mVfC     2 us
            # DIFF  200 mVBL    14 mVfC     2 us
            if 6 in log.test_label:
                if check_status06:
                    Head06 = rs.chapter_heading(6, check_status06)
                else:
                    Head06 = rs.chapter_heading(6, check_status06)

                file.write(Head06 + '\n')
                file.write("![ped](./{}/Cali1.png)".format(log.item062) + "\n\n")

                file.write('### 6.1 Calibration SE 200 mVBL    4_7 mVfC    2 us' + '\n')
                file.write('<img src="./{}/enc_200mVBL_4_7mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item061) + "\n")  # width="200"
                file.write('<img src="./{}/Line_range_200mVBL_4_7mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item061) + "\n\n")  # width="200"
                # file.write("![ped](./{}/enc_200mVBL_4_7mVfC_2_0us.png)".format(log.item061) + "![ped](./{}/Line_range_200mVBL_4_7mVfC_2_0us.png)".format(log.item061) + "\n")
                file.write("![ped](./{}/gain_200mVBL_4_7mVfC_2_0us.png)".format(log.item061) + "\n")
                if log.check_log0601[femb_id]['Result'] == False:
                    write_issue_list(file, log.check_log0601[femb_id].get('Issue List', []),
                                      img_dir="CALI1", img_fname="200mVBL_4_7mVfC_2_0us")

                file.write('### 6.2 Calibration SE 200 mVBL    7_8 mVfC    2 us' + '\n')
                file.write('<img src="./{}/enc_200mVBL_7_8mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item061) + "\n")  # width="200"
                file.write('<img src="./{}/Line_range_200mVBL_7_8mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item061) + "\n\n")  # width="200"
                # file.write("![ped](./{}/enc_200mVBL_7_8mVfC_2_0us.png)".format(log.item061) + "![ped](./{}/Line_range_200mVBL_7_8mVfC_2_0us.png)".format(log.item061) + "\n")
                file.write("![ped](./{}/gain_200mVBL_7_8mVfC_2_0us.png)".format(log.item061) + "\n")
                if log.check_log0602[femb_id]['Result'] == False:
                    write_issue_list(file, log.check_log0602[femb_id].get('Issue List', []),
                                      img_dir="CALI1", img_fname="200mVBL_7_8mVfC_2_0us")

                file.write('### 6.3 Calibration SE 200 mVBL    14_0 mVfC    2 us' + '\n')
                file.write('<img src="./{}/enc_200mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item061) + "\n")  # width="200"
                file.write('<img src="./{}/Line_range_200mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item061) + "\n\n")  # width="200"
                # file.write("![ped](./{}/enc_200mVBL_14_0mVfC_2_0us.png)".format(log.item061) + "![ped](./{}/Line_range_200mVBL_14_0mVfC_2_0us.png)".format(log.item061) + "\n")
                file.write("![ped](./{}/gain_200mVBL_14_0mVfC_2_0us.png)".format(log.item061) + "\n")
                if log.check_log0603[femb_id]['Result'] == False:
                    write_issue_list(file, log.check_log0603[femb_id].get('Issue List', []),
                                      img_dir="CALI1", img_fname="200mVBL_14_0mVfC_2_0us")

                file.write('### 6.4 Calibration SE 200 mVBL    25_0 mVfC    2 us' + '\n')
                file.write('<img src="./{}/enc_200mVBL_25_0mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item061) + "\n")  # width="200"
                file.write('<img src="./{}/Line_range_200mVBL_25_0mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item061) + "\n\n")  # width="200"
                file.write("![ped](./{}/gain_200mVBL_25_0mVfC_2_0us.png)".format(log.item061) + "\n")
                if log.check_log0604[femb_id]['Result'] == False:
                    write_issue_list(file, log.check_log0604[femb_id].get('Issue List', []),
                                      img_dir="CALI1", img_fname="200mVBL_25_0mVfC_2_0us")

                # file.write('### 6.5 Calibration DIFF 200 mVBL    14_0 mVfC    2 us' + '\n')
                # file.write('<img src="./{}/enc_200mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(
                #     log.item062) + "\n")  # width="200"
                # file.write('<img src="./{}/Line_range_200mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(
                #     log.item062) + "\n\n")  # width="200"
                # file.write("![ped](./{}/gain_200mVBL_14_0mVfC_2_0us.png)".format(log.item062) + "\n")

#   07      Calibration 02:
            if 7 in log.test_label:
                if check_status07:
                    Head07 = rs.chapter_heading(7, check_status07)
                else:
                    Head07 = rs.chapter_heading(7, check_status07)

                file.write(Head07 + '\n')

                # file.write("![ped](./{}/Cali2.png)".format(log.item072) + "\n\n")

                # SE    900 mVBL    14_0 mVfC       2 us
                file.write('### Calibration 021 SE 900 mVBL    14_0 mVfC    2 us' + '\n')
                file.write('<img src="./{}/enc_900mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item071) + "\n")  # width="200"
                file.write('<img src="./{}/Line_range_900mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item071) + "\n\n")  # width="200"

                # file.write("![ped](./{}/enc_900mVBL_14_0mVfC_2_0us.png)".format(log.item071) + "![ped](./{}/Line_range_900mVBL_14_0mVfC_2_0us.png)".format(log.item071) + "\n")
                file.write("![ped](./{}/gain_900mVBL_14_0mVfC_2_0us.png)".format(log.item071) + "\n")
                if log.check_log0701[femb_id]['Result'] == False:
                    write_issue_list(file, log.check_log0701[femb_id].get('Issue List', []),
                                      img_dir="CALI2", img_fname="900mVBL_14_0mVfC_2_0us")
                #DIFF  900 mVBL    14 mVfC     2 us
                file.write('### Calibration 022 DIFF 900 mVBL    14_0 mVfC    2 us' + '\n')
                file.write('<img src="./{}/enc_900mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item072) + "\n")  # width="200"
                file.write('<img src="./{}/Line_range_900mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(
                    log.item072) + "\n\n")  # width="200"
                # file.write("![ped](./{}/enc_900mVBL_14_0mVfC_2_0us.png)".format(log.item072) + "![ped](./{}/Line_range_900mVBL_14_0mVfC_2_0us.png)".format(log.item072) + "\n")
                file.write("![ped](./{}/gain_900mVBL_14_0mVfC_2_0us.png)".format(log.item072) + "\n")

#   08      Calibration 03:
            if 8 in log.test_label:
                if check_status08:
                    Head08 = rs.chapter_heading(8, check_status08)
                else:
                    Head08 = rs.chapter_heading(8, check_status08)
            # SE    200 mVBL    4_7 mVfC       2 us    SGP1
                file.write(Head08 + '\n')
                file.write('### Calibration 03 SE SGP1 200 mVBL    14_0 mVfC    2 us' + '\n')
                # file.write('<img src="./{}/enc_200mVBL_14_0mVfC_2_0us_sgp1.png" alt="picture" height={}>'.format(log.item081, PH) + "\n")  # width="200"
                # file.write('<img src="./{}/Line_range_200mVBL_14_0mVfC_2_0us_sgp1.png" alt="picture" height={}>'.format(log.item081, PH) + "\n\n")  # width="200"
                # file.write("![ped](./{}/enc_200mVBL_4_7mVfC_2_0us_sgp1.png)".format(log.item081) + "![ped](./{}/Line_range_200mVBL_4_7mVfC_2_0us_sgp1.png)".format(log.item081) + "\n")
                file.write("![ped](./{}/gain_200mVBL_14_0mVfC_2_0us_sgp1.png)".format(log.item081) + "\n")
                if log.check_log0801[femb_id]['Result'] == False:
                    write_issue_list(file, log.check_log0801[femb_id].get('Issue List', []))
            # # DIFF  900 mVBL    4_7 mVfC     2 us
            # file.write('### Calibration 022 DIFF 900 mVBL    4_7 mVfC    2 us' + '\n')
            # file.write("![ped](./{}/enc_900mVBL_4_7mVfC_2_0us.png)".format(log.item072) + "![ped](./{}/ped_900mVBL_4_7mVfC_2_0us.png)".format(log.item072) + "\n")
            # file.write("![ped](./{}/gain_900mVBL_4_7mVfC_2_0us.png)".format(log.item072) + "\n")

#   09      Calibration 04:
            if 9 in log.test_label:
                if check_status09:
                    Head09 = rs.chapter_heading(9, check_status09)
                else:
                    Head09 = rs.chapter_heading(9, check_status09)
                file.write(Head09 + '\n')
                file.write('### Calibration 04 SE SGP1 900 mVBL    14_0 mVfC    2 us' + '\n')
                file.write('<img src="./{}/enc_900mVBL_14_0mVfC_2_0us_sgp1.png" alt="picture" height={}>'.format(log.item091, PH) + "\n")  # width="200"
                file.write('<img src="./{}/Line_range_900mVBL_14_0mVfC_2_0us_sgp1.png" alt="picture" height={}>'.format(log.item091, PH) + "\n\n")  # width="200"
                file.write("![ped](./{}/gain_900mVBL_14_0mVfC_2_0us_sgp1.png)".format(log.item091) + "\n")
                if log.check_log0901[femb_id]['Result'] == False:
                    write_issue_list(file, log.check_log0901[femb_id].get('Issue List', []))
            # DIFF  900 mVBL    14 mVfC     2 us
            # file.write('### Calibration 022 DIFF 900 mVBL    14_0 mVfC    2 us' + '\n')
            # file.write("![ped](./{}/enc_900mVBL_14_0mVfC_2_0us.png)".format(log.item092) + "![ped](./{}/ped_900mVBL_14_0mVfC_2_0us.png)".format(log.item092) + "\n")
            # file.write("![ped](./{}/gain_900mVBL_14_0mVfC_2_0us.png)".format(log.item092) + "\n")
            


# 10        print <FE_MON>
            if 10 in log.test_label:
                if check_status10 == True:
                    file.write(rs.chapter_heading(10, check_status10))
                else:
                    file.write(rs.chapter_heading(10, check_status10))
                    file.write(log.report_log10_01[ifemb])
                file.write('#### mon_bandgap' + '\n')
                info = dict_to_markdown_table(log.report_log10_01[femb_id], VALUE="Horizontal")
                file.write(info + '\n')
                file.write("![ped](./{}/FE_Mon.png)".format(log.item10) + "\n")

# 11        print <FE_DAC_MON>
            # 11_01
            if 11 in log.test_label:
                if check_status11 == True:
                    file.write(rs.chapter_heading(11, check_status11))
                else:
                    file.write(rs.chapter_heading(11, check_status11))
                file.write('### FE_DAC_MON' + '\n')
                info = dict_to_markdown_table(log.check_log1101[femb_id])
                file.write(info + '\n')
                file.write("![ped](./{}/mon_LArASIC_DAC_25mVfC.png)".format(log.item11) + "\n")

# 12        print <ADC_MON>
            # 12_01
            if 12 in log.test_label:
                if check_status12 == True:
                    file.write(rs.chapter_heading(12, check_status12))
                else:
                    file.write(rs.chapter_heading(12, check_status12))

                file.write('### FE_ADC_MON' + '\n')
                info = dict_to_markdown_table(log.ADCMON_table[femb_id], VALUE="ADC_MON")
                file.write(info + '\n')
                file.write(
                    '<img src="./{}/mon_VCMI.png" alt="picture" height="230">'.format(log.item12) + "\n")  # width="200"
                file.write(
                    '<img src="./{}/mon_VCMO.png" alt="picture" height="230">'.format(log.item12) + "\n")  # width="200"
                file.write(
                    '<img src="./{}/mon_VREFN.png" alt="picture" height="230">'.format(log.item12) + "\n")  # width="200"
                file.write(
                    '<img src="./{}/mon_VREFP.png" alt="picture" height="230">'.format(log.item12) + "\n")  # width="200"
                file.write('\n')

#   13      Calibration 04:
            if 13 in log.test_label:
                if check_status13 == True:
                    file.write(rs.chapter_heading(13, check_status13))
                else:
                    file.write(rs.chapter_heading(13, check_status13))

                # SE    900 mVBL    14_0 mVfC       2 us
                file.write('### Calibration 05 SE 900 mVBL    14_0 mVfC    2 us' + '\n')
                file.write('<img src="./{}/enc_900mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(log.item13) + "\n")  # width="200"
                file.write('<img src="./{}/Line_range_900mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(log.item13) + "\n\n")  # width="200"
                # file.write("![ped](./{}/enc_900mVBL_14_0mVfC_2_0us.png)".format(log.item13) + "![ped](./{}/Line_range_900mVBL_14_0mVfC_2_0us.png)".format(log.item13) + "\n")
                file.write("![ped](./{}/gain_900mVBL_14_0mVfC_2_0us.png)".format(log.item13) + "\n")
                # file.write("![ped](./{}/ped_900mVBL_14_0mVfC_2_0us.png)".format(log.item13) + "\n")
                if log.check_log1301[femb_id]['Result'] == False:
                    write_issue_list(file, log.check_log1301[femb_id].get('Issue List', []),
                                      img_dir="CALI5", img_fname="900mVBL_14_0mVfC_2_0us")

            #   14      Calibration 04:
            if 14 in log.test_label:
                if check_status14 == True:
                    file.write(rs.chapter_heading(14, check_status14))
                else:
                    file.write(rs.chapter_heading(14, check_status14))
                # SE    900 mVBL    14_0 mVfC       2 us
                file.write('### Calibration 06 200 mVBL    14_0 mVfC    2 us' + '\n')
                file.write('<img src="./{}/enc_200mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(log.item14) + "\n")  # width="200"
                file.write('<img src="./{}/Line_range_200mVBL_14_0mVfC_2_0us.png" alt="picture" height="230">'.format(log.item14) + "\n\n")  # width="200"
                # file.write("![ped](./{}/enc_200mVBL_14_0mVfC_2_0us.png)".format(log.item14) + "![ped](./{}/Line_range_200mVBL_14_0mVfC_2_0us.png)".format(log.item14) + "\n")
                file.write("![ped](./{}/gain_200mVBL_14_0mVfC_2_0us.png)".format(log.item14) + "\n")
                # file.write("![ped](./{}/ped_200mVBL_14_0mVfC_2_0us.png)".format(log.item14) + "\n")
                if log.check_log1401[femb_id]['Result'] == False:
                    write_issue_list(file, log.check_log1401[femb_id].get('Issue List', []),
                                      img_dir="CALI6", img_fname="200mVBL_14_0mVfC_2_0us")

# 15        print <ADC_DC noise measurement>
            # 12_01
            if 15 in log.test_label:
                if check_status15:
                    file.write(rs.chapter_heading(15, check_status15))
                else:
                    file.write(rs.chapter_heading(15, check_status15))

                file.write('### ADC_DC noise measurement' + '\n')
                # info = dict_to_markdown_table(log.ADCMON_table[femb_id], VALUE="ADC_MON")
                # file.write(info + '\n')
                file.write('#### ADC Test mode DC Noise SE' + '\n\n')
                file.write("![ped](./{}/ped_ADC_Test_mode_DC_Noise_SE.png)".format(log.item15))
                file.write("![ped](./{}/rms_ADC_Test_mode_DC_Noise_SE.png)".format(log.item15) + '\n\n')
                file.write('#### ADC SYNC PAT SHA SE' + '\n\n')
                file.write("![ped](./{}/ped_ADC_SYNC_PAT_SHA_SE.png)".format(log.item15))
                file.write("![ped](./{}/rms_ADC_SYNC_PAT_SHA_SE.png)".format(log.item15) + '\n\n')
                file.write('#### ADC SYNC PAT SHA DIFF' + '\n\n')
                file.write("![ped](./{}/ped_ADC_SYNC_PAT_SHA_DIFF.png)".format(log.item15))
                file.write("![ped](./{}/rms_ADC_SYNC_PAT_SHA_DIFF.png)".format(log.item15))
                file.write('\n\n')
# 16        print <ADC_DC noise measurement>
            # 12_01
            if 16 in log.test_label:
                if check_status16 == True:
                    file.write(rs.chapter_heading(16, check_status16))
                else:
                    file.write(rs.chapter_heading(16, check_status16))
                info = dict_to_markdown_table(log.report_log1601[femb_id])
                file.write(info + '\n')
                file.write("[PDF](./{}/report.pdf)".format(log.item16) + "\n")

# 17        print <Regulator Output Monitor>
            if 17 in log.test_label:
                if check_status17:
                    file.write(rs.chapter_heading(17, check_status17))
                else:
                    file.write(rs.chapter_heading(17, check_status17))
                file.write('Regulator output voltages at 4 Vin × 3 ASIC configurations (12 sets)\n\n')
                file.write('Configs: FE SE off / ADC SE off (baseline) · FE SE on / ADC SE on (CMOS ref) · FE SDD on / DIFF on (CMOS ref)\n\n')
                file.write("![Regulator Output Monitor](./{}/Power_Rail_vs_Config.png)\n\n".format(log.item17))

                # Build a compact table: rows = power-rail names, columns = 12 Vin+Config combos
                # Collect all labels and rail names from the first FEMB
                mon_data = log.report_log1701.get(femb_id, {})
                if mon_data:
                    labels = list(mon_data.keys())
                    short_labels = labels
                    # Collect rail names from first column
                    rail_names = list(mon_data[labels[0]].keys()) if labels else []

                    # Write markdown table
                    header = '| Power Rail | ' + ' | '.join(short_labels) + ' |\n'
                    sep    = '| --- | ' + ' | '.join(['---'] * len(labels)) + ' |\n'
                    file.write(header)
                    file.write(sep)
                    for rail in rail_names:
                        row = '| {} | '.format(rail)
                        row += ' | '.join(
                            str(mon_data[lbl].get(rail, '--')) for lbl in labels
                        )
                        row += ' |\n'
                        file.write(row)
                    file.write('\n')

                    # --- Statistics table: max / min / mean / std per rail ---
                    file.write('#### Statistics across all 12 sets (4 Vin × 3 configs)\n\n')
                    file.write('| Power Rail | Max (mV) | Min (mV) | Mean (mV) | Std (mV) |\n')
                    file.write('| --- | --- | --- | --- | --- |\n')
                    for rail in rail_names:
                        raw_vals = []
                        for lbl in labels:
                            cell = str(mon_data[lbl].get(rail, '--'))
                            plain = re.sub(r'<[^>]+>', '', cell).strip()
                            try:
                                raw_vals.append(float(plain))
                            except (ValueError, TypeError):
                                pass
                        if raw_vals:
                            vmax  = round(max(raw_vals), 1)
                            vmin  = round(min(raw_vals), 1)
                            vmean = round(sum(raw_vals) / len(raw_vals), 1)
                            vstd  = round((sum((v - vmean) ** 2 for v in raw_vals) / len(raw_vals)) ** 0.5, 1)
                            stat_row = f'| {rail} | {vmax} | {vmin} | {vmean} | {vstd} |\n'
                        else:
                            stat_row = f'| {rail} | -- | -- | -- | -- |\n'
                        file.write(stat_row)
                    file.write('\n')

                # Issue list (if any)
                issue_list = log.check_log1701[femb_id].get('Issue List', [])
                if issue_list:
                    file.write('<details>\n\n')
                    file.write('**Issue list:**\n\n')
                    for issue in issue_list:
                        file.write(f'- {issue}\n')
                    file.write('\n</details>\n\n')
            file.write(rs.report_footer())
    return fpmd







# final report, generate every analysis
def final_report(datareport, fembs, fembNo, fembsName):
    print("\n\n\n")
    print("==================================================================================")
    print("+++++++               GENERAL REPORT for FEMB BOARDS TESTING               +++++++")
    print("+++++++                                                                    +++++++")
    print("==================================================================================")
    print("\n")
    print(log.report_log01["ITEM"])
    for key, value in log.report_log01["Detail"].items():
        print(f"{key}: {value}")

    print('\n')

    all_true = {}
    PH = 250
    for ifemb in fembs:
        femb_id = "FEMB ID {}".format(fembNo['femb%d' % ifemb])
###======================== Whole judgement =============================
#   item 01 Power Consumption
        check_list = []
        check_status = [None for _ in range(1, 18)]
        item_file = [None for _ in range(1, 18)]
        print(check_status)

        for root, dirs, files in os.walk(datareport[ifemb]):
            for file in files:
                if file.endswith('.md'):
                    for i in range(1,18,1):
                        if 't{}_F'.format(i) in file:
                            check_status[i - 1] = False
                            item_file[i - 1] = file
                        elif 't{}_P'.format(i) in file:
                            check_status[i - 1] = True
                            item_file[i - 1] = file
        print(check_status)
        # only the items required for this board revision count (item 17 from rev L on)
        required = rs.required_items(fembsName['femb%d' % ifemb])
        req_status = [check_status[n - 1] for n in required]
        all_true = all(req_status)
        if False in req_status:
            summary = '<span style="color: red;">' + " FEMB # {}\t      fail\t    the Quality Control tests".format(fembsName['femb%d' % ifemb]) + '</span>'  + '\n'
        elif None in req_status:
            summary = '<span style="color: dark;">' + " FEMB # {}\t       Quality Control in Test ".format(fembsName['femb%d' % ifemb]) + '</span>' + '\n'
        else:
            summary = '<span style="color: green;">' + " FEMB # {}\t      PASS\t    Quality Control".format(fembsName['femb%d' % ifemb]) + '</span>'  + '\n'
        print(summary)

###======================================================================

#   Start Markdown

        print('\n')
        frmd = datareport[ifemb] + 'Final_Report_FEMB_{}_S{}.md'.format(fembsName['femb%d' % ifemb], ifemb)
        print(datareport[ifemb])
        with open(frmd, 'w', encoding = "utf-8") as file:
            # remarks shown for a passed item; a failed item points to its detail report
            remarks = {
                1: 'Power consumption within accepted range; total power at typical configuration '
                   '(14 mV/fC, 2 us, 1 nA, 200 mV BL) is normal',
                2: 'Five power cycles with different configurations; power within range and every channel '
                   'responds to pulse',
                3: 'Every FE channel responds to the injected charge at 100 pA / 500 pA / 1 nA / 5 nA leakage',
                4: 'Every FE channel shows a full pulse response over all gains, peaking times, output modes '
                   'and baselines',
                5: 'Noise within accepted range (Cd ~100 pF): FE input connector to FE ASIC input path is good',
                6: 'LArASIC internal DAC, 200 mV BL: inverted gain at 4.7 / 7.8 / 14 / 25 mV/fC',
                7: 'LArASIC internal DAC, 900 mV BL: inverted gain at 14 mV/fC',
                8: 'LArASIC internal DAC, 200 mV BL: inverted gain at 14 mV/fC; no roll-back at saturation',
                9: 'LArASIC internal DAC, 900 mV BL: inverted gain at 14 mV/fC; no roll-back at saturation',
                10: 'FE temperature, bandgap and 200 / 900 mV baselines',
                11: '',
                12: 'ColdADC VREFP / VREFN / VCMI / VCMO monitored via WIB ADC',
                13: 'External pulse from WIB: inverted gain at 14 mV/fC, 900 mV BL',
                14: 'External pulse from WIB: inverted gain at 14 mV/fC, 200 mV BL',
                15: 'ADC test-mode noise (MUX bypassed), SYNC pattern SHA DIFF and SHA tests',
                16: 'COLDATA PLL bandgap in accepted range (0x21 ~ 0x28)',
                17: 'All power rails within spec across 4 Vin x 3 ASIC configurations',
            }
            if False in req_status:
                overall = False
            elif None in req_status:
                overall = 'incomplete'
            else:
                overall = True
            file.write(rs.report_header('Final Summary', fembsName['femb%d' % ifemb], ifemb, log.report_log00, overall))
            rows = []
            for n in range(1, 18):
                st = check_status[n - 1]
                if n not in required:
                    rev = rs.board_rev(fembsName['femb%d' % ifemb])
                    rmk = 'Not required for rev {} boards (rev {} and later only); not counted in the result'.format(
                        rev, rs.ITEM17_FIRST_REV)
                    if st is None:
                        st = 'na'
                elif st is True:
                    rmk = remarks.get(n, '')
                elif st is False:
                    rmk = 'See detail report'
                else:
                    rmk = '-'
                rows.append((n, st, './{}'.format(item_file[n - 1]) if item_file[n - 1] else '', rmk))
            file.write(rs.item_summary_table(rows, with_remarks=True))
            file.write('## Key Results\n\n')
            if check_status[1-1] is not None:
                file.write('### Power Consumption (Item 1)' + "\n\n")
                file.write('<img src="./PWR_Meas/Power_Total.png" alt="picture" height="500">' + "\n\n")  # width="200"
            if check_status[4-1] is not None:
                file.write('### Pulse Response (Item 4)' + "\n\n")
                file.write('<img src="./CHK/SE_900_Gain_Pulse_ErrorBar.png" alt="picture" height="500">' + "\n\n")  # width="200"
            if check_status[5-1] is not None:
                file.write('### Noise, SE OFF, 200 & 900 mV BL (Item 5)' + "\n\n")
                file.write('<img src="./RMS/SE_200_900_mV_RMS_ErrorBar.png" alt="picture" height="500">' + "\n\n")  # width="200"
            if check_status[6-1] is not None:
                file.write('### Calibration (Item 6)' + "\n\n")
                file.write('<img src="./CALI1_DIFF/SE_Gain.png" alt="picture" height="500">' + "\n\n")  # width="200"
                file.write('<img src="./CALI1_DIFF/SE_ENC_noise.png" alt="picture" height="500">' + "\n\n")  # width="200"
            if check_status[10-1] is not None:
                file.write('### FE Monitoring (Item 10)' + "\n\n")
                file.write('<img src="./MON_FE/FE_Mon.png" alt="picture" height="500">' + "\n\n")  # width="200"
            if check_status[11-1] is not None:
                file.write('### FE DAC Linearity (Item 11)' + "\n\n")
                file.write('<img src="./MON_FE/mon_LArASIC_DAC_25mVfC.png" alt="picture" height="500">' + "\n\n")  # width="200"
            if check_status[12-1] is not None:
                file.write('### ColdADC Reference Linearity (Item 12)' + "\n\n")
                file.write(
                    '<img src="./{}/mon_VREFP.png" alt="picture" height="230">'.format(log.item12))  # width="200"
                file.write(
                    '<img src="./{}/mon_VREFN.png" alt="picture" height="230">'.format(log.item12) + "\n\n")  # width="200"
                file.write(
                    '<img src="./{}/mon_VCMI.png" alt="picture" height="230">'.format(
                        log.item12))  # width="200"
                file.write(
                    '<img src="./{}/mon_VCMO.png" alt="picture" height="230">'.format(
                        log.item12) + "\n")  # width="200"
                file.write('\n')


            # if check_status[11-1] is not None:
            #     file.write('<img src="./MON_FE/mon_LArASIC_DAC_25mVfC.png" alt="picture" height="250">' + "\n\n")  # width="200"
            file.write(rs.report_footer())

            print("QC Report file saved")