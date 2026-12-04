# My Omarchy setup

A portable snapshot of my Omarchy preferences: Ayu Dark custom theme, wallpapers, bar layout, shortcuts, 150% audio controls, app choices, VS Code profiles, and matching hardware fixes.

The setup uses Omarchy’s built-in launcher, clipboard, emoji picker, and system menus. Your personal bindings restore the following shortcuts.

| Shortcut | Action |
|---|---|
| Super+Space | Omarchy launcher |
| Super+Alt+Space | Omarchy apps grid |
| Super+E / Super+Shift+E | Files / Files in current directory |
| Super+V | Omarchy clipboard history |
| Super+Ctrl+E | Omarchy emoji picker |
| Super+Ctrl+Space | Omarchy wallpaper picker |
| Super+Ctrl+T | btop |
| Super+Ctrl+W | Wi-Fi and network panel |
| Pause (hold) | Superwhisper push-to-talk. Release to finish. |
| Right Ctrl (tap) | Toggle Superwhisper recording |

**The installer is self-contained.** `omarchy-my-setup.py` embeds the theme, wallpapers, plugins, and maintenance sources. It does not require the original `~/Work`, a `custom-theme.tar.gz` file, or an existing wallpaper directory. Missing apps and editor extensions still need internet access.

The x86_64 bundle also installs ClearWave with RNNoise and the microphone login fix. A fresh profile restores the saved Natural preset, mic monitoring, and processed microphone at graphical login. On other hardware, select the intended mic and headphones in ClearWave.

## Install on Omarchy

Run in a terminal as your normal desktop user on Omarchy's Lua/Quickshell edition:

```sh
curl -fsSL https://raw.githubusercontent.com/monishPanjwani/omarchy-setup/main/install.sh | sh
```

The picker starts with everything unchecked. Use **Up/Down** and **Space** to select modules, or toggle **All modules** and uncheck the ones you want to skip. **Enter** applies your selection and **Esc** cancels.

| Module | What it applies |
|---|---|
| Applications | Packages, mise tools, browser default, ClearWave, Superwhisper, and Tailscale setup |
| Desktop | Themes, wallpapers, bar and plugins, keyboard shortcuts, audio controls, and display preferences |
| Editor | VS Code settings, profiles, and extensions. Select Applications too if VS Code needs to be installed. |
| DNS | NetworkManager and systemd-resolved preferences |
| Hardware | Device-matched ASUS, MediaTek, and NVIDIA changes |
| Maintenance | Editable snapshot, rebuild tools, and the Omarchy skill under your home directory |

From a checkout, run `sh install.sh` for the same picker. For a scripted install or a preview, pass options directly:

```sh
sh install.sh --dry-run --all
sh install.sh --modules apps desktop
sh install.sh --all
```

The standalone Python installer accepts the same options, plus `--menu` to open the picker. Running it without arguments still applies all modules. See [SETUP.md](SETUP.md) for compatibility, backups, and recovery.

## Make your own setup

1. Fork the repository. Edit [assets/apps.txt](assets/apps.txt) to add or remove apps. Use one source and name per line. Blank lines and comments starting with `#` are allowed.

   | Source | Example | Installer command |
   |---|---|---|
   | `pacman` | `pacman tailscale` | `omarchy pkg add tailscale` |
   | `yay` | `yay your-aur-package` | `yay -S --needed --aur your-aur-package` |
   | `mise` | `mise node@22` | `mise install node@22` |
   | `bundled` | `bundled clearwave` | Installs the included ClearWave build |
   | `omarchy` | `omarchy superwhisper` | Runs the Omarchy dictation setup |

   For a one-off override, use `sh install.sh --modules apps --apps-file ./my-apps.txt`. Use explicit mise versions when you need consistent tool versions across machines. Repository and AUR package versions follow the configured repositories.

2. For your dotfiles, replace the saved files under `assets/` or run `python3 build.py --capture` from your configured Omarchy machine. Capture uses a curated list of paths. Review the diff before sharing it, particularly if you add paths or apply a snapshot with different preferences.
3. Run `python3 build.py` after editing saved assets, then run `python3 test_installer.py`. Commit and push the edited sources, the regenerated installer, and both manifests together.
4. Set `base_url` in `install.sh` to your fork before rebuilding if you want your own plain `curl | sh` command. You can also pass your fork or an immutable revision explicitly:

   ```sh
   source_url=https://raw.githubusercontent.com/YOUR_USER/omarchy-setup/YOUR_BRANCH_OR_COMMIT
   curl -fsSL "$source_url/install.sh" | sh -s -- --source "$source_url"
   ```

The bootstrap compares the downloaded installer with the checksum from the same revision. Use a trusted repository and pin the revision for repeatable downloads.

## How the custom theme is restored

The embedded payload contains the actual files, not links to the old installation:

1. Writes the custom palette, shell styling, and VS Code theme descriptor to `~/.config/omarchy/themes/custom`.
2. Restores the bundled wallpaper files into `~/data/wallpapers`.
3. Creates `~/.config/omarchy/themes/custom/backgrounds` as a symlink to that wallpaper directory.
4. Applies `custom` through Omarchy and selects the saved initial wallpaper.

Existing destination wallpaper names that differ are backed up before replacement. Extra wallpapers already present are retained. New images added to `~/data/wallpapers` become available through the theme without copying them again.

## Folder contents

```text
omarchy-setup/
├── omarchy-my-setup.py       # Real, standalone installer; ready to run
├── install.sh               # One-command bootstrap and module picker entry point
├── installer.py             # Readable installer source, without embedded data
├── build.py                 # Offline build; --capture refreshes allowlisted live assets
├── test_installer.py        # Tests using temporary homes and mocked system commands
├── assets/
│   ├── apps.txt             # Package names and install sources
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

`--capture` reads only the selected configuration categories; it does not copy the whole home directory. Edit `assets/apps.txt` for app choices. New kinds of system settings may require editing the capture and install rules. The personal omarchy skill asks whether future persistent system changes should be captured here.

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

The generated installer includes the actual wallpaper and theme images. Both that ready-to-run file and the readable sources/assets are included in the backup. Authentication tokens, private keys, Wi-Fi credentials, application account databases, and projects are excluded. This restores setup preferences, not the entire operating system or personal files.
