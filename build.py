#!/usr/bin/env python3
"""Build offline from repository assets; use --capture to snapshot live settings."""
from pathlib import Path
import argparse
import base64
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile


def publish_standalone(source, home, work, repository=None):
    """Publish a real file inside the repo; keep legacy links on its owning machine."""
    repository = Path(repository) if repository else home / 'data/omarchy-setup'
    output = repository / 'omarchy-my-setup.py'
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.is_symlink():
        raise RuntimeError('The repository installer must be a real file.')
    with tempfile.NamedTemporaryFile(mode='w', dir=output.parent, delete=False) as temporary:
        temporary.write(source)
        staged = Path(temporary.name)
    staged.chmod(0o755)
    staged.replace(output)
    if repository.resolve() == (home / 'data/omarchy-setup').resolve():
        for alias in [work / 'omarchy-my-setup.py', home / 'data/omarchy-my-setup.py', work / 'omarchy-personal-setup']:
            target = repository if alias.name == 'omarchy-personal-setup' else output
            alias.parent.mkdir(parents=True, exist_ok=True)
            if (alias.exists() or alias.is_symlink()) and not alias.is_symlink():
                raise RuntimeError('Existing legacy path must be migrated before rebuilding: ' + str(alias))
            if alias.is_symlink():
                if alias.resolve() == target.resolve():
                    continue
                alias.unlink()
            alias.symlink_to(target)
    return output


def jsonc(text):
    # Remove comments outside strings while preserving escape sequences.
    result=[];i=0;string=False
    while i<len(text):
        c=text[i]
        if string:
            result.append(c)
            if c=='\\' and i+1<len(text): i+=1;result.append(text[i])
            elif c=='"':string=False
        elif c=='"':string=True;result.append(c)
        elif text.startswith('//',i):
            end=text.find('\n',i);i=len(text) if end<0 else end;continue
        elif text.startswith('/*',i):
            end=text.find('*/',i+2)
            if end<0:raise ValueError('Unterminated comment')
            i=end+2;continue
        else:result.append(c)
        i+=1
    text=''.join(result)
    # Strip trailing commas only outside strings.
    result=[];i=0;string=False
    while i<len(text):
        c=text[i]
        if string:
            result.append(c)
            if c=='\\' and i+1<len(text):i+=1;result.append(text[i])
            elif c=='"':string=False
        elif c=='"':string=True;result.append(c)
        elif c==',' and re.match(r'\s*[}\]]',text[i+1:]):pass
        else:result.append(c)
        i+=1
    return json.loads(''.join(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', action='store_true', help='Refresh allowlisted assets from the current user/system before building.')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    home = Path.home()
    assets_root = root / 'assets'
    if not assets_root.is_dir():
        parser.error('Missing assets directory. Restore the whole repository, not only build.py.')
    assets = {}
    for p in sorted(assets_root.rglob('*')):
        if p.is_symlink():
            raise RuntimeError('Repository assets must be real files: ' + str(p))
        if p.is_file() and '__pycache__' not in p.parts and '.git' not in p.parts:
            assets[str(p.relative_to(assets_root))] = (p.read_bytes(), p.stat().st_mode & 0o777)

    def add(name, path):
        path = Path(path)
        if path.is_file():
            assets[name] = (path.read_bytes(), path.stat().st_mode & 0o777)

    def tree(prefix, folder):
        folder = Path(folder)
        if not folder.is_dir():
            return
        # Mirror only this selected subtree; absent sources leave the saved snapshot intact.
        for key in list(assets):
            if key.startswith(prefix + '/'):
                del assets[key]
        for p in sorted(folder.rglob('*')):
            if p.is_file() and not p.is_symlink() and '.git' not in p.parts and '__pycache__' not in p.parts:
                add(prefix + '/' + str(p.relative_to(folder)), p)

    if args.capture:
        for name in ['colors.toml', 'shell.toml', 'vscode.json']:
            add('theme/' + name, home / '.config/omarchy/themes/custom' / name)
        walls = home / 'data/wallpapers'
        if walls.is_dir():
            for p in sorted(walls.iterdir()):
                if p.is_file() and p.suffix.lower() in ['.png', '.jpg', '.jpeg', '.webp']:
                    add('wallpapers/' + p.name, p)
        tree('outpost', home / '.config/omarchy/themes/outpost')
        for kind in ['audio', 'osd']:
            folder = next((home / '.config/omarchy/plugins' / name for name in ['mysetup.' + kind, 'monish.' + kind]
                           if (home / '.config/omarchy/plugins' / name).is_dir()), None)
            if folder:
                tree(kind, folder)
        tree('skill', home / '.codex/skills/omarchy')
        for name in ['bindings.lua', 'input.lua']:
            add(name, home / '.config/hypr' / name)
        if shutil.which('superwhisper'):
            result = subprocess.run(['superwhisper', 'shortcuts', 'show'], text=True,
                                    capture_output=True, check=True)
            shortcuts = json.loads(result.stdout)['shortcuts']
            saved = {key: shortcuts[key] for key in ('toggle', 'hold')}
            assets['superwhisper-shortcuts.json'] = ((json.dumps(saved, indent=2) + '\n').encode(), 0o644)
        clearwave_config = Path(os.environ.get('XDG_CONFIG_HOME') or home / '.config') / 'clearwave/settings.json'
        clearwave_binary = Path(os.environ.get('XDG_DATA_HOME') or home / '.local/share') / 'clearwave/clearwave'
        if clearwave_config.is_file() and clearwave_binary.is_file():
            profile = json.loads(clearwave_config.read_text())
            allowed = ('version', 'input', 'output', 'monitor', 'headphones', 'background', 'startup', 'theme')
            snapshot = {key: profile[key] for key in allowed if key in profile}
            login = subprocess.run([clearwave_binary, 'autostart', 'status', '--json'],
                                   check=True, capture_output=True, text=True)
            for name, value in [('settings', snapshot), ('login', json.loads(login.stdout)['enabled'])]:
                assets[f'clearwave/{name}.json'] = ((json.dumps(value, indent=2) + '\n').encode(), 0o644)

        add('shell.json', home / '.config/omarchy/shell.json')
        data, mode = assets['shell.json']
        shell = json.loads(data)
        shell['plugins'] = [entry for entry in shell.get('plugins', [])
                            if (entry.get('id') if isinstance(entry, dict) else entry) != 'typecraft.omacast']
        assets['shell.json'] = ((json.dumps(shell, indent=2, ensure_ascii=False) + '\n').encode(), mode)
        add('volume', home / '.config/omarchy/scripts/volume-150')
        for name in [key for key in assets if key.startswith('hardware/etc/')]:
            add(name, '/' + name.removeprefix('hardware/'))
        settings = json.loads(assets['editor-settings.json'][0])
        storage = home / '.config/Code/User/globalStorage/storage.json'
        registry = json.loads(storage.read_text()).get('userDataProfiles', []) if storage.exists() else []
        profiles = {p['name']: p for p in json.loads(assets['profiles.json'][0])}
        for entry in registry:
            if entry['name'] not in ['NodeJs', 'FrontEnd', 'Python']:
                continue
            folder = home / '.config/Code/User/profiles' / entry['location']
            ext_path = folder / 'extensions.json'
            exts = json.loads(ext_path.read_text()) if ext_path.exists() else []
            source = jsonc((folder / 'settings.json').read_text()) if (folder / 'settings.json').exists() else settings
            allowed = set(settings) | {'chat.disableAIFeatures', 'editor.formatOnSave', 'editor.minimap.enabled', 'editor.fontFamily',
                'editor.fontLigatures', 'editor.tabSize', 'files.autoSave', 'editor.wordWrap', 'editor.cursorBlinking',
                'explorer.confirmDelete', 'explorer.confirmDragAndDrop', 'code-runner.runInTerminal', 'terminal.integrated.focusAfterRun'}
            curated = {k: v for k, v in source.items() if k in allowed and isinstance(v, (str, bool, int, float))}
            curated['workbench.colorTheme'] = 'Ayu Dark'
            curated['workbench.iconTheme'] = 'material-icon-theme'
            previous = profiles.get(entry['name'], {})
            extensions = sorted(set([e['identifier']['id'] for e in exts] + ['teabyii.ayu', 'pkief.material-icon-theme'])) if exts else previous.get('extensions', [])
            profiles[entry['name']] = {'name': entry['name'], 'settings': curated, 'extensions': extensions}
        assets['profiles.json'] = (json.dumps(list(profiles.values()), indent=2).encode(), 0o644)
        for name, (data, mode) in assets.items():
            target = assets_root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            target.chmod(mode)
        print('Captured allowlisted current settings into repository assets.')

    # Driver policy and maintainable source always come from this checkout.
    for name in ['nvidia-migration.sh', 'nvidia-supported.json']:
        add(name, root / name)
    maintenance = ['installer.py', 'install.sh', 'build.py', 'test_installer.py', 'README.md', 'SETUP.md', '.gitignore',
                   'nvidia-migration.sh', 'nvidia-supported.json', 'skills/omarchy-inventory/SKILL.md']
    for name in maintenance:
        add('maintenance/' + name, root / name)
    assets.pop('manifest.json', None)
    manifest = {name: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
                for name, (data, _) in sorted(assets.items())}
    assets['manifest.json'] = (json.dumps(manifest, indent=2).encode(), 0o644)
    stream = io.BytesIO()
    # Fixed metadata makes independent offline builds byte-identical.
    with gzip.GzipFile(fileobj=stream, mode='wb', mtime=0, filename='') as compressed:
        with tarfile.open(fileobj=compressed, mode='w') as archive:
            for name, (data, mode) in sorted(assets.items()):
                info = tarfile.TarInfo(name)
                info.size, info.mode, info.mtime = len(data), mode, 0
                archive.addfile(info, io.BytesIO(data))
    packed = stream.getvalue()
    source = (root / 'installer.py').read_text()
    source = source.replace("PAYLOAD_B64 = ''", 'PAYLOAD_B64 = ' + repr(base64.b64encode(packed).decode()), 1)
    source = source.replace("PAYLOAD_SHA256 = ''", 'PAYLOAD_SHA256 = ' + repr(hashlib.sha256(packed).hexdigest()), 1)
    output = publish_standalone(source, home, home / 'Work', repository=root)
    (root / 'payload-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (root / 'SHA256SUMS').write_text(hashlib.sha256(output.read_bytes()).hexdigest() + '  omarchy-my-setup.py\n')
    print('Standalone installer:', output)
    print('Size:', round(output.stat().st_size / 1024 / 1024, 1), 'MiB; embedded files:', len(assets))


if __name__ == '__main__':
    main()
