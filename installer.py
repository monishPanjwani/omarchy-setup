#!/usr/bin/env python3
"""Portable personal setup for Omarchy 4.5's Lua/Quickshell desktop."""
import argparse
import base64
import datetime
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile

PAYLOAD_B64 = ''  # Replaced by build.py in the standalone distribution.
PAYLOAD_SHA256 = ''
APPS = ['brave-origin-bin', 'visual-studio-code-bin', 'intellij-idea-oss',
        'tailscale', 'libpulse']
TOOLS = ['node', 'gh', 'uv', 'codex', 'antigravity-cli', 'opencode', 'java']
AUDIO_ID, OSD_ID = 'mysetup.audio', 'mysetup.osd'
OMACAST_ID = 'typecraft.omacast'


def payload_files():
    packed = base64.b64decode(PAYLOAD_B64, validate=True)
    if hashlib.sha256(packed).hexdigest() != PAYLOAD_SHA256:
        raise RuntimeError('Embedded files failed their integrity check.')
    result = {}
    with tarfile.open(fileobj=io.BytesIO(packed), mode='r:gz') as archive:
        for entry in archive:
            name = PurePosixPath(entry.name)
            if name.is_absolute() or '..' in name.parts or not entry.isfile():
                raise RuntimeError('Unexpected embedded archive member: ' + entry.name)
            result[str(name)] = (archive.extractfile(entry).read(), entry.mode & 0o777)
    return result


def managed_block(original, name, content):
    start, end = '-- BEGIN mysetup ' + name, '-- END mysetup ' + name
    pattern = re.compile(re.escape(start) + r'\n.*?' + re.escape(end) + r'\n?', re.S)
    stripped = pattern.sub('', original).rstrip()
    return stripped + '\n\n' + start + '\n' + content.rstrip() + '\n' + end + '\n'


def choose_monitors(monitors):
    internal = next((m for m in monitors if m['name'].startswith(('eDP', 'LVDS', 'DSI'))), None)
    external = next((m for m in monitors if m is not internal), None)
    primary = external or internal or next(iter(monitors), None)
    return primary, internal


def binding_text(source, home, monitors):
    primary, internal = choose_monitors(monitors)
    script = shlex.quote(str(home / '.config/omarchy/scripts/volume-150'))
    # Rebuild only command literals, using Lua/JSON quoted strings for arbitrary usernames.
    pattern = r'"(?:[^"\\]|\\.)*volume-150 ([^"\\\n]+)"'
    source = re.sub(pattern, lambda m: json.dumps(script + ' ' + m[1], ensure_ascii=False), source)
    for modifier, old, label, monitor in [('SUPER', 'HDMI-A-1', 'Acer', primary),
                                           ('ALT', 'eDP-1', 'Laptop', internal)]:
        old_line = f'bind_monitor_workspaces("{modifier}", "{old}", "{label}")'
        replacement = (f'bind_monitor_workspaces("{modifier}", {json.dumps(monitor["name"])}, '
                       f'{json.dumps(label if monitor["name"] == old else monitor["name"])})') if monitor else '-- No matching connected display for ' + modifier + ' workspaces.'
        call_pattern = r'^bind_monitor_workspaces\("' + modifier + r'",.*\)$'
        if re.search(call_pattern, source, re.M):
            source = re.sub(call_pattern, lambda _: replacement, source, flags=re.M)
        else:
            comment = '-- No matching connected display for ' + modifier + ' workspaces.'
            source = source.replace(comment, replacement) if comment in source else source + '\n' + replacement + '\n'
    return source


def monitor_text(monitors):
    lines = ['-- Personal monitor preferences; unsupported modes retain preferred mode.',
             'hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })']
    for m in monitors:
        # Reuse the original panel preferences only for the original monitor models.
        description = m.get('description', '')
        original = ('0x1521' in description or 'EK240Y P6' in description)
        if not original:
            continue
        modes = m.get('availableModes', [])
        mode = next((v for v in modes if v.startswith('1920x1080@144')), 'preferred')
        laptop = m['name'].startswith('eDP')
        lines.append('hl.monitor({ output = %s, mode = %s, position = %s, scale = %s })' %
                     (json.dumps(m['name']), json.dumps(mode), json.dumps('auto-left' if laptop else 'auto'),
                      '1.5' if laptop else '1.25'))
    return '\n'.join(lines) + '\n'


class Installer:
    def __init__(self, args, home=None, files=None):
        self.args = args
        self.home = Path(home) if home else Path.home()
        self.config = self.home / '.config'
        self.files = payload_files() if files is None else files
        self.backup_dir = self.home / '.local/state/omarchy/personal-setup-backups' / datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        self.saved = {}
        self.failures = []
        self.monitors = []
        self.log = []

    def note(self, text):
        print(text, flush=True)
        self.log.append(text)

    def run(self, argv, optional=False, capture=False):
        self.note('$ ' + shlex.join(map(str, argv)))
        result = subprocess.run(list(map(str, argv)), text=True, capture_output=capture)
        if result.returncode:
            if optional:
                self.failures.append(shlex.join(map(str, argv)))
            else:
                raise RuntimeError('Command failed: ' + shlex.join(map(str, argv)))
        return result

    def checkpoint(self):
        self.backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        (self.backup_dir / 'manifest.json').write_text(json.dumps(self.saved, indent=2) + '\n')

    def backup(self, path, root=False):
        path = Path(path)
        if str(path) in self.saved:
            return
        self.backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        destination = self.backup_dir / ('saved-' + str(len(self.saved)))
        present = path.exists() or path.is_symlink()
        if present:
            if root:
                self.run(['sudo', 'cp', '-a', '--', path, destination])
            elif path.is_symlink():
                destination.symlink_to(os.readlink(path))
            elif path.is_dir():
                shutil.copytree(path, destination, symlinks=True)
            else:
                shutil.copy2(path, destination)
        self.saved[str(path)] = {'existed': present, 'backup': destination.name, 'root': root}
        self.checkpoint()

    def write(self, path, data, mode=0o644, root=False):
        path = Path(path)
        self.backup(path, root)
        if isinstance(data, str):
            data = data.encode()
        if root:
            with tempfile.NamedTemporaryFile() as temporary:
                temporary.write(data)
                temporary.flush()
                self.run(['sudo', 'install', '-D', '-m', oct(mode)[2:], temporary.name, path])
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.is_symlink():
                path.unlink()
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
                temporary.write(data)
                temp_path = Path(temporary.name)
            temp_path.chmod(mode)
            temp_path.replace(path)

    def replace_tree(self, path, prefix):
        path = Path(path)
        self.backup(path)
        if path.is_symlink():
            path.unlink()
        elif path.exists():
            shutil.rmtree(path)
        path.mkdir(parents=True)
        for name, (data, mode) in self.files.items():
            if name.startswith(prefix + '/'):
                dest = path / name[len(prefix) + 1:]
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                dest.chmod(mode)

    def read(self, name):
        return self.files[name][0].decode()

    def preflight(self):
        for command in ['omarchy', 'hyprctl', 'omarchy-shell', 'pacman']:
            if not shutil.which(command):
                raise RuntimeError('Missing requirement: ' + command)
        omarchy_path = Path(os.environ.get('OMARCHY_PATH', '/usr/share/omarchy'))
        if not (omarchy_path / 'default/hypr/bootstrap.lua').is_file() or not (omarchy_path / 'shell/shell.qml').is_file():
            raise RuntimeError('Requires the Lua/Quickshell edition of Omarchy (4.5). Upgrade the target first.')
        if not self.args.dry_run:
            if os.geteuid() == 0:
                raise RuntimeError('Run as your desktop user, without sudo. Privileged steps request sudo themselves.')
            self.run(['omarchy-shell', 'shell', 'ping'], capture=True)
            result = self.run(['hyprctl', '-j', 'monitors', 'all'], capture=True)
            self.monitors = json.loads(result.stdout)
            errors = self.run(['hyprctl', 'configerrors'], capture=True).stdout.strip()
            if errors:
                raise RuntimeError('Resolve existing Hyprland configuration errors before installing:\n' + errors)
            self.run(['omarchy', 'menu', 'keybindings', '--print'], capture=True)

    def install_packages(self):
        for pkg in APPS:
            if subprocess.run(['pacman', '-Q', '--', pkg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                continue
            in_repo = subprocess.run(['pacman', '-Si', '--', pkg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            self.run(['omarchy', 'pkg', 'add', pkg] if in_repo else ['omarchy', 'pkg', 'aur', 'add', pkg])
        self.run(['sudo', 'systemctl', 'enable', '--now', 'tailscaled.service'])
        if self.args.remove_unwanted:
            # No recursive dependency pruning: only the explicitly requested apps.
            for pkg in ['cliamp', 'moonlight-qt']:
                if subprocess.run(['pacman', '-Q', pkg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                    self.run(['sudo', 'pacman', '-R', '--noconfirm', '--', pkg])

    def install_clearwave(self):
        if os.uname().machine != 'x86_64':
            self.note('Skipping the x86_64 ClearWave build on this architecture.')
            return
        data = Path(os.environ.get('XDG_DATA_HOME') or self.home / '.local/share')
        config = Path(os.environ.get('XDG_CONFIG_HOME') or self.config)
        binary = data / 'clearwave/clearwave'
        for name, (content, mode) in self.files.items():
            if name.startswith('clearwave/app/'):
                self.write(data / 'clearwave' / name.removeprefix('clearwave/app/'), content, mode)
            elif name.startswith('clearwave/tray/'):
                self.write(data / 'icons/hicolor/scalable/status' / Path(name).name, content)
        # Use the same desktop-entry escaping as ClearWave's native installer.
        command = str(binary).replace('%', '%%')
        command = ''.join('\\' + c if c in '\\"`$' else c for c in command).replace('\\', '\\\\')
        prefix = '/usr/bin/env ' if '%' in str(binary) else ''
        entry = self.read('clearwave/clearwave.desktop').replace(
            'Exec=clearwave open', f'Exec={prefix}"{command}" open')
        self.write(data / 'applications/clearwave.desktop', entry)
        settings = config / 'clearwave/settings.json'
        fresh = not settings.exists() and not settings.is_symlink()
        login = config / 'autostart/clearwave.desktop'
        enable = fresh and json.loads(self.read('clearwave/login.json')) and not login.exists()
        self.backup(login)
        self.run(['env', '-u', 'APPIMAGE', f'XDG_CONFIG_HOME={config}', binary,
                  'autostart', 'enable' if enable else 'repair'])
        if fresh:
            self.write(settings, self.read('clearwave/settings.json'), 0o600)

    def install_files(self):
        theme = self.config / 'omarchy/themes/custom'
        self.replace_tree(theme, 'theme')
        wallpapers = self.home / 'data/wallpaper'
        if wallpapers.is_symlink():
            self.note('Using the existing wallpaper directory link: ' + str(wallpapers))
        wallpapers.mkdir(parents=True, exist_ok=True)
        for name, (data, mode) in self.files.items():
            if name.startswith('wallpapers/'):
                target = wallpapers / name.split('/', 1)[1]
                if target.exists() and target.read_bytes() == data:
                    continue
                self.write(target, data, mode)
        (theme / 'backgrounds').symlink_to(wallpapers, target_is_directory=True)
        self.replace_tree(self.config / 'omarchy/themes/outpost', 'outpost')
        for plugin, prefix in [(AUDIO_ID, 'audio'), (OSD_ID, 'osd')]:
            self.replace_tree(self.config / 'omarchy/plugins' / plugin, prefix)
            manifest = self.config / 'omarchy/plugins' / plugin / 'manifest.json'
            info = json.loads(manifest.read_text())
            info['id'] = plugin
            manifest.write_text(json.dumps(info, indent=2) + '\n')
        self.write(self.config / 'omarchy/scripts/volume-150', self.files['volume'][0], 0o755)
        source = binding_text(self.read('bindings.lua'), self.home, self.monitors)
        # Replaces these stock shortcuts: browser/file-manager/editor/clipboard,
        # background picker, number workspaces, and ordinary/precise volume keys.
        self.write(self.config / 'hypr/bindings.lua', source)
        self.write(self.config / 'hypr/input.lua', self.read('input.lua'))
        self.install_omacast()
        monitor_path = self.config / 'hypr/monitors.lua'
        previous = monitor_path.read_text() if monitor_path.exists() else ''
        self.write(monitor_path, managed_block(previous, 'monitors', monitor_text(self.monitors)))
        kitty = self.config / 'kitty/kitty.conf'
        previous = kitty.read_text() if kitty.exists() else ''
        previous = re.sub(r'(?m)^font_size\s+.*\n?', '', previous)
        self.write(kitty, previous.rstrip() + '\nfont_size 9.0\n')
        style = self.config / 'omarchy/shell.toml'
        previous = style.read_text() if style.exists() else ''
        if '[font]' not in previous:
            previous = previous.rstrip() + '\n\n[font]\nbase-size = 12\n'
        else:
            # Keep unrelated user sections while updating just [font].base-size.
            match = re.search(r'(?ms)^\[font\]\n(.*?)(?=^\[|\Z)', previous)
            section = match.group(0)
            if re.search(r'(?m)^base-size\s*=', section):
                section = re.sub(r'(?m)^base-size\s*=.*$', 'base-size = 12', section)
            else:
                section += 'base-size = 12\n'
            previous = previous[:match.start()] + section + previous[match.end():]
        bar_section = re.search(r'(?ms)^\[bar\]\n(.*?)(?=^\[|\Z)', previous)
        if bar_section:
            cleaned = re.sub(r'(?m)^background(?:-alpha)?\s*=.*\n?', '', bar_section.group(0))
            previous = previous[:bar_section.start()] + cleaned + previous[bar_section.end():]
        self.write(style, previous)
        self.write(self.config / 'omarchy/defaults/agent', 'codex\n')
        # Preserve other target plugins and settings; import the personal layout.
        shell_path = self.config / 'omarchy/shell.json'
        self.backup(shell_path)
        state = json.loads(shell_path.read_text()) if shell_path.exists() else {'version': 1}
        personal = json.loads(self.read('shell.json'))
        for field in ['bar', 'dock', 'idle']:
            state[field] = personal[field]
        for section in state['bar']['layout'].values():
            for widget in section:
                if widget['id'] == 'monish.audio':
                    widget['id'] = AUDIO_ID
        plugins = state.get('plugins', [])
        state['plugins'] = [p for p in plugins if (p.get('id') if isinstance(p, dict) else p) not in ['monish.osd', OSD_ID, OMACAST_ID]] + [{'id': OSD_ID}, {'id': OMACAST_ID}]
        disabled = set(state.get('disabledPlugins', []))
        disabled.add('omarchy.osd')
        for manifest in (self.config / 'omarchy/plugins').glob('*/manifest.json'):
            data = json.loads(manifest.read_text())
            if data.get('omarchy', {}).get('clonedFrom') == 'omarchy.osd' and data['id'] != OSD_ID:
                disabled.add(data['id'])
        disabled.discard(OSD_ID)
        disabled.discard(AUDIO_ID)
        disabled.discard(OMACAST_ID)
        state['disabledPlugins'] = sorted(disabled)
        state['cloneSourceRestores'] = list(dict.fromkeys(state.get('cloneSourceRestores', []) + [OSD_ID]))
        self.write(shell_path, json.dumps(state, indent=2) + '\n')
        launcher = '[Desktop Entry]\nType=Application\nName=Tailscale\nExec=omarchy-launch-webapp "https://login.tailscale.com/admin/machines"\nIcon=tailscale\nTerminal=false\n'
        self.write(self.home / '.local/share/applications/Tailscale.desktop', launcher)

    def install_omacast(self):
        # Bundle the plugin source/license, never histories or account settings.
        main = self.config / 'hypr/hyprland.lua'
        if not main.is_file():
            raise RuntimeError('Missing user hypr/hyprland.lua; start an Omarchy session first.')
        previous = main.read_text()
        previous = re.sub(r'(?m)^\s*require\([\"\']hypr\.omacast[\"\']\)\s*\n?', '', previous)
        self.replace_tree(self.config / 'omarchy/plugins' / OMACAST_ID, 'omacast')
        self.write(self.config / 'hypr/omacast.lua', self.read('omacast.lua'))
        self.write(main, managed_block(previous, 'omacast', 'require("hypr.omacast")'))
        cli = self.home / '.local/bin/omacast'
        self.backup(cli)
        cli.parent.mkdir(parents=True, exist_ok=True)
        if cli.exists() or cli.is_symlink():
            cli.unlink()
        cli.symlink_to(self.config / 'omarchy/plugins' / OMACAST_ID / 'bin/omacast')

    def setup_superwhisper(self):
        backend = self.config / 'omarchy/defaults/dictation'
        installed = shutil.which('superwhisper')
        if self.args.skip_packages and not installed:
            self.note('Superwhisper is absent. Install it and rerun to activate the dictation shortcuts.')
            return
        for path in [backend, self.config / 'superwhisper/preferences.json',
                     self.config / 'superwhisper/shortcuts.lua']:
            self.backup(path)
        selected = backend.is_file() and backend.read_text().strip() == 'superwhisper'
        if not self.args.skip_packages and (not installed or not selected):
            self.run(['omarchy', 'install', 'dictation', 'superwhisper', '--background'])
        elif not selected:
            self.run(['omarchy', 'dictation', 'use', 'superwhisper'])

        saved = json.loads(self.read('superwhisper-shortcuts.json'))
        # Enable the desired recording shortcut before clearing the other one.
        for key in sorted(('toggle', 'hold'), key=lambda key: not saved[key]):
            self.run(['superwhisper', 'shortcuts', 'set', key, saved[key] or 'none'], capture=True)
        self.run(['superwhisper', 'shortcuts', 'apply'], capture=True)

    def setup_tools_and_editor(self):
        # Preserve other tool declarations in the supported global config file.
        import tomllib
        mise_path = self.config / 'mise/config.toml'
        text = mise_path.read_text() if mise_path.exists() else ''
        match = re.search(r'(?ms)^\[tools\]\n(.*?)(?=^\[|\Z)', text)
        if match:
            section = match.group(0)
            if re.search(r'(?m)^java\s*=', section):
                section = re.sub(r'(?m)^java\s*=.*$', 'java = "latest"', section)
            else:
                section += '\njava = "latest"\n'
            text = text[:match.start()] + section + text[match.end():]
        else:
            text += '\n[tools]\njava = "latest"\n'
        tomllib.loads(text)  # Refuse invalid/duplicate TOML before writing.
        self.write(mise_path, text)
        if not self.args.skip_packages:
            for tool in TOOLS:
                self.run(['mise', 'install', tool], optional=True)
        if self.args.skip_editor or not shutil.which('code'):
            self.note('Skipping VS Code configuration/extensions (--skip-editor or code unavailable).')
            return
        settings = self.config / 'Code/User/settings.json'
        # JSONC is edited one property at a time, preserving comments and other settings.
        text = settings.read_text() if settings.exists() else '{}\n'
        for key, value in json.loads(self.read('editor-settings.json')).items():
            pattern = re.compile(r'("' + re.escape(key) + r'"\s*:\s*)("(?:\\.|[^"\\])*"|true|false|null|-?\d+(?:\.\d+)?)')
            if pattern.search(text):
                text = pattern.sub(lambda m: m[1] + json.dumps(value), text, count=1)
            else:
                opening = text.find('{')
                if opening < 0:
                    raise RuntimeError('Cannot edit VS Code settings: no JSON object.')
                text = text[:opening+1] + '\n  ' + json.dumps(key) + ': ' + json.dumps(value) + ',' + text[opening+1:]
        self.write(settings, text)
        for profile in json.loads(self.read('profiles.json')):
            argv = ['code', '--profile', profile['name']]
            for extension in profile['extensions']:
                argv += ['--install-extension', extension]
            if profile['extensions']:
                self.run(argv, optional=True)
        # Settings and keybindings for profiles intentionally contain no credentials or absolute project paths.
        storage = self.config / 'Code/User/globalStorage/storage.json'
        if storage.exists():
            registry = json.loads(storage.read_text()).get('userDataProfiles', [])
            for profile in json.loads(self.read('profiles.json')):
                entry = next((e for e in registry if e['name'] == profile['name']), None)
                if entry and '/' not in entry['location']:
                    self.write(self.config / 'Code/User/profiles' / entry['location'] / 'settings.json', json.dumps(profile['settings'], indent=2) + '\n')

    def hardware(self):
        product_path = Path('/sys/class/dmi/id/product_name')
        product = product_path.read_text().strip() if product_path.exists() else ''
        same_asus = 'FX506HF' in product
        wifi_match = any(p.resolve().name == 'mt7921e' for p in Path('/sys/bus/pci/devices').glob('*/driver/module'))
        if wifi_match:
            for name in ['etc/modprobe.d/mt7921e.conf', 'etc/udev/rules.d/50-mt7921-pm.rules',
                         'etc/NetworkManager/conf.d/default-wifi-powersave-on.conf', 'etc/iwd/main.conf']:
                self.write('/' + name, self.read('hardware/' + name), root=True)
            if same_asus:
                self.write('/etc/limine-entry-tool.d/99-asus-tuf-fix.conf', self.read('hardware/etc/limine-entry-tool.d/99-asus-tuf-fix.conf'), root=True)
            service = '''[Unit]
Description=Personal MT7921 Wi-Fi suspend workaround
Before=sleep.target
StopWhenUnneeded=yes
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/bin/modprobe -r mt7921e
ExecStop=/usr/bin/modprobe mt7921e
[Install]
WantedBy=sleep.target
'''
            self.write('/etc/systemd/system/mysetup-mt7921-sleep.service', service, root=True)
            self.run(['sudo', 'systemctl', 'daemon-reload'])
            self.run(['sudo', 'systemctl', 'enable', 'mysetup-mt7921-sleep.service'])
        else:
            self.note('No MT7921e driver detected; skipped the MediaTek-specific fixes.')
        if same_asus:
            self.run(['omarchy', 'pkg', 'add', 'supergfxctl'])
            for name in ['etc/supergfxd.conf', 'etc/modprobe.d/supergfxd.conf', 'etc/systemd/system/supergfxd.service.d/delay-start.conf']:
                self.write('/' + name, self.read('hardware/' + name), root=True)
            self.run(['sudo', 'systemctl', 'daemon-reload'])
            # Enable for the next boot; changing GPU mode during installation can kill the session.
            self.run(['sudo', 'systemctl', 'enable', 'supergfxd.service'])
            self.note('Matching ASUS laptop: Integrated-mode preferences installed for next boot.')
            for unit in ['nvidia-suspend.service', 'nvidia-resume.service', 'nvidia-hibernate.service']:
                if (Path('/usr/lib/systemd/system') / unit).exists():
                    self.run(['sudo', 'systemctl', 'enable', unit])
        else:
            self.note('Different laptop model; retained its GPU configuration.')
        if wifi_match or same_asus:
            self.run(['sudo', 'limine-mkinitcpio'])
        if self.args.nvidia_580 and not self.args.skip_packages:
            self.proprietary_nvidia()

    def proprietary_nvidia(self, pci_root=Path('/sys/bus/pci/devices')):
        supported = json.loads(self.read('nvidia-supported.json'))['devices']
        devices = []
        for device in pci_root.iterdir():
            vendor, kind, ident = device / 'vendor', device / 'class', device / 'device'
            if vendor.exists() and kind.exists() and ident.exists():
                if vendor.read_text().strip() == '0x10de' and kind.read_text().strip().startswith('0x03'):
                    devices.append(ident.read_text().strip().removeprefix('0x').lower())
        if not devices:
            self.note('No NVIDIA display device detected; no NVIDIA packages will be installed.')
            return
        unknown = [ident for ident in devices if ident not in supported]
        if unknown:
            self.note('Proprietary 580 compatibility is not established for PCI IDs ' + ', '.join(unknown) +
                      '. Existing drivers retained; Blackwell/newer GPUs require open modules.')
            return
        self.note('Compatible NVIDIA GPU: ' + '; '.join('/'.join(supported[i]) for i in devices))
        already = subprocess.run(['pacman', '-Q', 'nvidia-580xx-dkms', 'nvidia-580xx-utils'],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        if already:
            self.note('Proprietary NVIDIA 580xx is already installed; no driver replacement needed.')
            return
        script = self.backup_dir / 'switch-nvidia-proprietary.sh'
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(self.read('nvidia-migration.sh'))
        self.run(['bash', script, '--install'])

    def install_maintenance_files(self):
        folder = self.home / 'data/omarchy-setup'
        for name, (data, mode) in self.files.items():
            if name.startswith('maintenance/'):
                self.write(folder / name.split('/', 1)[1], data, mode)
            else:
                self.write(folder / 'assets' / name, data, mode)
        # The portable copy is real; Work points to it so rebuilds never leave a stale copy.
        origin = Path(__file__).resolve()
        target = folder / 'omarchy-my-setup.py'
        if origin != target:
            self.write(target, origin.read_bytes(), 0o755)
        for alias, destination in [(self.home / 'Work/omarchy-my-setup.py', target),
                                   (self.home / 'data/omarchy-my-setup.py', target),
                                   (self.home / 'Work/omarchy-personal-setup', folder)]:
            self.backup(alias)
            alias.parent.mkdir(parents=True, exist_ok=True)
            if alias.is_symlink():
                alias.unlink()
            elif alias.is_dir():
                shutil.rmtree(alias)
            elif alias.exists():
                alias.unlink()
            alias.symlink_to(destination, target_is_directory=destination == folder)
        self.write(folder / 'SHA256SUMS', hashlib.sha256(target.read_bytes()).hexdigest() + '  omarchy-my-setup.py\n')
        if 'manifest.json' in self.files:
            self.write(folder / 'payload-manifest.json', self.files['manifest.json'][0])
        skill = self.home / '.codex/skills/omarchy'
        if any(n.startswith('skill/') for n in self.files):
            self.replace_tree(skill, 'skill')


    def dns(self):
        # Global DNS files only: leave existing connection profiles and credentials untouched.
        for name in ['etc/NetworkManager/conf.d/20-omarchy-dns.conf', 'etc/systemd/resolved.conf']:
            self.write('/' + name, self.read('hardware/' + name), root=True)
        self.run(['sudo', 'systemctl', 'restart', 'systemd-resolved.service'])
        self.run(['sudo', 'nmcli', 'general', 'reload', 'conf,dns-full'])

    def apply(self):
        self.run(['omarchy-shell', 'shell', 'rescanPlugins'])
        self.run(['hyprctl', 'reload'])
        errors = self.run(['hyprctl', 'configerrors'], capture=True).stdout.strip()
        if errors:
            # Restore the compositor files and any saved dictation integration.
            for rel in ['hypr/bindings.lua', 'hypr/input.lua', 'hypr/monitors.lua',
                        'hypr/hyprland.lua', 'hypr/omacast.lua', 'superwhisper/shortcuts.lua',
                        'superwhisper/preferences.json', 'omarchy/defaults/dictation']:
                path = str(self.config / rel)
                if path in self.saved:
                    restore_one(path, self.saved[path], self.backup_dir)
            self.run(['hyprctl', 'reload'])
            self.run(['hyprctl', 'configerrors'], capture=True)
            raise RuntimeError('Hyprland rejected the new configuration; previous Hyprland files restored.\n' + errors)
        self.run(['xdg-settings', 'set', 'default-web-browser', 'brave-origin.desktop'], optional=True)
        for mime in ['text/html', 'x-scheme-handler/http', 'x-scheme-handler/https']:
            self.run(['xdg-mime', 'default', 'brave-origin.desktop', mime], optional=True)
        self.run(['omarchy', 'theme', 'set', 'custom'])
        self.run(['omarchy', 'theme', 'bg', 'set', self.home / 'data/wallpaper/dark-abstract.png'])
        self.run(['omarchy', 'restart', 'shell'])
        errors = self.run(['hyprctl', 'configerrors'], capture=True).stdout.strip()
        if errors:
            raise RuntimeError('Configuration errors after applying the theme:\n' + errors)

    def execute(self):
        self.preflight()
        self.note('Personal setup: Ayu theme + bundled wallpapers, bar, input, shortcuts, 150% audio, Outpost.')
        self.note('Omacast: bundled plugin and CLI, default launcher, emoji, clipboard, theme, wallpaper and menu shortcuts.')
        toggle = json.loads(self.read('superwhisper-shortcuts.json'))['toggle']
        self.note(f'Superwhisper: hold Pause to talk, release to stop. Recording toggle: {toggle or "disabled"}.')
        if not self.args.skip_packages:
            self.note('ClearWave: bundled x86_64 RNNoise build and saved microphone login preferences.')
        self.note('Apps: ' + ', '.join(APPS) + '; mise tools: ' + ', '.join(TOOLS))
        self.note('VS Code profiles: NodeJs, FrontEnd, Python, with curated settings and their extension lists.')
        self.note('Hardware: automatic matching only. Proprietary NVIDIA 580 preference: ' + str(self.args.nvidia_580 and not self.args.skip_hardware and not self.args.skip_packages))
        self.note('App removal: ' + str(self.args.remove_unwanted) + '; DNS configuration: ' + str(not self.args.skip_dns))
        self.note('Accounts, private keys, Git identity, network credentials, and project data are not included.')
        if self.args.dry_run:
            self.note('Dry run: no configuration, package, service, or session changes were made.')
            return 0
        self.backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        (self.backup_dir / 'packages-before.txt').write_text(subprocess.check_output(['pacman', '-Q'], text=True))
        # Snapshot preferences affected indirectly by theme/application commands, too.
        for rel in ['mimeapps.list', 'Code/User/settings.json', 'omarchy/shell.json', 'omarchy/shell.toml',
                    'foot/foot.ini', 'alacritty/alacritty.toml', 'ghostty/config', 'kitty/kitty.conf']:
            self.backup(self.config / rel)
        for rel in ['theme', 'theme.name', 'background']:
            self.backup(self.home / '.local/state/omarchy/current' / rel)
        try:
            if not self.args.skip_packages:
                self.install_packages()
                self.install_clearwave()
            self.install_files()
            self.setup_superwhisper()
            self.install_maintenance_files()
            self.setup_tools_and_editor()
            if not self.args.skip_dns:
                self.dns()
            if not self.args.skip_hardware:
                self.hardware()
            self.apply()
        finally:
            self.checkpoint()
            (self.backup_dir / 'install.log').write_text('\n'.join(self.log) + '\n')
            self.note('Backup: ' + str(self.backup_dir))
        if self.failures:
            self.note('Setup applied, but these commands need attention:\n' + '\n'.join(self.failures))
            return 1
        self.note('Setup complete. Sign into your apps and Tailscale separately. Hardware changes may require a reboot.')
        return 0


def restore_one(path, record, directory):
    target = Path(path)
    prefix = ['sudo'] if record['root'] else []
    if target.exists() or target.is_symlink():
        subprocess.run(prefix + ['rm', '-rf', '--', str(target)], check=True)
    if record['existed']:
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(prefix + ['cp', '-a', '--', str(directory / record['backup']), str(target)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true', help='Read requirements and show the plan; change nothing.')
    parser.add_argument('--skip-packages', action='store_true', help='Apply configuration without installing apps/tools.')
    parser.add_argument('--skip-editor', action='store_true', help='Skip VS Code settings and extensions.')
    parser.add_argument('--skip-hardware', action='store_true', help='Skip all ASUS/MediaTek hardware changes.')
    parser.add_argument('--skip-dns', action='store_true', help='Keep the destination DNS settings.')
    parser.add_argument('--remove-unwanted', action='store_true', help='Also remove Cliamp and Moonlight if installed.')
    parser.add_argument('--keep-gpu-driver', dest='nvidia_580', action='store_false', default=True, help='Keep the installed GPU driver instead of migrating supported NVIDIA GPUs to proprietary 580xx.')
    parser.add_argument('--nvidia-580', dest='nvidia_580', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--extract', type=Path, help='Extract embedded files for inspection, without installing.')
    parser.add_argument('--restore', type=Path, help='Restore backed-up files; packages, services and application accounts are not rolled back.')
    args = parser.parse_args()
    try:
        if args.extract:
            if args.extract.exists():
                raise RuntimeError('Extraction destination already exists; choose a new directory.')
            for name, (data, mode) in payload_files().items():
                dest = args.extract / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                dest.chmod(mode)
            print('Extracted files to', args.extract)
            return 0
        if args.restore:
            manifest = json.loads((args.restore / 'manifest.json').read_text())
            # Manifest is the user's own backup, not an untrusted downloaded restore plan.
            for path, record in reversed(list(manifest.items())):
                restore_one(path, record, args.restore)
            print('Files restored. Packages, enabled services, mise downloads, and extension installs are not rolled back.')
            print('Reload Hyprland and restart the Omarchy shell after reviewing restored settings.')
            return 0
        return Installer(args).execute()
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as error:
        print('ERROR:', error, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
