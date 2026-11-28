# My Omarchy setup

A portable snapshot of my Omarchy preferences: Ayu Dark custom theme, wallpapers, bar layout, shortcuts, 150% audio controls, app choices, VS Code profiles, and matching hardware fixes.

Omacast is the default launcher. Its source and license are bundled for offline restore; installation enables the plugin, links its CLI, and restores the shortcuts below. Clipboard history, recordings, search history, and account data are excluded.

| Shortcut | Action |
|---|---|
| Super+Space / Alt+Space | Omacast launcher |
| Super+E / Super+Shift+E | Files / Files in current directory |
| Super+Ctrl+E | Omacast emoji |
| Super+V / Super+Ctrl+V | Omacast clipboard |
| Super+Ctrl+Shift+Space | Omacast themes |
| Super+Ctrl+Space | Wallpaper picker through Omacast |
| Super+Ctrl+H | Omacast hardware menu |
| Super+Ctrl+C / O / S / R | Omacast capture / toggle / share / reminder menus |
| Super+Escape | Omacast system menu |
| Pause (hold) | Superwhisper push-to-talk. Release to finish. |
| Right Ctrl (tap) | Toggle Superwhisper recording |

Personal actions in `bindings.lua` are authoritative; ask before overriding them. Super+E opens Files and Super+Shift+E opens Files in the current directory without also launching Email. Super+V is an explicitly approved exception: it opens Omacast clipboard history. Super+Ctrl+T remains btop. Audio, network, Bluetooth, display and power-profile controls retain their native panels. Wallpaper selection uses Omarchy's image picker through Omacast's Background action. Omacast's navigation submap enables its built-in Super+J/K, paste, and clear-search shortcuts.

Original Omarchy interfaces are available through these fallback shortcuts. They call the installed stock shell directly, so its UI reflects installed Omarchy updates and works without the Omacast plugin. These shortcuts also work while Omacast is open.

| Shortcut | Original Omarchy interface |
|---|---|
| Super+Alt+Space | Launcher |
| Super+Shift+Alt+Space | Apps grid |
| Super+Alt+E / V | Emoji / clipboard |
| Super+Ctrl+Alt+Space | Wallpaper picker |
| Super+Ctrl+Shift+Alt+Space | Themes |
| Super+Ctrl+Alt+H / O / S | Hardware / toggles / share |
| Super+Ctrl+Shift+Alt+C | Capture |
| Super+Ctrl+Shift+Alt+R | Set reminder |
| Super+Alt+Escape | System menu |

Capture and reminder fallbacks include Shift to preserve Super+Ctrl+Alt+C (screenshot) and Super+Ctrl+Alt+R (show reminders). World clock remains on Super+Ctrl+Alt+E. The original audio, Bluetooth, network, display and power-profile panel keys are unchanged.

**The installer is self-contained.** `omarchy-my-setup.py` embeds the theme, wallpapers, plugins, and maintenance sources. It does not require the original `~/Work`, a `custom-theme.tar.gz` file, or an existing wallpaper directory. Missing apps and editor extensions still need internet access.

The x86_64 bundle also installs ClearWave with RNNoise and the microphone login fix. A fresh profile restores the saved Natural preset, mic monitoring, and processed microphone at graphical login. On other hardware, select the intended mic and headphones in ClearWave.

## Restore on a fresh Omarchy install

Copy this repository to `~/data/omarchy-setup`, then run as your normal desktop user:

```bash
cd ~/data/omarchy-setup
sha256sum -c SHA256SUMS
python3 omarchy-my-setup.py --dry-run
python3 omarchy-my-setup.py
```

This targets the Omarchy 4.5 Lua/Quickshell layout. It requests sudo where needed, saves file backups, and leaves account logins separate. Hardware changes are restricted to matching devices; proprietary NVIDIA 580xx is preferred only on recognized compatible GPUs. See [SETUP.md](SETUP.md) for all components, options, and recovery details.

If you have only the Python file, you can run it from any directory. It also recreates the maintenance sources and saved assets under `~/data/omarchy-setup` for later use.

## How the custom theme is restored

The embedded payload contains the actual files, not links to the old installation:

1. Writes the custom palette, shell styling, and VS Code theme descriptor to `~/.config/omarchy/themes/custom`.
2. Restores the bundled wallpaper files into `~/data/wallpaper`.
3. Creates `~/.config/omarchy/themes/custom/backgrounds` as a symlink to that wallpaper directory.
4. Applies `custom` through Omarchy and selects the saved initial wallpaper.

Existing destination wallpaper names that differ are backed up before replacement. Extra wallpapers already present are retained. New images added to `~/data/wallpaper` become available through the theme without copying them again.

## Folder contents

```text
omarchy-setup/
├── omarchy-my-setup.py       # Real, standalone installer; ready to run
├── installer.py             # Readable installer source, without embedded data
├── build.py                 # Offline build; --capture refreshes allowlisted live assets
├── test_installer.py        # Tests using temporary homes and mocked system commands
├── assets/
│   ├── theme/               # Custom palette, shell styling, VS Code descriptor
│   ├── wallpapers/          # Real wallpaper files
│   ├── outpost/             # Additional theme and its assets/license
│   ├── audio/ and osd/      # Customized shell plugins
│   ├── skill/               # Personal omarchy skill and its guides
│   └── ...                  # Settings, profiles, hardware config snapshots
├── nvidia-migration.sh
├── nvidia-supported.json
├── payload-manifest.json    # SHA-256 of each embedded asset
├── SHA256SUMS               # SHA-256 of the generated installer
├── SETUP.md                 # Detailed scope, compatibility, backups, recovery
└── .gitignore
```

Everything needed for rebuilding is inside this folder as real files. No repository file is a symlink to external configuration. The old paths are convenience links *outside* the repository:

```text
~/data/omarchy-my-setup.py       → ~/data/omarchy-setup/omarchy-my-setup.py
~/Work/omarchy-my-setup.py       → ~/data/omarchy-setup/omarchy-my-setup.py
~/Work/omarchy-personal-setup    → ~/data/omarchy-setup/
```

## Keep the backup current

After an approved system customization, update the source/capture rules if needed, then:

```bash
cd ~/data/omarchy-setup
python3 build.py --capture
python3 test_installer.py
python3 omarchy-my-setup.py --dry-run
```

`--capture` reads only the selected configuration categories; it does not copy the whole home directory. Changes to app lists or new system settings may require editing `installer.py` and the capture rules. The personal omarchy skill asks whether future persistent system changes should be captured here.

To rebuild an existing GitHub snapshot without reading the current machine's configuration:

```bash
python3 build.py
```

Normal builds need only Python's standard library and this repository. They do not install packages, apply the setup, or download theme assets. Fixed archive metadata makes unchanged source/assets produce the same installer checksum.

## Upload to GitHub

This local folder is prepared as a Git repository. Nothing is uploaded automatically. Create an empty GitHub repository, then run from this folder:

```bash
git add .
git commit -m "Back up my Omarchy setup"
git remote add origin https://github.com/YOUR_USERNAME/omarchy-setup.git
git push -u origin main
```

After later changes, build/test first, then commit and push again. A local folder or commit alone is not a cloud backup; the push must succeed.

The generated installer is about 77 MiB because it includes the actual wallpaper/theme images. Both that ready-to-run file and the readable sources/assets are included in the backup. Authentication tokens, private keys, Wi-Fi credentials, application account databases, and projects are excluded. This restores setup preferences, not the entire operating system or personal files.
