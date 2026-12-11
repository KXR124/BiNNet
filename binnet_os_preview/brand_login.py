"""Prepare a branded copy of xrdp.ini, preserving service/security settings."""
from pathlib import Path
import re
import sys

source = Path(sys.argv[1] if len(sys.argv) > 1 else '/etc/xrdp/xrdp.ini')
output = Path(__file__).resolve().parent / 'xrdp.binnet.ini'
blocks = re.split(r'(?m)(?=^\s*\[[^\]\n]+\]\s*$)', source.read_text())
settings = {
    'ls_title': 'biNNet Central Server',
    'ls_top_window_bg_color': '0b1520',
    'ls_bg_color': 'f0f0f0',
    'ls_logo_filename': '/usr/share/xrdp/binnet-logo.bmp',
    'ls_logo_transform': 'scale',
    'ls_logo_width': '250', 'ls_logo_height': '110',
    'ls_logo_x_pos': '55', 'ls_logo_y_pos': '35',
    'ls_width': '360', 'ls_height': '315',
    'ls_label_x_pos': '30', 'ls_label_width': '76',
    'ls_input_x_pos': '110', 'ls_input_width': '220', 'ls_input_y_pos': '155',
    'ls_btn_ok_x_pos': '150', 'ls_btn_ok_y_pos': '265',
    'ls_btn_cancel_x_pos': '245', 'ls_btn_cancel_y_pos': '265',
    'autorun': 'Xorg',
}


def set_value(block, key, value):
    pattern = rf'(?mi)^[ \t]*{re.escape(key)}[ \t]*=.*$'
    if re.search(pattern, block):
        return re.sub(pattern, lambda _: f'{key}={value}', block)
    return block.rstrip() + f'\n{key}={value}\n\n'


out = []
found = set()
for block in blocks:
    header = re.search(r'(?m)^\s*\[([^\]\n]+)\]\s*$', block)
    if not header:
        out.append(block)
        continue
    section = header.group(1).lower()
    if section == 'globals':
        for key, value in settings.items():
            block = set_value(block, key, value)
        found.add(section)
    elif section == 'xorg':
        block = set_value(block, 'name', 'biNNet OS')
        block = set_value(block, 'username', 'ask')
        block = set_value(block, 'password', 'ask')
        found.add(section)
    elif re.search(r'(?mi)^\s*lib\s*=', block):
        continue  # Other connection profiles are not needed in this preview.
    out.append(block)
if found != {'globals', 'xorg'}:
    raise SystemExit('Expected [Globals] and [Xorg] not found. No config generated.')
output.write_text('\n'.join(out))
print(f'Prepared {output}; original configuration unchanged.')
