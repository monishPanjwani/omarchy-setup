Personal Omarchy setup
======================

The distributable is the real file `~/data/omarchy-setup/omarchy-my-setup.py`. Legacy paths `~/data/omarchy-my-setup.py` and `~/Work/omarchy-my-setup.py` are symlinks to it. All sources and captured assets live in the same repository folder. Copy that one file to the target machine. It contains the installer and all bundled theme, wallpaper, and plugin files. You do not need this source directory on the destination.

Run from a terminal in your normal Omarchy desktop session, **without putting sudo in front**:

```bash
python3 ~/Downloads/omarchy-my-setup.py --dry-run
python3 ~/Downloads/omarchy-my-setup.py
```

Adjust the path if the file is elsewhere. The installer requests sudo for packages, DNS, services, and matching hardware settings. Network access is required for missing apps, tools, and VS Code extensions. Logins remain separate.

Future changes
--------------

The installer also places the maintenance source/assets in `~/data/omarchy-setup`, with `~/Work/omarchy-personal-setup` as a directory symlink and the real standalone file in `~/data/omarchy-setup/omarchy-my-setup.py` with a symlink at `~/Work/omarchy-my-setup.py`, and a user-owned omarchy skill in `~/.codex/skills/omarchy`. This avoids editing a packaged skill symlink. The skill asks whether to capture subsequent verified persistent system changes, from appearance to drivers. On approval, update the source/capture rules, rebuild, test, and refresh the checksum. It does not add secrets or account databases.

What the default run installs
-----------------------------

- The custom Ayu Dark theme, its `#090b10` top-bar color, the captured current bar background mode/layout (including transparency), and all 12 personal wallpapers. The theme links to the destination user's `~/data/wallpaper`, so newly added images become available automatically. The initial wallpaper is `dark-abstract.png`.
- The Outpost theme and its bundled assets/wallpapers.
- The personal bar layout, clock format, world-clock cities, weather, Tailscale widget, and microphone/dictation tray layout. Stock dock and idle preferences match the captured configuration.
- Original Omarchy launcher, apps grid, emoji, clipboard, wallpaper, theme, hardware, capture, toggle, share, reminder, and system interfaces remain accessible through the alternate shortcuts listed in README.md. These dispatch to installed Omarchy components and work even without Omacast.
- Omacast (`typecraft.omacast`) as the default launcher, including its source/license, CLI link, plugin enablement, navigation submap, and the shortcuts listed in README.md. Super+E and Super+Shift+E retain the personal Files actions (without the stock Email conflict); Super+Ctrl+E opens Omacast emoji; Super+V opens its clipboard by explicit approval; Super+Ctrl+Space launches the wallpaper picker through Omacast. Hardware, capture, toggle, share, reminder, and system menus open in Omacast. Native device-control panels and the custom btop binding remain.
- Superwhisper dictation uses Pause for push-to-talk through Hyprland and Right Ctrl for the native recording toggle. Backtick is free for typing. The installer configures the Superwhisper backend through Omarchy and restores the native shortcuts through the app CLI. With `--skip-packages`, an existing Superwhisper installation is required for dictation. The bundle contains only the selected shortcut preferences for Superwhisper.
- The saved personal bindings, natural scrolling, flat pointer acceleration, Num Lock, Kitty font size 9, shell font base size 12, and Codex agent preference.
- A local audio widget and OSD plugin with a 150% volume range. Standard volume and Alt+volume keys use the matching volume script.
- Brave Origin, VS Code, IntelliJ IDEA OSS and Tailscale; the Tailscale daemon is enabled and its admin web-app launcher is added.
- mise tools Node, GitHub CLI, uv, Codex, Antigravity CLI, OpenCode, and Java. Java uses the personal `latest` selection. Available versions come from the destination's configured sources.
- NodeJs, FrontEnd, and Python VS Code profiles, with their captured extension lists and selected portable editing/appearance settings. Machine paths and arbitrary extension/account settings are excluded.
- Brave as the default browser, Cloudflare global DNS with Quad9 fallback, and opportunistic DNS-over-TLS.
- On detected MT7921e hardware, the captured power-saving settings and a suspend/resume unit. The PCIe boot options are added only on the matching ASUS FX506HF model.
- On the matching ASUS FX506HF, Supergfxctl and the captured Integrated-mode GPU settings, including its startup delay and available NVIDIA sleep-service enablement. These are applied for a later boot; the script does not switch a live GPU session or reboot.

The saved bindings replace the destination's `bindings.lua`, with a backup first. They replace browser/file-manager/editor/clipboard shortcuts, use Super+Ctrl+W for the network panel instead of the background picker, add monitor-specific number workspaces, and replace volume keys with the 150% controls. Other existing plugin settings are retained where possible. A managed monitor block is appended rather than discarding existing monitor configuration.

ClearWave
---------

The x86_64 installer includes the native [ClearWave build at 2caf980](https://github.com/monishPanjwani/ClearWave/commit/2caf980be7a4ba9c15153764e29554610945f7fb) with RNNoise and the saved-device login fix. It installs under the destination user's XDG data directory with a launcher, tray icons and license notices. Use `--skip-packages` to skip this app installation.

On a fresh profile the saved mic starts at graphical login as the default input. The saved Natural preset enables RNNoise, monitoring and background operation. The restore itself does not start capture. On a different machine select its physical mic and headphone output in ClearWave before relying on automatic processing. Reinstalling preserves an existing profile and its choice of login startup.

For a binary update, build the desired ClearWave revision with `./scripts/build.sh gui`, copy its release executable, notices and documentation into `assets/clearwave/app`, and update the revision above. The license archive in `app/doc` contains the release's entire `dist/licenses` tree. The normal offline build embeds those files. The optional capture refreshes settings and login preference from the installed app.

Portability and limits
----------------------

This targets **Omarchy's Lua/Quickshell edition, as installed here at 4.5**. It refuses the older configuration layout. It is not a promise that an arbitrary old or future Omarchy version has the same plugin API. It was validated against this machine's command implementations and in temporary test homes; it has not been installed on a separate fresh machine.

User paths are generated for the destination account. Super+number selects the first external display when one exists, otherwise the internal/first display. Alt+number targets the internal display. Shift moves the focused window and follows it. The original scaling/144 Hz preferences are applied only to matching panel models and advertised modes; other displays retain their monitor settings and preferred modes.

The default run **prefers proprietary NVIDIA 580xx on recognized compatible NVIDIA GPUs**. The bundled conservative PCI compatibility list is derived from NVIDIA's official 580.178.04 supported-products table, excluding Blackwell/open-only and unrecognized products. Intel/AMD-only machines and unsupported/unrecognized NVIDIA GPUs keep their existing driver. Use `--keep-gpu-driver`, `--skip-hardware`, or `--skip-packages` to avoid driver migration. The migration validates the original open-DKMS driver/header prerequisites and saves original package archives; it refuses a different starting driver state rather than guessing. Existing proprietary 580xx installations are left in place. Cliamp and Moonlight are retained unless removal is explicitly requested.

NVIDIA compatibility sources: [supported products](https://download.nvidia.com/XFree86/Linux-x86_64/580.178.04/README/supportedchips.html), [kernel-module compatibility](https://download.nvidia.com/XFree86/Linux-x86_64/580.178.04/README/kernel_open.html). The proprietary module is not supported on Blackwell/newer GPUs.

No account logins, tokens, private keys, Git identity, Wi-Fi credentials, browser history, project files, AppImages from the pre-existing data folder, or machine-specific connection profiles are included. System default software already supplied by Omarchy is not duplicated in the package list. Tool activation/downloads and some profile contents originally came from imported settings; this installer captures the portable selections rather than cloning application databases.

Useful options
--------------

```bash
# Config-only run; uses apps already on the target:
python3 omarchy-my-setup.py --skip-packages --skip-editor --skip-hardware --skip-dns

# Also reproduce removal of Cliamp and Moonlight:
python3 omarchy-my-setup.py --remove-unwanted

# Keep the target's existing GPU driver:
python3 omarchy-my-setup.py --keep-gpu-driver

# Inspect the embedded files without installing anything:
python3 omarchy-my-setup.py --extract ./personal-setup-files
```

`--skip-editor` skips the profile/settings/extension import. Omarchy's normal theme command may still synchronize the theme with an already-installed editor. `--skip-packages` skips app and mise downloads; matching hardware setup can still install Supergfxctl, so also use `--skip-hardware` for a run without package changes.

Backups and failure handling
----------------------------

Changed files are backed up under:

```
~/.local/state/omarchy/personal-setup-backups/<timestamp>/
```

The folder contains a manifest, installation log, and pre-install package list. Failures are reported; failed tool/extension/default-app commands result in a nonzero final exit status even when the desktop setup completed. If Hyprland rejects the imported configuration, the three affected Hyprland files are restored automatically and the compositor is reloaded.

To restore the backed-up **files**:

```bash
python3 omarchy-my-setup.py --restore ~/.local/state/omarchy/personal-setup-backups/<timestamp>
hyprctl reload
hyprctl configerrors
omarchy restart shell
```

File restoration does not uninstall packages, remove downloaded tools/extensions, undo service enablement, reset live DNS/service state, or revert app logins. Review those separately against the log. Reboot when appropriate after hardware/boot-file restoration. Each run preserves a separate backup; repeated runs are supported.

Development and validation
--------------------------

`installer.py` is the readable installer source. `build.py` produces the standalone distribution offline from the saved `assets/` folder. It reads current live settings only when called with `--capture`, which refreshes the explicit allowlist before building. A fresh checkout can rebuild without the old home directory, Work folder, or theme archive. `payload-manifest.json` lists every embedded asset and its SHA-256.

```bash
python3 build.py
python3 test_installer.py
```

Tests verify payload integrity, credential-file exclusions, username escaping, display selection, fallback refresh modes, temporary-home application, preservation of unrelated settings, repeated-run behavior, backup restoration, and no-write dry runs. The tests do not install packages or change the live desktop.
