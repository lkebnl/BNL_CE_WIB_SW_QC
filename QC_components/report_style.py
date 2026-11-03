"""
Shared engineering-style building blocks for the FEMB QC Markdown reports
(item reports report_FEMB_*_t<N>_*.md and Final_Report_FEMB_*.md).

Output is Markdown with small inline-HTML pieces, so it renders the same in a
browser Markdown viewer and through md_to_html_converter.py.
"""
import datetime
import os
import re
import subprocess

ITEM_TITLES = {
    1: 'Power Consumption',
    2: 'Power Cycle',
    3: 'FE Pulse Response vs. Leakage Current',
    4: 'FE Pulse Response',
    5: 'Noise Evaluation',
    6: 'Calibration 1: SE OFF, 200 mV BL',
    7: 'Calibration 2: SE OFF, 900 mV BL',
    8: 'Calibration 3: SGP1, SE OFF, 200 mV BL',
    9: 'Calibration 4: SGP1, SE OFF, 900 mV BL',
    10: 'FE Monitoring via WIB ADC',
    11: 'FE DAC Linearity via WIB ADC',
    12: 'ColdADC Reference Voltage Linearity',
    13: 'External Pulse Calibration, 900 mV BL',
    14: 'External Pulse Calibration, 200 mV BL',
    15: 'ColdADC Sync Pattern and DC Noise',
    16: 'COLDATA PLL Scan',
    17: 'Regulator Output Monitor',
}

_BADGE = {
    True: ('PASS', '#1a7f37'),
    False: ('FAIL', '#cf222e'),
    'warning': ('WARNING', '#9a6700'),
    'incomplete': ('INCOMPLETE', '#0969da'),
    None: ('NOT TESTED', '#6e7781'),
    'na': ('N/A', '#adb5bd'),
}

# Item 17 (Regulator Output Monitor) is only part of the QC for board revision L and later
ITEM17_FIRST_REV = 'L'


def board_rev(femb_name):
    """Board revision letter from an FEMB ID, e.g. 'BNL_FEMB_IO-1865-1J_00094' -> 'J'; None if not found."""
    m = re.search(r'18(?:65|26)-1([A-Za-z])', str(femb_name))
    return m.group(1).upper() if m else None


def required_items(femb_name):
    """QC items that count for the overall result: 1-17 for rev L and later (or unknown rev), else 1-16."""
    rev = board_rev(femb_name)
    if rev is not None and rev < ITEM17_FIRST_REV:
        return list(range(1, 17))
    return list(range(1, 18))


def badge(status):
    """Colored status label; status is True / False / 'warning' / 'incomplete' / None."""
    text, color = _BADGE.get(status, _BADGE[None])
    return ('<span style="display:inline-block;padding:1px 8px;border-radius:3px;'
            'background:{};color:#fff;font-weight:600;font-size:0.85em;">{}</span>').format(color, text)


def chapter_heading(n, status):
    """Chapter heading with anchor, e.g. '## 5  Noise Evaluation  [PASS]'."""
    return '## <a id="item{0}"></a>{0}&ensp;{1}&ensp;{2}\n'.format(n, ITEM_TITLES.get(n, 'Item {}'.format(n)),
                                                                    badge(status))


def _fmt_utc(s):
    try:
        return datetime.datetime.strptime(s, '%m_%d_%Y_%H_%M_%S').strftime('%Y-%m-%d %H:%M:%S')
    except (TypeError, ValueError):
        return str(s)


def _env_label(env):
    return {'Warm': 'Warm (RT)', 'Cold': 'Cold (LN2)'}.get(env, str(env))


def _parse_note(note):
    """'Bottom_HWDB=..,Bottom_FEMB=..,Top_..' -> {'Bottom': {...}, 'Top': {...}}; None if not that format."""
    pos = {}
    for part in str(note).split(','):
        if '=' not in part or '_' not in part.split('=', 1)[0]:
            return None
        key, val = part.split('=', 1)
        side, field = key.split('_', 1)
        pos.setdefault(side.strip(), {})[field.strip()] = val.strip()
    return pos or None


def _link(v):
    return '[link]({})'.format(v) if str(v).startswith('http') else str(v)


def report_header(title, femb_name, slot, logs, status):
    """Document title, test information block and hardware table."""
    out = ['# FEMB QC Report: {}\n'.format(title), '\n']
    out.append('| Parameter | Value | Parameter | Value |\n|---|---|---|---|\n')
    out.append('| **FEMB ID** | {} | **Result** | {} |\n'.format(femb_name, badge(status)))
    out.append('| **Slot** | {} | **Environment** | {} |\n'.format(slot, _env_label(logs.get('env', ''))))
    out.append('| **Tester** | {} | **Test date (UTC)** | {} |\n'.format(logs.get('tester', ''),
                                                                    _fmt_utc(logs.get('UTC_Date', ''))))
    out.append('| **Test fixture** | {} | **Report generated** | {} |\n\n'.format(
        logs.get('toytpc', ''), datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))

    note = logs.get('note', '')
    pos = _parse_note(note)
    if pos:
        fields = []
        for d in pos.values():
            for f in d:
                if f not in fields:
                    fields.append(f)
        out.append('**Hardware**\n\n')
        out.append('| Position | ' + ' | '.join(fields) + ' |\n')
        out.append('|---' * (len(fields) + 1) + '|\n')
        for side, d in pos.items():
            out.append('| {} | '.format(side) + ' | '.join(_link(d.get(f, '')) for f in fields) + ' |\n')
        out.append('\n')
    elif note:
        out.append('**Note:** {}\n\n'.format(note))
    return ''.join(out)


def item_summary_table(rows, with_remarks=False):
    """rows: list of (n, status, link, remarks). link may be '#itemN' or a file name."""
    out = ['## Test Summary\n\n']
    if with_remarks:
        out.append('| No. | Test item | Result | Remarks |\n|---|---|---|---|\n')
    else:
        out.append('| No. | Test item | Result |\n|---|---|---|\n')
    for n, status, link, remarks in rows:
        name = ITEM_TITLES.get(n, 'Item {}'.format(n))
        name = '[{}]({})'.format(name, link) if link else name
        if with_remarks:
            out.append('| {} | {} | {} | {} |\n'.format(n, name, badge(status), remarks or ''))
        else:
            out.append('| {} | {} | {} |\n'.format(n, name, badge(status)))
    out.append('\n')
    return ''.join(out)


def _git_rev():
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        return subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'], cwd=here,
                                       stderr=subprocess.DEVNULL, timeout=5).decode().strip()
    except Exception:
        return ''


def report_footer():
    rev = _git_rev()
    return ('\n---\n\n<sub>Generated {} by BNL CE FEMB QC software{} &middot; Made by Lingyun Ke</sub>\n'
            .format(datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
                    ' (rev {})'.format(rev) if rev else ''))
