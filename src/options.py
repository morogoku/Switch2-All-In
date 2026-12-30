"""Batocera Switch 2 options. Apply only explicit overrides for one game."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
CONF = BASE.parent / 'batocera.conf'
MENU = BASE.parent / 'configs/emulationstation/es_features_switch2.cfg'

# Prefer the spelling and section already written by this emulator.
SETTINGS = {
    'Renderer': {
        'backend': 'backend', 'resolution': 'resolution_setup',
        'vsync': 'use_vsync vsync_mode', 'async_shaders': 'use_asynchronous_shaders',
        'astc': 'accelerate_astc astc_decode_mode astc_decoding_method',
        'gpu_accuracy': 'gpu_accuracy', 'aa': 'anti_aliasing',
        'filter': 'scaling_filter', 'aniso': 'max_anisotropy', 'ratio': 'aspect_ratio',
        'async_gpu': 'use_asynchronous_gpu_emulation', 'shader_backend': 'shader_backend',
        'fsr_quality': 'fsr_quality fsr2_quality fsr2_quality_mode',
        'astc_recompression': 'astc_recompression',
        'nvdec': 'nvdec_emulation nvdec_emulation_mode',
        'gpu_cache_gc': 'use_gpu_cache_gc gpu_cache_gc',
    },
    'System': {'language': 'language_index', 'region': 'region_index',
               'memory_layout': 'memory_layout_mode memory_layout'},
    'Core': {'multicore': 'use_multi_core'},
    'Cpu': {'cpu_accuracy': 'cpu_accuracy'},
    'Controls': {'docked': 'use_docked_mode docked_mode console_mode'},
    'UI': {'single_window': 'singleWindowMode single_window_mode',
           'user_profile': 'select_user_on_boot'},
}


def options(emu, rom):
    menu = ET.parse(MENU).getroot()
    entry = next((e for e in menu if e.get('name') == emu), None)
    if entry is None:
        raise ValueError('Unknown emulator: ' + emu)
    if not CONF.is_file():
        return {}
    raw = {}
    for line in CONF.read_text(encoding='utf-8-sig', errors='replace').splitlines():
        k, sep, v = line.rpartition('=')
        if sep:
            raw[k.strip()] = v.strip().lower()
    result = {}
    for feature in entry.findall('feature'):
        key = feature.get('value')
        value = raw.get('switch2.' + key)
        if rom:
            value = raw.get(f'switch2["{Path(rom).name}"].{key}', value)
        if value in (None, '', 'auto'):
            continue
        choices = {c.get('value') for c in feature.findall('choice')}
        if {'false','true'} <= choices:
            value = {'0':'false', '1':'true'}.get(value, value)
        elif {'0','1'} <= choices:
            value = {'false':'0','true':'1'}.get(value, value)
        if value in choices:
            result[key] = value
        else:
            print('[options] Ignoring invalid choice:', key, value)
    return result


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        out.write(data)
    try:
        if path.exists():
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


class Ini:
    """Preserve unrelated Qt entries including case, backslashes and comments."""
    def __init__(self, path):
        self.path = path
        self.raw = path.read_bytes() if path.exists() else b''
        self.lines = self.raw.decode('utf-8-sig').splitlines()
        self.values = {}
        self.positions = {}
        self.ends = {}
        group = ''
        for i, line in enumerate(self.lines):
            text = line.strip()
            if text.startswith('[') and text.endswith(']'):
                self.ends[group] = i
                group = text[1:-1]
            elif '=' in text and not text.startswith(('#',';')):
                name, value = text.split('=',1)
                key = group, name.strip()
                self.values[key] = value
                self.positions[key] = i
        self.ends[group] = len(self.lines)

    def update(self, changes):
        lines = list(self.lines)
        insertions = {}
        for (group,name), value in changes.items():
            pos = self.positions.get((group,name))
            if pos is not None:
                lines[pos] = None if value is None else name + '=' + value
            elif value is not None:
                insertions.setdefault(group, []).append(name + '=' + value)
        for group, items in sorted(insertions.items(), key=lambda p:self.ends.get(p[0],len(lines)), reverse=True):
            if group in self.ends:
                i = self.ends[group]
                lines[i:i] = items
            else:
                lines.extend(['', '[' + group + ']'] + items)
        nl = '\r\n' if b'\r\n' in self.raw else '\n'
        text = nl.join(line for line in lines if line is not None) + nl
        if self.path.exists() and self.path.read_bytes() != self.raw:
            raise RuntimeError('qt-config.ini changed during update')
        atomic(self.path, text.encode('utf-8-sig' if self.raw.startswith(b'\xef\xbb\xbf') else 'utf-8'))


def overrides(values, settings):
    result = {}
    def set_value(group, key, value):
        result[group, key] = value
        result[group, key + '\\default'] = 'false'

    for group, fields in SETTINGS.items():
        for option, names in fields.items():
            if option not in settings:
                continue
            aliases = names.split()
            target = next(((g,k) for k in aliases for g,n in values if n == k),
                          (group, aliases[0]))
            value = settings[option]
            if option == 'docked' and target[1] == 'use_docked_mode':
                value = 'true' if value == '1' else 'false'
            set_value(*target, value)
    for i in range(8):
        prefix = f'player_{i}_'
        option = f'p{i+1}_pad'
        if option in settings:
            set_value('Controls', prefix+'type', settings[option])
        if 'rumble' in settings:
            set_value('Controls', prefix+'vibration_enabled', settings['rumble'])
        if settings.get('inverse_button') == '1':
            for first, second in ('ab','xy'):
                a, b = [prefix+'button_'+c for c in (first,second)]
                va, vb = values.get(('Controls',a)), values.get(('Controls',b))
                if va and vb:
                    set_value('Controls',a,vb)
                    set_value('Controls',b,va)
    if 'rumble' in settings:
        set_value('Controls','vibration_enabled',settings['rumble'])
    return result


def restore(ini, journal):
    if not journal.exists():
        return
    if ini.exists():
        before = json.loads(journal.read_text(encoding='utf-8'))
        Ini(ini).update({(g,k):v for g,k,v in before})
    journal.unlink()


def clear_cache(user):
    cache = user / 'shader'
    # Never follow a redirected cache or touch shared data.
    if cache.is_symlink() or cache.resolve() != cache or os.path.ismount(cache):
        print('[options] Skipping redirected shader directory')
    elif cache.is_dir():
        print('[options] Clearing', cache)
        shutil.rmtree(cache)


def main(action, emu, rom=None):
    if emu not in ('eglantine','lichii','fritchii','hortensia','smileytatsu'):
        raise ValueError('Unexpected emulator ID')
    folder = BASE / 'data' / emu
    user = folder / 'user'
    ini = user / 'config/qt-config.ini'
    journal = folder / '.es-options.json'
    if action == 'fullscreen':
        print(options(emu,rom).get('switch2_fullscreen','1'))
        return
    if action not in ('prepare','pads','restore'):
        raise ValueError(action)
    restore(ini, journal)
    if action == 'restore':
        return
    settings = options(emu,rom)
    if settings.get('auto_pad','1') != '0':
        subprocess.run([sys.executable,str(BASE/'autopad.py'),emu], cwd=folder)
    if action == 'pads':
        return
    if settings.get('clear_shaders') == '1':
        clear_cache(user)
    cfg = Ini(ini)
    changes = overrides(cfg.values,settings)
    if changes:
        prior = [[g,k,cfg.values.get((g,k))] for g,k in changes]
        atomic(journal,json.dumps(prior).encode())
        cfg.update(changes)
    print('[options]',emu,settings)


if __name__ == '__main__':
    main(*sys.argv[1:])
