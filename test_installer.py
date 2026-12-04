import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('personal_setup', ROOT / 'omarchy-my-setup.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def options(**overrides):
    data = dict(dry_run=False, skip_packages=True, skip_editor=True,
                skip_dns=True, skip_hardware=True, nvidia_580=False,
                remove_unwanted=False)
    data.update(overrides)
    return argparse.Namespace(**data)


class SetupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = m.payload_files()

    def test_payload_integrity_and_no_private_files(self):
        manifest = json.loads(self.files['manifest.json'][0])
        for name, record in manifest.items():
            self.assertEqual(hashlib.sha256(self.files[name][0]).hexdigest(), record['sha256'])
            self.assertNotIn('..', Path(name).parts)
            self.assertNotIn('/.git/', '/' + name + '/')
            self.assertNotIn('auth.json', name)
            self.assertNotIn('fish_history', name)
            self.assertNotIn('bash_history', name)
            self.assertNotIn('storage.json', name)
        walls = [n for n in self.files if n.startswith('wallpapers/')]
        self.assertEqual(len(walls), 12)
        self.assertIn('theme/shell.toml', self.files)

    @unittest.skipUnless(os.uname().machine == 'x86_64', 'bundled ClearWave architecture')
    def test_clearwave_fresh_login_and_existing_preferences(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            home = Path(tmp) / 'Other % User'
            data, config = home / 'data-dir', home / 'config-dir'
            commands = home / 'bin'
            commands.mkdir(parents=True)
            systemctl = commands / 'systemctl'
            systemctl.write_text('#!/bin/sh\nexit 1\n')  # No legacy ClearWave service.
            systemctl.chmod(0o755)
            env = dict(HOME=str(home), XDG_DATA_HOME=str(data), XDG_CONFIG_HOME=str(config),
                       PATH=str(commands) + os.pathsep + os.environ['PATH'])
            with patch.dict(os.environ, env):
                obj = m.Installer(options(), home, self.files)
                obj.install_clearwave()
                binary = data / 'clearwave/clearwave'
                self.assertEqual(binary.read_bytes(), self.files['clearwave/app/clearwave'][0])
                self.assertTrue(os.access(binary, os.X_OK))
                entry = (config / 'autostart/clearwave.desktop')
                self.assertIn(str(binary), entry.read_text())
                self.assertIn(' startup', entry.read_text())
                launcher = (data / 'applications/clearwave.desktop').read_text()
                self.assertIn(str(binary).replace('%', '%%'), launcher)
                settings = config / 'clearwave/settings.json'
                profile = json.loads(settings.read_text())
                self.assertTrue(profile['input']['processing']['denoise'])
                self.assertTrue(profile['startup']['microphone'])
                self.assertTrue(profile['startup']['default_input'])
                profile['monitor'] = False
                settings.write_text(json.dumps(profile))
                entry.unlink()
                m.Installer(options(), home, self.files).install_clearwave()
                self.assertEqual(json.loads(settings.read_text()), profile)
                self.assertFalse(entry.exists())

    def test_username_escaping_and_different_displays(self):
        home = Path('/tmp/A User\'s Café Home')
        text = m.binding_text(self.files['bindings.lua'][0].decode(), home,
                              [{'name': 'eDP-2'}, {'name': 'DP-3'}])
        self.assertNotIn('/home/monish', text)
        self.assertIn('"SUPER", "DP-3"', text)
        self.assertIn('"ALT", "eDP-2"', text)
        # The entire command literal is encoded, including shell quoting of spaces/apostrophes.
        self.assertIn('A User', text)
        self.assertIn('Café', text)
        self.assertNotIn('\\u00e9', text)

    def test_laptop_only_and_no_display(self):
        p, internal = m.choose_monitors([{'name': 'eDP-7'}])
        self.assertIs(p, internal)
        text = m.binding_text(self.files['bindings.lua'][0].decode(), Path('/tmp/person'), [])
        self.assertNotIn('bind_monitor_workspaces("SUPER", "HDMI-A-1"', text)
        self.assertIn('No matching connected display', text)

    def test_original_panel_modes_and_other_hardware(self):
        text = m.monitor_text([
            {'name': 'eDP-2', 'description': 'Chimei 0x1521', 'availableModes': ['1920x1080@144.00Hz']},
            {'name': 'DP-2', 'description': 'Acer EK240Y P6', 'availableModes': ['1920x1080@60.00Hz']},
            {'name': 'HDMI-3', 'description': 'Different 4K display', 'availableModes': ['3840x2160@60.00Hz']},
        ])
        self.assertIn('1920x1080@144.00Hz', text)
        self.assertIn('output = "DP-2", mode = "preferred"', text)
        self.assertNotIn('output = "HDMI-3"', text)

    def test_managed_block_is_idempotent(self):
        text = m.managed_block('-- my old rules\n', 'monitors', 'new rules')
        self.assertEqual(text, m.managed_block(text, 'monitors', 'new rules'))
        self.assertIn('-- my old rules', text)
        self.assertEqual(m.managed_block(text, 'monitors', 'updated').count('BEGIN mysetup'), 1)

    def test_install_rerun_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            home = Path(tmp) / 'Other User'
            config = home / '.config'
            (config / 'hypr').mkdir(parents=True)
            (config / 'hypr/hyprland.lua').write_text('-- existing user config\nrequire("hypr.bindings")\n')
            (config / 'hypr/bindings.lua').write_text('-- previous bindings\n')
            (config / 'hypr/monitors.lua').write_text('-- existing monitor rules\n')
            (config / 'kitty').mkdir()
            (config / 'kitty/kitty.conf').write_text('font_size 9\nfont_size 14\n')
            (config / 'omarchy/plugins/another.osd').mkdir(parents=True)
            (config / 'omarchy/plugins/another.osd/manifest.json').write_text(json.dumps({
                'id': 'another.osd', 'omarchy': {'clonedFrom': 'omarchy.osd'}}))
            (config / 'omarchy/shell.json').write_text(json.dumps({
                'version': 1, 'someOtherSetting': 42, 'plugins': [{'id': 'my.widget'}]}))
            (config / 'superwhisper').mkdir()
            (config / 'superwhisper/shortcuts.lua').write_text('-- previous dictation shortcuts\n')
            (config / 'omarchy/themes/custom').mkdir(parents=True)
            (config / 'omarchy/themes/custom/old.txt').write_text('previous theme')
            (config / 'mise').mkdir()
            (config / 'mise/config.toml').write_text('[tools]\nnode = "22"\njava = "21"\n\n[settings]\njobs = 2\n')
            obj = m.Installer(options(), home, self.files)
            obj.monitors = [{'name': 'eDP-9'}, {'name': 'DP-9'}]
            obj.install_files()
            obj.setup_java("latest")
            state = json.loads((config / 'omarchy/shell.json').read_text())
            self.assertEqual(state['someOtherSetting'], 42)
            self.assertEqual(state['bar']['background'], json.loads(self.files['shell.json'][0])['bar']['background'])
            self.assertIn({'id': 'my.widget'}, state['plugins'])
            self.assertIn('another.osd', state['disabledPlugins'])
            self.assertIn({'id': m.OSD_ID}, state['plugins'])
            self.assertNotIn({'id': 'typecraft.omacast'}, state['plugins'])
            self.assertFalse((home / '.local/bin/omacast').is_symlink())
            self.assertFalse((config / 'omarchy/plugins/typecraft.omacast').exists())
            self.assertFalse((config / 'hypr/omacast.lua').exists())
            self.assertEqual((config / 'hypr/hyprland.lua').read_text(),
                             '-- existing user config\nrequire("hypr.bindings")\n')
            self.assertFalse(any(name.startswith('omacast/') or name == 'omacast.lua'
                                 for name in self.files))
            bindings = (config / 'hypr/bindings.lua').read_text()
            self.assertIn('o.bind("SUPER + V", "Clipboard manger", "omarchy-shell shell toggle omarchy.clipboard")', bindings)
            self.assertIn('o.bind_hold("Pause",', bindings)
            self.assertIn('"/usr/bin/superwhisper start"', bindings)
            self.assertIn('"/usr/bin/superwhisper stop"', bindings)
            self.assertNotIn('o.bind("grave"', bindings)
            self.assertEqual((config / 'superwhisper/shortcuts.lua').read_text(), '-- previous dictation shortcuts\n')
            self.assertTrue((config / 'omarchy/themes/custom/backgrounds').is_symlink())
            self.assertEqual((config / 'omarchy/themes/custom/backgrounds').resolve(), home / 'data/wallpapers')
            self.assertNotIn('/home/monish', (config / 'hypr/bindings.lua').read_text())
            self.assertIn('"DP-9"', (config / 'hypr/bindings.lua').read_text())
            self.assertEqual((config / 'kitty/kitty.conf').read_text().strip(), 'font_size 9.0')
            mise = (config / 'mise/config.toml').read_text()
            self.assertIn('java = "latest"', mise)
            self.assertIn('node = "22"', mise)
            self.assertIn('jobs = 2', mise)
            before = {f: (config / f).read_bytes() for f in ['hypr/bindings.lua','hypr/monitors.lua','hypr/hyprland.lua','superwhisper/shortcuts.lua','omarchy/shell.json','kitty/kitty.conf','mise/config.toml']}
            second = m.Installer(options(), home, self.files)
            second.monitors = obj.monitors
            second.install_files()
            second.setup_java("latest")
            for f, contents in before.items():
                self.assertEqual(contents, (config / f).read_bytes(), f)
            # Restore the first run, including removal of newly-created assets.
            for path, record in reversed(list(obj.saved.items())):
                m.restore_one(path, record, obj.backup_dir)
            self.assertEqual((config / 'hypr/bindings.lua').read_text(), '-- previous bindings\n')
            self.assertEqual((config / 'omarchy/themes/custom/old.txt').read_text(), 'previous theme')
            self.assertFalse((config / 'omarchy/plugins/mysetup.osd').exists())
            self.assertEqual((config / 'hypr/hyprland.lua').read_text(), '-- existing user config\nrequire("hypr.bindings")\n')
            self.assertEqual((config / 'superwhisper/shortcuts.lua').read_text(), '-- previous dictation shortcuts\n')
            self.assertFalse((home / 'data/wallpapers/dark-abstract.png').exists())

    def test_restore_superwhisper_shortcuts(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            obj = m.Installer(options(skip_packages=False), Path(tmp), self.files)
            with patch.object(m.shutil, 'which', return_value=None), patch.object(obj, 'run') as run:
                obj.setup_superwhisper()
                self.assertEqual([call.args[0] for call in run.call_args_list], [
                    ['omarchy', 'install', 'dictation', 'superwhisper', '--background'],
                    ['superwhisper', 'shortcuts', 'set', 'toggle', 'RightControl'],
                    ['superwhisper', 'shortcuts', 'set', 'hold', 'none'],
                    ['superwhisper', 'shortcuts', 'apply'],
                ])
                obj.args.skip_packages = True
                run.reset_mock()
                obj.setup_superwhisper()
                run.assert_not_called()

    def test_editor_jsonc_and_existing_profile_import(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            home = Path(tmp)
            settings = home / '.config/Code/User/settings.json'
            settings.parent.mkdir(parents=True)
            settings.write_text('{\n // retain my comment\n "editor.wordWrap": "on",\n "workbench.colorTheme": "Old Theme",\n}\n')
            registry = home / '.config/Code/User/globalStorage/storage.json'
            registry.parent.mkdir()
            registry.write_text(json.dumps({'userDataProfiles': [
                {'name': 'NodeJs', 'location': 'new-node'}, {'name': 'Python', 'location': 'new-python'}]}))
            obj = m.Installer(options(skip_editor=False), home, self.files)
            with patch.object(m.shutil, 'which', return_value='/usr/bin/code'), patch.object(obj, 'run') as run:
                obj.setup_editor()
            result = settings.read_text()
            self.assertIn('// retain my comment', result)
            self.assertIn('"editor.wordWrap": "on"', result)
            self.assertIn('"workbench.colorTheme": "Ayu Dark"', result)
            self.assertEqual(result.count('"workbench.colorTheme"'), 1)
            node = json.loads((home / '.config/Code/User/profiles/new-node/settings.json').read_text())
            self.assertEqual(node['workbench.colorTheme'], 'Ayu Dark')
            self.assertTrue(any('--profile' in call.args[0] for call in run.call_args_list))

    def test_proprietary_driver_detection_and_existing_install(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            pci = root / 'pci'
            pci.mkdir()
            obj = m.Installer(options(), root / 'home', self.files)
            with patch.object(obj, 'run') as run:
                obj.proprietary_nvidia(pci)
                run.assert_not_called()
            dev = pci / '0000:01:00.0'
            dev.mkdir()
            (dev / 'vendor').write_text('0x10de')
            (dev / 'class').write_text('0x030000')
            (dev / 'device').write_text('0x25a2')  # RTX 3050 Laptop, recognized Ampere device.
            self.assertIn('25a2', json.loads(self.files['nvidia-supported.json'][0])['devices'])
            with patch.object(m.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)), patch.object(obj, 'run') as run:
                obj.proprietary_nvidia(pci)
                run.assert_not_called()
            with patch.object(m.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1)), patch.object(obj, 'run') as run:
                obj.proprietary_nvidia(pci)
                self.assertEqual(run.call_args.args[0][0], 'bash')
                self.assertEqual(run.call_args.args[0][-1], '--install')
            # Blackwell and unknown IDs must never trigger driver installation.
            for ident in ['0x2b85', '0xffff']:
                (dev / 'device').write_text(ident)
                with patch.object(obj, 'run') as run:
                    obj.proprietary_nvidia(pci)
                    run.assert_not_called()

    def test_app_list_and_captured_top_bar(self):
        import tomllib
        entries = m.app_entries(self.files['apps.txt'][0].decode())
        self.assertNotIn('python-secretstorage', [name for _, name in entries])
        bar = tomllib.loads(self.files['theme/shell.toml'][0].decode())['bar']
        self.assertEqual(bar['background'], '#090b10')
        self.assertEqual(bar['background-alpha'], 1.0)
        state = json.loads(self.files['shell.json'][0])
        self.assertIn(state['bar']['background'], ['opaque', 'glassy', 'none'])
        self.assertIn('skill/SKILL.md', self.files)
        self.assertIn('maintenance/installer.py', self.files)

    def test_recaptured_bindings_follow_new_username_and_outputs(self):
        source = self.files['bindings.lua'][0].decode()
        first = m.binding_text(source, Path('/home/first'), [{'name': 'DP-1'}])
        again = m.binding_text(first, Path('/home/second'), [{'name': 'eDP-3'}, {'name': 'DP-9'}])
        self.assertNotIn('/home/first', again)
        self.assertNotIn('/home/monish', again)
        self.assertIn('/home/second', again)
        self.assertIn('bind_monitor_workspaces("ALT", "eDP-3"', again)
        self.assertIn('bind_monitor_workspaces("SUPER", "DP-9"', again)

    def test_maintenance_install_never_edits_packaged_skill(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            home = Path(tmp) / 'home'
            packaged = Path(tmp) / 'packaged'
            packaged.mkdir()
            (packaged / 'SKILL.md').write_text('packaged original')
            local = home / '.codex/skills/omarchy'
            local.parent.mkdir(parents=True)
            local.symlink_to(packaged, target_is_directory=True)
            origin = Path(tmp) / 'script.py'
            origin.write_text('# portable script')
            files = {'maintenance/installer.py': (b'# source', 0o644),
                     'maintenance/build.py': (b'# builder', 0o644),
                     'skill/SKILL.md': (b'updated local skill', 0o644),
                     'theme/colors.toml': (b'accent = "#e6b450"', 0o644)}
            obj = m.Installer(options(), home, files)
            with patch.object(m, '__file__', str(origin)):
                obj.install_maintenance_files()
            self.assertFalse(local.is_symlink())
            self.assertEqual((local / 'SKILL.md').read_text(), 'updated local skill')
            self.assertEqual((packaged / 'SKILL.md').read_text(), 'packaged original')
            self.assertTrue((home / 'Work/omarchy-personal-setup/assets/theme/colors.toml').is_file())
            self.assertTrue((home / 'Work/omarchy-my-setup.py').is_symlink())
            self.assertTrue((home / 'data/omarchy-setup/omarchy-my-setup.py').is_file())
            self.assertFalse((home / 'data/omarchy-setup/omarchy-my-setup.py').is_symlink())
            self.assertEqual((home / 'Work/omarchy-my-setup.py').resolve(), home / 'data/omarchy-setup/omarchy-my-setup.py')
            self.assertTrue((home / 'Work/omarchy-personal-setup/build.py').is_file())

    def test_rebuild_updates_portable_file_and_preserves_symlink(self):
        import ast
        import os
        tree = ast.parse((ROOT / 'build.py').read_text())
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'publish_standalone')
        namespace = {'Path': Path, 'tempfile': tempfile, 'os': os}
        exec(compile(ast.Module(body=[function], type_ignores=[]), '<publish-test>', 'exec'), namespace)
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            work = home / 'Work'
            publish = namespace['publish_standalone']
            output = publish('# first version', home, work)
            alias = work / 'omarchy-my-setup.py'
            self.assertTrue(alias.is_symlink())
            self.assertFalse(output.is_symlink())
            self.assertEqual(alias.read_text(), '# first version')
            publish('# updated version', home, work)
            self.assertTrue(alias.is_symlink())
            self.assertEqual(alias.read_text(), '# updated version')
            self.assertEqual(output.read_text(), '# updated version')

    def test_fresh_home_recreates_custom_theme_without_work_or_tar(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            home = Path(tmp) / 'fresh-user'
            self.assertFalse((home / 'Work').exists())
            self.assertFalse((home / 'data').exists())
            (home / '.config/hypr').mkdir(parents=True)
            (home / '.config/hypr/hyprland.lua').write_text('-- default Omarchy config\nrequire("hypr.bindings")\n')
            obj = m.Installer(options(), home, self.files)
            obj.install_files()
            theme = home / '.config/omarchy/themes/custom'
            self.assertEqual((theme / 'colors.toml').read_bytes(), self.files['theme/colors.toml'][0])
            self.assertEqual((theme / 'shell.toml').read_bytes(), self.files['theme/shell.toml'][0])
            self.assertTrue((theme / 'backgrounds').is_symlink())
            for name, (data, _) in self.files.items():
                if name.startswith('wallpapers/'):
                    self.assertEqual((theme / 'backgrounds' / name.split('/', 1)[1]).read_bytes(), data)
            self.assertFalse((home / 'Work').exists())

    def test_offline_build_from_independent_checkout_without_generated_installer(self):
        import shutil
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp) / 'github-checkout'
            shutil.copytree(ROOT, checkout, ignore=shutil.ignore_patterns(
                '.git', '__pycache__', 'omarchy-my-setup.py', 'SHA256SUMS', 'payload-manifest.json'))
            self.assertFalse((checkout / 'omarchy-my-setup.py').exists())
            result = subprocess.run([sys.executable, str(checkout / 'build.py')], cwd=tmp,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            generated = checkout / 'omarchy-my-setup.py'
            self.assertTrue(generated.is_file())
            self.assertEqual(hashlib.sha256(generated.read_bytes()).hexdigest(),
                             hashlib.sha256((ROOT / 'omarchy-my-setup.py').read_bytes()).hexdigest())
            self.assertFalse(any(p.is_symlink() for p in checkout.rglob('*')))

    def test_manifest_routes_named_installs(self):
        entries = m.app_entries('# comment\npacman tailscale # repo\nyay sample-bin\nmise node@22\nmise node@22\n')
        with tempfile.TemporaryDirectory() as tmp:
            obj = m.Installer(options(skip_packages=False), Path(tmp), self.files)
            with patch.object(obj, 'run') as run:
                obj.install_packages(entries)
            self.assertEqual([call.args[0] for call in run.call_args_list], [
                ['omarchy', 'pkg', 'add', 'tailscale'],
                ['yay', '-S', '--needed', '--aur', 'sample-bin'],
                ['mise', 'install', 'node@22'],
                ['sudo', 'systemctl', 'enable', '--now', 'tailscaled.service'],
            ])
        for line in ('yay --help', 'shell arbitrary', 'pacman two packages'):
            with self.subTest(line=line), self.assertRaises(ValueError):
                m.app_entries(line)

    def test_editor_only_does_not_apply_other_modules(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            home = Path(tmp)
            obj = m.Installer(options(modules=['editor'], skip_editor=False), home, self.files)
            with patch.object(obj, 'preflight'), patch.object(obj, 'setup_editor') as editor, \
                    patch.object(obj, 'run') as run, patch.object(m.subprocess, 'check_output') as packages:
                self.assertEqual(obj.execute(), 0)
            editor.assert_called_once()
            run.assert_not_called()
            packages.assert_not_called()
            self.assertEqual(obj.saved, {})
            self.assertFalse((home / '.config').exists())
            self.assertFalse((home / 'data').exists())

    def test_dry_run_does_not_write_or_run_mutations(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            home = Path(tmp) / 'does-not-exist'
            obj = m.Installer(options(dry_run=True), home, self.files)
            with patch.object(obj, 'preflight'), patch.object(obj, 'run') as run:
                self.assertEqual(obj.execute(), 0)
                run.assert_not_called()
            self.assertFalse(home.exists())

    def test_corrupted_payload_is_rejected(self):
        with patch.object(m, 'PAYLOAD_SHA256', 'bad'):
            with self.assertRaisesRegex(RuntimeError, 'integrity'):
                m.payload_files()

    def test_editor_profile_payload_is_portable(self):
        profiles = json.loads(self.files['profiles.json'][0])
        self.assertEqual({p['name'] for p in profiles}, {'NodeJs','Python','FrontEnd'})
        for p in profiles:
            self.assertIn('teabyii.ayu', p['extensions'])
            self.assertNotIn('/home/monish', json.dumps(p))
            self.assertNotIn('apiKey', json.dumps(p))


if __name__ == '__main__':
    unittest.main(verbosity=2)
