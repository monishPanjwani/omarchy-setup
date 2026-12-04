#!/bin/sh
# Run from a checkout or pipe this file to sh on an existing Omarchy installation.
set -eu

main() {
    base_url=https://raw.githubusercontent.com/monishPanjwani/omarchy-setup/main
    remote=false
    if [ "${1:-}" = "--source" ]; then
        if [ "$#" -lt 2 ]; then
            echo "Usage: install.sh [--source HTTPS_BASE_URL] [installer options]" >&2
            return 2
        fi
        base_url=${2%/}
        remote=true
        shift 2
    fi
    case "$base_url" in
        https://*) ;;
        *) echo "The download source must use HTTPS." >&2; return 2 ;;
    esac
    if [ "$#" -eq 0 ]; then
        set -- --menu
    fi

    if ! command -v python3 >/dev/null; then
        echo "Python 3 is required." >&2
        return 1
    fi
    directory=$(dirname -- "$0")
    if [ "$remote" = false ] && [ -f "$0" ] && [ -f "$directory/omarchy-my-setup.py" ]; then
        installer=$directory/omarchy-my-setup.py
    else
        temporary=$(mktemp -d)
        trap 'rm -rf -- "$temporary"' EXIT
        trap 'exit 130' INT
        trap 'exit 143' TERM
        installer=$temporary/omarchy-my-setup.py
        curl -fsSL --proto '=https' --proto-redir '=https' -o "$installer" "$base_url/omarchy-my-setup.py"
        curl -fsSL --proto '=https' --proto-redir '=https' -o "$temporary/SHA256SUMS" "$base_url/SHA256SUMS"
        read -r expected filename < "$temporary/SHA256SUMS"
        actual=$(sha256sum -- "$installer")
        if [ "$filename" != omarchy-my-setup.py ] || [ "${actual%% *}" != "$expected" ]; then
            echo "Installer checksum mismatch. Retry with a fixed revision." >&2
            return 1
        fi
    fi

    if [ ! -t 0 ] && ( : </dev/tty ) 2>/dev/null; then
        python3 "$installer" "$@" </dev/tty
    else
        python3 "$installer" "$@"
    fi
}

main "$@"
