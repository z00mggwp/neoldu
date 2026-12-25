import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO, TextIOWrapper
from pathlib import Path
from unittest import mock

from neoldu import default_lang, explain, load_errors, main


class ErrorFileTests(unittest.TestCase):
    def test_every_file_is_complete_and_explains_its_own_example(self):
        errors = load_errors()
        self.assertTrue(errors)
        for name, entry in errors.items():
            with self.subTest(name):
                groups = set(re.compile(entry["pattern"], re.M).groupindex)
                for lang in ("en", "tr"):
                    self.assertEqual(set(entry[lang]), {"title", "why", "fix"})
                    used = {m for text in entry[lang].values() for m in re.findall(r"\{(\w+)\}", text)}
                    self.assertLessEqual(used, groups)
                    found = [e for e in explain(entry["example"], lang, limit=99) if e.id == name]
                    self.assertEqual(len(found), 1, "the example does not match")
                    self.assertNotRegex(" ".join(found[0][1:]), r"\{\w+\}")


class BehaviourTests(unittest.TestCase):
    def test_unrelated_text_explains_nothing(self):
        self.assertEqual(explain("Build succeeded. 0 warnings. File not found handling: ok"), [])

    def test_order_colours_and_groups(self):
        text = "\x1b[31mfatal: not a git repository\x1b[0m\r\nModuleNotFoundError: No module named 'yaml'\r\n"
        found = explain(text, "en")
        self.assertEqual([e.id for e in found], ["git/not-a-repository", "python/module-not-found"])
        self.assertIn("yaml", found[1].title)

    def test_language_follows_the_environment(self):
        with mock.patch.dict("os.environ", {"NEOLDU_LANG": "tr_TR.UTF-8"}):
            self.assertEqual(default_lang(), "tr")

    def test_keeps_the_exit_code_of_the_command(self):
        err = StringIO()
        script = "import sys; print('EADDRINUSE :::3000'); sys.exit(3)"
        out = TextIOWrapper(BytesIO())
        with redirect_stderr(err), redirect_stdout(out):
            code = main(["--lang", "tr", "--", sys.executable, "-c", script])
        self.assertEqual(code, 3)
        self.assertIn(b"EADDRINUSE", out.buffer.getvalue())
        self.assertIn("3000 portu dolu", err.getvalue())
        with redirect_stderr(StringIO()) as missing:
            self.assertEqual(main(["--lang", "en", "--", "no-such-command-here"]), 127)
        self.assertIn("was not found", missing.getvalue())


class FirstRunTests(unittest.TestCase):
    def test_forgotten_double_dash_is_pointed_out(self):
        err = StringIO()
        with redirect_stderr(err), self.assertRaises(SystemExit):
            main(["--lang", "en", "npm", "run", "dev"])
        self.assertIn("neoldu -- npm run dev", err.getvalue())

    def test_ctrl_c_ends_quietly(self):
        err = StringIO()
        with mock.patch("neoldu.relay", side_effect=KeyboardInterrupt), redirect_stderr(err):
            code = main(["--lang", "en", "--", sys.executable, "-c", "pass"])
        self.assertEqual((code, err.getvalue()), (130, ""))


class RealOutputTests(unittest.TestCase):
    def test_messages_from_other_shells_and_newer_tools(self):
        cases = {
            "Error [ERR_MODULE_NOT_FOUND]: Cannot find package 'express' imported from /a/b.mjs": "node/cannot-find-module",
            "zsh: command not found: pnpm": "shell/command-not-found",
            "sh: 1: vite: not found": "shell/command-not-found",
            "'node' iç ya da dış komut, çalıştırılabilir\nprogram ya da toplu iş dosyası olarak tanınmıyor.": "shell/windows-not-recognized",
            "    + CategoryInfo          : ObjectNotFound: (node:String) [], CommandNotFoundException": "shell/powershell-not-recognized",
            "    + CategoryInfo          : SecurityError: (:) [], PSSecurityException\n"
            "    + FullyQualifiedErrorId : UnauthorizedAccess": "shell/powershell-scripts-disabled",
            "failed to connect to the docker API at unix:///var/run/docker.sock": "docker/daemon-not-running",
            "remote: Support for password authentication was removed on August 13, 2021.": "git/auth-failed",
        }
        for text, expected in cases.items():
            with self.subTest(expected):
                self.assertEqual([e.id for e in explain(text)], [expected])


class PipeTests(unittest.TestCase):
    def test_piped_output_is_passed_through_and_explained(self):
        data = b"building\nfatal: not a git repository\n"
        out, err = TextIOWrapper(BytesIO()), StringIO()
        with mock.patch("sys.stdin", TextIOWrapper(BytesIO(data))), redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main(["--lang", "en"]), 0)
        self.assertEqual(out.buffer.getvalue(), data)
        self.assertIn("not a git repository", err.getvalue())


class OptionTests(unittest.TestCase):
    def test_reads_logs_saved_by_windows_powershell(self):
        with tempfile.TemporaryDirectory() as folder:
            for encoding in ("utf-16", "utf-8-sig"):
                log = Path(folder) / "build.log"
                log.write_text("fatal: not a git repository\r\n", encoding=encoding)
                err = StringIO()
                with redirect_stderr(err):
                    self.assertEqual(main(["--lang", "en", str(log)]), 0)
                self.assertIn("not a git repository", err.getvalue())

    def test_json_keeps_standard_output_clean(self):
        script = "print('fatal: not a git repository'); raise SystemExit(1)"
        out, err = StringIO(), TextIOWrapper(BytesIO())
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--json", "--lang", "en", "--", sys.executable, "-c", script])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out.getvalue())[0]["id"], "git/not-a-repository")
        self.assertIn(b"fatal:", err.buffer.getvalue())

    def test_list_names_every_error(self):
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["--list", "--lang", "tr"]), 0)
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), len(load_errors()))
        self.assertNotRegex(out.getvalue(), r"\{\w+\}")


if __name__ == "__main__":
    unittest.main()
