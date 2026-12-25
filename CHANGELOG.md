# Changelog

## Unreleased

- Recognises zsh, PowerShell and Turkish cmd "command not found", git sign-in failures, ES module and newer Docker messages.
- Ctrl+C on a running command no longer prints a traceback; prompts and progress bars show at once.
- A forgotten `--` is pointed out. Windows console code page output is read correctly.
- Log files saved by Windows PowerShell (UTF-16) are now read.
- Fixed: neoldu did not start on Python 3.11 and older (`SyntaxError`).
- 30 more errors (54 in total).
- `--json` output and `--list` of known errors.
- Piped output is shown as it arrives.

## 0.1.0

- First version: offline explanations in Turkish and English for 24 common errors.
