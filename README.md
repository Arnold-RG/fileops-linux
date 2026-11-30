# fileops-linux

Independent Linux CLI project for Ubuntu 24.04 LTS (Python 3.12+). No cloud services or sample metrics.

## Installation and verification

```bash
sudo apt install python3 file
python3 -m unittest discover -s tests -v
python3 fileops.py --help
```

## Optional user-level automation

Review the service paths and manually test the command before enabling it. The supplied timer moves files in Downloads hourly; enable only if you explicitly want this.

```bash
install -Dm755 fileops.py "$HOME/.local/bin/fileops.py"
mkdir -p "$HOME/.config/systemd/user"
cp systemd/* "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable --now fileops.timer
systemctl --user list-timers
journalctl --user -u fileops.service
```
Disable using `systemctl --user disable --now fileops.timer`. User sessions need a running user systemd manager; unattended operation after logout may require administrator-approved lingering.

## Evidence
Actual local test output is in TEST-RESULTS.txt. The included GitHub Actions workflow targets Ubuntu 24.04; it has not yet run remotely.

## References
- https://manpages.ubuntu.com/manpages/noble/man5/systemd.timer.5.html
- https://docs.python.org/3.12/library/os.html
- https://docs.python.org/3.12/library/tarfile.html

## Usage
```bash
python3 fileops.py "$HOME/Downloads"
python3 fileops.py "$HOME/Downloads" --apply
```
Default is preview only. Classification uses `file` MIME detection. Apply creates category folders, preserves filename conflicts, hashes data, uses exclusive hard-link creation before unlinking the original, and records planned/completed JSONL events in `.fileops-audit.jsonl`.

## Limits and recovery
Only top-level regular nonhidden files on the same filesystem; no symlinks or recursion. Do not run as root or against directories actively modified by untrusted processes. If interrupted between link and unlink, both names may remain. Review unmatched planned events and compare hashes before manually removing either copy. No automated undo or cross-filesystem moves. MIME detection is heuristic.
