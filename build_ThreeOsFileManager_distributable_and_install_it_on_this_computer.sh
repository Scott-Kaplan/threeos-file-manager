#!/usr/bin/env bash
set -euo pipefail

SECONDS=0
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
LOG_PATH="installation-log_$(date '+%Y_%m_%d:%I_%M_%p').txt"
LOG_FILE="$SCRIPT_DIR/$LOG_PATH"
LOG_DEST="$SCRIPT_DIR/threeos-file-manager/logs/$LOG_PATH"
PREVIOUS_LOGS_BACKUP="$SCRIPT_DIR/.threeos-file-manager-logs-backup-$$"
CANCELLED=0
: > "$LOG_FILE"
exec > >(tee -a "$LOG_FILE") 2>&1
exec 3>>"$LOG_FILE"
trap '
	if [[ "$BASH_COMMAND" =~ ^(mkdir|cp|rm|mv|cd|git|sudo|python3|source|python|bash[[:space:]]+-n|bash[[:space:]]+packaging|unzip|bash[[:space:]]+install_launcher\.sh)([[:space:]]|$) ]]; then
		logged_command=$BASH_COMMAND
		for variable_name in SCRIPT_DIR LOG_FILE LOG_DEST PREVIOUS_LOGS_BACKUP DOWNLOAD_DIR DOWNLOAD_CHECK_DIR; do
			if [[ -v $variable_name ]]; then
				variable_value=${!variable_name}
				logged_command=${logged_command//\$\{$variable_name\}/$variable_value}
				logged_command=${logged_command//\$$variable_name/$variable_value}
			fi
		done
		printf "$ %s\n" "$logged_command"
	fi
' DEBUG
print_section() {
	if [[ ${2:-} == no-leading-blank ]]; then
		printf '%s\n  %s\n%s\n\n' \
			'============================================================' \
			"$1" \
			'============================================================'
	else
		printf '\n%s\n  %s\n%s\n\n' \
			'============================================================' \
			"$1" \
			'============================================================'
	fi
}
cancel_without_report() {
	trap - EXIT INT DEBUG
	set +x
	if [[ ${1:-} == interrupt ]]; then
		printf "\n\n"
	else
		printf "\n"
	fi
	rm -f -- "$LOG_FILE"
	exit 130
}
handle_interrupt() {
	CANCELLED=1
	exit 130
}
finish() {
	status=$?
	trap - EXIT
	set +x
	set +e
	mkdir -p "$SCRIPT_DIR/threeos-file-manager/logs"
	if [[ -d "$PREVIOUS_LOGS_BACKUP" ]]; then
		cp -a "$PREVIOUS_LOGS_BACKUP/." "$SCRIPT_DIR/threeos-file-manager/logs/"
		rm -rf "$PREVIOUS_LOGS_BACKUP"
	fi
	trap - DEBUG
	awk 'BEGIN { RS="\r\n|\r|\n"; ORS="\n" } !(/^(remote: )?(Counting objects|Compressing objects|Receiving objects|Resolving deltas):/ && /[0-9]+%/ && $0 !~ /done\./) { print }' "$LOG_FILE" > "$LOG_FILE.filtered"
	cat "$LOG_FILE.filtered" > "$LOG_FILE"
	rm -f "$LOG_FILE.filtered"
	mv -f "$LOG_FILE" "$LOG_DEST"
	if (( CANCELLED )); then
		printf "\nThe script was cancelled; build and installation did not complete.\n"
	elif (( status == 0 )); then
		printf "\nBuild and installation completed successfully.\n"
	else
		printf "The build and installation stopped before completion (exit status %s).\n" "$status"
	fi
	printf "Installation report: %s\n" "$LOG_DEST"
	if (( ! CANCELLED && status == 0 )); then
		elapsed=$SECONDS
		printf "The time it took to execute this script: %d Minutes %02d seconds\n" "$((elapsed / 60))" "$((elapsed % 60))"
	fi
	printf "\n"
	if (( ! CANCELLED && status == 0 )); then
		printf "The ThreeOS File Manager has been successfully installed & is available in your Application Menu!\n\n"
	fi
}
trap finish EXIT

DOWNLOAD_DIR="$HOME/Downloads"

DOWNLOAD_CHECK_DIR="$DOWNLOAD_DIR"
if [[ ! -d "$DOWNLOAD_CHECK_DIR" ]]; then
	DOWNLOAD_CHECK_DIR="$HOME"
fi

print_section "ThreeOS File Manager - build & install" no-leading-blank
printf "Available disk space required: up to 5 GB free.\n\n"
printf "Your computer's disk space utilization is:\n"
df -h "$SCRIPT_DIR" "$DOWNLOAD_CHECK_DIR" | awk 'NR == 1 || !seen[$0]++'
printf '\n'
trap 'cancel_without_report interrupt' INT
if ! read -r -p "Continue with build and installation? [y/N]: " response; then
	cancel_without_report
fi
trap - INT
case "$response" in
	[yY]|[yY][eE][sS]) ;;
	*) cancel_without_report ;;
esac
trap handle_interrupt INT

printf '\n' >&3
print_section "PREPARING SOURCE"
mkdir -p "$DOWNLOAD_DIR"

cd "$SCRIPT_DIR"
if [[ -d threeos-file-manager/logs ]]; then
	mv threeos-file-manager/logs "$PREVIOUS_LOGS_BACKUP"
fi
rm -rf threeos-file-manager
git clone --progress git@github.com:Scott-Kaplan/threeos-file-manager.git
mkdir -p threeos-file-manager/logs
if [[ -d "$PREVIOUS_LOGS_BACKUP" ]]; then
	cp -a "$PREVIOUS_LOGS_BACKUP/." threeos-file-manager/logs/
	rm -rf "$PREVIOUS_LOGS_BACKUP"
fi
cd threeos-file-manager

print_section "INSTALLING SYSTEM BUILD DEPENDENCIES"
printf "This script wants to execute this command\n$ sudo apt install python3.12-venv libxcb-cursor0\n"
if ! read -r -s -p "Proceed? [y/N]: " apt_response; then
	apt_response=
fi
printf '%s\n' "$apt_response"
case "$apt_response" in
	[yY]|[yY][eE][sS]) ;;
	*)
		printf "System package installation declined; stopping before installing dependencies.\n"
		CANCELLED=1
		exit 130
		;;
esac
sudo apt install python3.12-venv libxcb-cursor0
python3 -m venv .venv
source .venv/bin/activate
printf "\nThis script wants to execute this command\n$ python -m pip install --upgrade pip\nin the project's virtual environment.\n"
if ! read -r -s -p "Proceed? [y/N]: " pip_response; then
	pip_response=
fi
printf '%s\n' "$pip_response"
case "$pip_response" in
	[yY]|[yY][eE][sS]) ;;
	*)
		printf "Pip upgrade declined; stopping before upgrading pip.\n"
		CANCELLED=1
		exit 130
		;;
esac
python -m pip install --upgrade pip
printf "\nThis script wants to execute this command\n$ python -m pip install PySide6 psutil watchdog send2trash pyinstaller\nin the project's virtual environment.\n"
if ! read -r -s -p "Proceed? [y/N]: " dependencies_response; then
	dependencies_response=
fi
printf '%s\n' "$dependencies_response"
case "$dependencies_response" in
	[yY]|[yY][eE][sS]) ;;
	*)
		printf "Build dependency installation declined; stopping before installing Python packages.\n"
		CANCELLED=1
		exit 130
		;;
esac
python -m pip install PySide6 psutil watchdog send2trash pyinstaller
print_section "BUILDING INSTALLER"
bash -n packaging/ubuntu/install_launcher.sh
bash -n packaging/ubuntu/build_zip.sh
bash packaging/ubuntu/build_zip.sh 2>&1 | sed --unbuffered 's/ INFO: Build complete! The results are available in: .*/ INFO: Executable build finished; packaging the distributable now./'

print_section "INSTALLING APPLICATION"
mv dist/ThreeOSFileManager-ubuntu-mate-24.04.zip "$DOWNLOAD_DIR/"
cd "$DOWNLOAD_DIR"
unzip -o ThreeOSFileManager-ubuntu-mate-24.04.zip
cd ThreeOSFileManager
bash install_launcher.sh
