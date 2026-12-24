#!/usr/bin/env python3
"""neoldu: explain the error in your terminal, in Turkish or English, without sending it anywhere."""

from __future__ import annotations

import argparse
import json
import locale
import os
import re
import shutil
import subprocess
import sys
from collections import deque
from pathlib import Path
from typing import NamedTuple

__version__ = "0.1.0"
ERRORS = Path(__file__).resolve().parent / "errors"
KEEP_LINES = 2000
_ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")


class Explanation(NamedTuple):
    id: str
    title: str
    why: str
    fix: str


def load_errors(folder: Path = ERRORS) -> dict[str, dict]:
    return {p.relative_to(folder).with_suffix("").as_posix(): json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(folder.rglob("*.json"))}


def explain(text: str, lang: str = "en", limit: int = 3) -> list[Explanation]:
    """Known errors found in ``text``, in the order they appear."""
    text = _ANSI.sub("", text).replace("\r\n", "\n")
    found = []
    for name, entry in load_errors().items():
        match = re.search(entry["pattern"], text, re.M)
        if match:
            values = {k: (v or "").strip() for k, v in match.groupdict().items()}
            words = entry[lang]
            # Only the named groups are replaced, so braces elsewhere in the text stay as they are.
            fill = lambda s: re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), m.group()), s)  # noqa: E731
            found.append((match.start(), Explanation(name, fill(words["title"]), fill(words["why"]), fill(words["fix"]))))
    return [e for _, e in sorted(found)][:limit]


def default_lang() -> str:
    for name in ("NEOLDU_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(name)
        if value:
            return "tr" if value.lower().startswith("tr") else "en"
    system = (locale.getlocale()[0] or "").lower()
    return "tr" if system.startswith(("tr", "turkish")) else "en"


def run(command: list[str], out) -> tuple[int, str]:
    """Runs the command, shows its output as it comes and keeps the end of it."""
    program = shutil.which(command[0]) or command[0]
    try:
        process = subprocess.Popen([program, *command[1:]], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except FileNotFoundError:
        message = f"{command[0]}: command not found"
        print(message, file=sys.stderr)
        return 127, message
    except PermissionError:
        message = f"{command[0]}: Permission denied"
        print(message, file=sys.stderr)
        return 126, message
    kept: deque[str] = deque(maxlen=KEEP_LINES)
    assert process.stdout is not None
    for raw in process.stdout:
        out.buffer.write(raw)
        out.flush()
        kept.append(raw.decode("utf-8", errors="replace"))
    return process.wait(), "".join(kept)


def read_pipe(out) -> str:
    """Passes piped input through line by line, so a long build stays visible, and keeps the end of it."""
    kept: deque[str] = deque(maxlen=KEEP_LINES)
    for raw in iter(sys.stdin.buffer.readline, b""):
        out.buffer.write(raw)
        out.flush()
        kept.append(raw.decode("utf-8", errors="replace"))
    return "".join(kept)


def decode(data: bytes) -> str:
    """Windows PowerShell 5 writes ``> build.log`` as UTF-16; everything else is read as UTF-8."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", errors="replace")
    return data.decode("utf-8-sig", errors="replace")


def report(found: list[Explanation], lang: str) -> None:
    why, fix = ("Neden", "Çözüm") if lang == "tr" else ("Why", "Fix")
    for e in found:
        print(f"\n● {e.title}\n  {why}: {e.why}\n  {fix}: {e.fix}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    argv = sys.argv[1:] if argv is None else argv
    command: list[str] = []
    if "--" in argv:
        at = argv.index("--")
        argv, command = argv[:at], argv[at + 1:]
    parser = argparse.ArgumentParser(
        prog="neoldu", usage="neoldu [options] -- COMMAND...  |  COMMAND 2>&1 | neoldu  |  neoldu LOGFILE",
        description="Explain the error in your terminal. Works offline.")
    parser.add_argument("file", nargs="?", help="a log file to explain")
    parser.add_argument("--lang", choices=["tr", "en"], default=None)
    parser.add_argument("--json", action="store_true", help="print the explanations as JSON on standard output")
    parser.add_argument("--list", action="store_true", help="list the errors neoldu knows")
    parser.add_argument("--version", action="version", version=f"neoldu {__version__}")
    args = parser.parse_args(argv)
    lang = args.lang or default_lang()

    if args.list:
        for name, entry in load_errors().items():
            # A named group stands for something in your own output, so it is shown as an ellipsis.
            title = re.sub(r"\{\w+\}", "…", entry[lang]["title"])
            print(f"{name}  {title}")
        return 0

    if command:
        # With --json, standard output carries only the JSON, so the command's output goes to stderr.
        code, text = run(command, sys.stderr if args.json else sys.stdout)
        if code == 0:
            return 0
    elif args.file:
        try:
            text = decode(Path(args.file).read_bytes())
        except OSError as error:
            print(f"neoldu: {error}", file=sys.stderr)
            return 2
        code = 0
    elif not sys.stdin.isatty():
        text = read_pipe(sys.stderr if args.json else sys.stdout)
        code = 0
    else:
        parser.print_help()
        return 2

    found = explain(text, lang)
    if args.json:
        print(json.dumps([e._asdict() for e in found], ensure_ascii=False, indent=2))
        return code
    report(found, lang)
    if not found:
        print("\nneoldu: bu hatayı henüz tanımıyorum." if lang == "tr" else "\nneoldu: I do not know this error yet.",
              "https://github.com/z00mggwp/neoldu/issues/new", file=sys.stderr)
    return code


