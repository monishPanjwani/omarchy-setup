#!/usr/bin/env bash
# Arch/Omarchy: opt-in switch from nvidia-open-dkms to proprietary 580xx.
# Run as your normal user in a terminal. No changes unless --install is given.
set -Eeuo pipefail

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
mode=${1:---check}
[[ $# -le 1 && ( $mode == --check || $mode == --install ) ]] || die "Usage: $0 [--check|--install]"
(( EUID != 0 )) || die 'Run as your normal user; sudo is requested when needed.'
for tool in pacman yay dkms modinfo python sudo; do
  command -v "$tool" >/dev/null || die "Missing command: $tool"
done
kernel=$(uname -r)
[[ -f /usr/lib/modules/$kernel/build/Makefile ]] || die "Install headers for running kernel $kernel first."
pacman -Q nvidia-open-dkms nvidia-utils || die 'Expected nvidia-open-dkms and nvidia-utils installation.'
targets=(nvidia-580xx-dkms nvidia-580xx-utils)
originals=(nvidia-open-dkms nvidia-utils)
for mapping in 'lib32-nvidia-utils:lib32-nvidia-580xx-utils' 'opencl-nvidia:opencl-nvidia-580xx' 'lib32-opencl-nvidia:lib32-opencl-nvidia-580xx'; do
  old=${mapping%%:*}; new=${mapping#*:}
  if pacman -Q "$old" &>/dev/null; then
    originals+=("$old")
    targets+=("$new")
  fi
done
printf '\nRunning kernel: %s\nReplacement packages: %s\n' "$kernel" "${targets[*]}"
printf '%s\n' 'This switches to the older proprietary 580 branch using the configured repositories/AUR.' \
  'It does not change Intel graphics or force Brave onto NVIDIA.' \
  'Compatibility with this kernel is only established after DKMS builds successfully.'
if [[ $mode == --check ]]; then
  printf '\nNo changes made. To install: bash %q --install\n' "$0"
  exit 0
fi

# Keep the exact currently installed packages locally before touching drivers.
backup=$(mktemp -d "$HOME/nvidia-driver-backup.XXXXXXXX")
pacman -Q > "$backup/packages-before.txt"
rollback_files=()
for pkg in "${originals[@]}"; do
  installed=$(pacman -Q "$pkg")
  found=''
  for archive in /var/cache/pacman/pkg/"$pkg"-*.pkg.tar.*; do
    [[ -f $archive && $archive != *.sig ]] || continue
    if [[ $(pacman -Qp "$archive" 2>/dev/null) == "$installed" ]]; then
      cp -- "$archive" "$backup/"
      found="$backup/${archive##*/}"
      break
    fi
  done
  [[ -n $found ]] || die "Exact rollback archive for $installed missing from /var/cache/pacman/pkg. Nothing installed. Backup: $backup"
  rollback_files+=("$found")
done
{
  printf '#!/usr/bin/env bash\nset -euo pipefail\n'
  printf 'sudo pacman -U'
  printf ' %q' "${rollback_files[@]}"
  printf '\nsudo dkms autoinstall\nsudo mkinitcpio -P\n'
  printf 'echo "Rollback finished. Check output for errors before rebooting."\n'
} > "$backup/rollback.sh"
chmod 700 "$backup/rollback.sh"
printf '\nRollback command: bash %q\n' "$backup/rollback.sh"
printf '\nReview the AUR build files and package replacement prompts below.\n'
# Use yay directly: Omarchy's AUR wrapper forces --noconfirm, whereas this
# migration needs interactive review of conflicts and AUR build recipes.
# Never pre-remove drivers or bypass dependency checks with pacman -Rdd.
trap 'printf "\nInstallation/verification failed. Do not reboot yet. Rollback: bash %q\n" "$backup/rollback.sh" >&2' ERR
yay -S --needed "${targets[@]}"
pacman -Q "${targets[@]}"
if pacman -Q nvidia-open-dkms &>/dev/null; then
  printf 'Open driver still installed; replacement was not completed.\n' >&2
  false
fi
sudo dkms autoinstall -k "$kernel"
license=$(modinfo -k "$kernel" -F license nvidia)
[[ $license == NVIDIA ]] || { printf 'Unexpected kernel module license: %s\n' "$license" >&2; false; }
module_version=$(modinfo -k "$kernel" -F version nvidia)
utils_version=$(pacman -Q nvidia-580xx-utils | awk '{print $2}')
utils_version=${utils_version#*:}
utils_version=${utils_version%-*}
[[ $module_version == "$utils_version" ]] || { printf 'Module and library versions differ.\n' >&2; false; }
sudo mkinitcpio -P
trap - ERR
printf '\nProprietary NVIDIA %s installed for %s.\n' "$module_version" "$kernel"
printf '%s\n' 'Review the build output for errors. When ready, reboot manually.' \
  'The running session retains the old loaded driver until reboot.' \
  'After reboot, run: nvidia-smi; cat /proc/driver/nvidia/version'
printf 'Rollback if needed (also usable from a TTY): bash %q\n' "$backup/rollback.sh"
