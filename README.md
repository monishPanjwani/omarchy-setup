# Omarchy Setup

A portable Omarchy setup with a terminal picker for your desktop, apps, editor, DNS, and device-specific fixes. Restore the bundled setup or fork it to share your own.

## Install

Run in your Omarchy 4.5 desktop terminal as your regular user. The installer requests sudo for steps that need it.

```sh
curl -fsSL https://raw.githubusercontent.com/monishPanjwani/omarchy-setup/main/install.sh | sh
```

Use **↑/↓** to move and **Space** to toggle. Pick **All modules** or any combination of **Applications**, **Desktop**, **Editor**, **DNS**, **Hardware**, and **Maintenance**. Press **Enter** to install or **Esc** to cancel. Pick Applications alongside Editor if you need VS Code installed. Maintenance copies the editable snapshot and rebuild tools into your home directory.

### From a checkout

```sh
git clone https://github.com/monishPanjwani/omarchy-setup.git
cd omarchy-setup
sh install.sh
```

### From the standalone file

Keep `SHA256SUMS` beside `omarchy-my-setup.py` from the same revision, then run:

```sh
sha256sum -c SHA256SUMS
python3 omarchy-my-setup.py --menu
```

### Install options

Use these options from a checkout. The standalone Python file accepts the same flags and applies all modules when run without arguments.

```sh
sh install.sh --all --dry-run               # Preview all modules
sh install.sh --modules apps desktop        # Install selected modules
sh install.sh --all                         # Install everything
sh install.sh --all --keep-gpu-driver       # Install everything and keep the existing GPU driver
sh install.sh --modules apps --apps-file ./my-apps.txt
sh install.sh --help
```

Use `--skip-packages --skip-hardware` together to avoid package changes. Use `--extract ./snapshot` to inspect the bundled files. Each install prints its backup path. Pass that path to `sh install.sh --restore PATH` to restore backed-up files. See [SETUP.md](SETUP.md) for hardware matching and recovery details.

## Make it yours

1. Fork this repository. To inventory your current setup, give your terminal-capable agent [the Omarchy inventory skill](skills/omarchy-inventory/SKILL.md) and ask it to write your personal setup report.
2. Edit [assets/apps.txt](assets/apps.txt) with one source and name per line. For example, `pacman tailscale` uses `omarchy pkg add`, `yay your-aur-package` uses `yay -S --needed --aur`, and `mise node@22` uses `mise install`. The bundled ClearWave and Omarchy Superwhisper entries use their own installers.
3. Edit the saved files in `assets/` or run `python3 build.py --capture` from your configured Omarchy machine to refresh the curated snapshot. Review the changes for private data before publishing.
4. Set `base_url` in `install.sh` to your fork, rebuild and test, then commit and push your source and generated files together.

```sh
python3 build.py
python3 test_installer.py
sh install.sh --all --dry-run
```

To install from a fork or pin a specific commit, use the same revision for both downloads:

```sh
source_url=https://raw.githubusercontent.com/YOUR_USER/omarchy-setup/YOUR_BRANCH_OR_COMMIT
curl -fsSL "$source_url/install.sh" | sh -s -- --source "$source_url"
```
