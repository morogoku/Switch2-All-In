"""Generate the EmulationStation menu from English. Never modify emulator settings."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
SYSTEM = BASE.parent
OUTPUT = SYSTEM / 'configs/emulationstation/es_features_switch2.cfg'
HOOK = Path('/boot/postshare.sh')
COMMAND = 'if [ -f /userdata/system/switch2/menu_language.py ]; then\n    /usr/bin/python3 /userdata/system/switch2/menu_language.py || true\nfi\n'
SCRIPT = ('#!/bin/bash\n# Switch2-All-In menu language\n' + COMMAND).encode()


def system_language():
    try:
        lang = subprocess.check_output(['batocera-settings-get', 'system.language'],
                                       text=True, timeout=3, stderr=subprocess.DEVNULL).strip()
        if lang:
            return lang
    except (OSError, subprocess.SubprocessError):
        pass
    conf = SYSTEM / 'batocera.conf'
    if conf.exists():
        for line in reversed(conf.read_text(encoding='utf-8-sig',errors='replace').splitlines()):
            key, _, value = line.partition('=')
            if key.strip() == 'system.language':
                return value.strip()
    return 'en'


def render(lang):
    code = re.split(r'[-_.@]', lang.strip().lower())[0]
    source = (BASE/'es_features_switch2.en.cfg').read_bytes()
    root = ET.fromstring(source)
    if root.tag != 'features' or not root.findall('emulator/feature'):
        raise ValueError('Invalid menu source')
    translations = json.loads((BASE/'menu-locales.json').read_text(encoding='utf-8'))
    if code not in translations:
        return 'en', source
    words = translations[code]
    for node in root.iter():
        if node.tag not in ('feature','choice'):
            continue
        for key in ('name','group','submenu','description'):
            text = node.get(key)
            if text and words.get(text):
                node.set(key, words[text])
    return code, b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding='utf-8') + b'\n'


def refresh():
    language, data = render(system_language())
    if OUTPUT.is_file() and OUTPUT.read_bytes() == data:
        return
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as out:
        temp = Path(out.name)
        out.write(data)
    try:
        temp.chmod(0o644)
        os.replace(temp, OUTPUT)
    finally:
        temp.unlink(missing_ok=True)
    print('[Switch 2] Menu language:',language)


def manage_hook(enable):
    # Only create a new file or remove our exact, unmodified file.
    if HOOK.is_symlink() or (HOOK.exists() and HOOK.read_bytes() != SCRIPT):
        raise SystemExit('Existing postshare.sh left untouched. See LEEME.txt.')
    if HOOK.exists() == enable:
        return
    entry = next((line.split() for line in Path('/proc/self/mountinfo').read_text().splitlines()
                  if line.split()[4] == '/boot'),None)
    if not entry:
        raise SystemExit('No separate /boot mount. Hook unchanged.')
    readonly = 'ro' in entry[5].split(',')
    if readonly:
        subprocess.run(['mount','-o','remount,rw','/boot'],check=True)
    try:
        if enable:
            with HOOK.open('xb') as f:
                f.write(SCRIPT)
                f.flush()
                os.fsync(f.fileno())
        elif HOOK.read_bytes() == SCRIPT:
            HOOK.unlink()
    finally:
        if readonly:
            subprocess.run(['mount','-o','remount,ro','/boot'],check=True)
    print('[Switch 2] Boot hook', 'enabled' if enable else 'removed')


if __name__ == '__main__':
    if len(sys.argv) == 1:
        refresh()
    elif sys.argv[1:] in (['--enable-boot'], ['--disable-boot']):
        manage_hook(sys.argv[1] == '--enable-boot')
    else:
        sys.exit('Usage: menu_language.py [--enable-boot | --disable-boot]')
