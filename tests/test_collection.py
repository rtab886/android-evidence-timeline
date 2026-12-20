import csv
import hashlib
import io
import os
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import tempfile
import unittest

from android_evidence_timeline.cli import main
from android_evidence_timeline.collection import APPOPS_PATHS, PACKAGE_PATHS, collect
from android_evidence_timeline.report import FIELDS

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "synthetic"
PACKAGE = b"Package [org.example.app]\r\n  firstInstallTime=2026-07-08 03:04:05\r\n"
OPS = (b"Uid u0a123:\n  Package org.example.app:\n    CAMERA (allow):\n"
       b'      Access: [fg] 2026-07-08 03:04:05.001 text="sample, with comma"\n')


class CollectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "private-input"
        self.root.mkdir()
        self.dest = Path(tmp.name) / "reports"

    def run_cli(self, code=0, *extra):
        self.stdout = io.StringIO()
        self.stderr = io.StringIO()
        with redirect_stdout(self.stdout), redirect_stderr(self.stderr):
            status = main([str(self.root), "--destino", str(self.dest), *extra])
        self.assertEqual(status, code, self.stderr.getvalue())

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def test_documented_synthetic_example(self):
        data = collect(EXAMPLE)
        self.assertEqual(len(data.events), 7)
        self.assertEqual(len(data.hashes), 4)
        self.assertEqual(data.skipped, [])
        self.assertEqual([(e.source, e.line) for e in data.events], [
            ("package.txt", 5), ("package.txt", 9), ("package.txt", 7),
            ("appops.txt", 5), ("appops.txt", 9), ("appops.txt", 13), ("package.txt", 3),
        ])

    def test_precedence_is_explicit_and_ignores_duplicates(self):
        for path in PACKAGE_PATHS:
            self.write(path, PACKAGE)
        for path in APPOPS_PATHS:
            self.write(path, OPS)
        data = collect(self.root)
        self.assertEqual(len(data.events), 2)
        self.assertEqual(list(data.hashes), [PACKAGE_PATHS[0], APPOPS_PATHS[0]])
        self.assertEqual(data.ignored, [*PACKAGE_PATHS[1:], *APPOPS_PATHS[1:]])

    def test_legacy_flat_file_names(self):
        self.write("permissoes-pacotes.txt", PACKAGE)
        self.write("appops-geral.txt", OPS)
        self.assertEqual(len(collect(self.root).events), 2)

    def test_input_bytes_unchanged_and_manifest_matches(self):
        content = b"\xef\xbb\xbf" + PACKAGE + b"\xff\n"
        self.write("package.txt", content)
        self.write("unrelated.txt", b"private")
        self.run_cli()
        output, = self.dest.iterdir()
        self.assertEqual((self.root / "package.txt").read_bytes(), content)
        self.assertEqual((output / "fontes-sha256.txt").read_text(encoding="utf-8"),
                         f"{hashlib.sha256(content).hexdigest()}  package.txt\n")
        self.assertIn("Linhas com erro de UTF-8 — 1", (output / "LEIA-ME.md").read_text("utf-8"))
        for file in output.iterdir():
            self.assertNotIn(str(self.root), file.read_text("utf-8"))
            self.assertNotIn("unrelated.txt", file.read_text("utf-8"))

    def test_csv_roundtrip_and_english_report(self):
        self.write("appops.txt", OPS)
        self.run_cli(0, "--lang", "en")
        output, = self.dest.iterdir()
        with (output / "eventos.csv").open(encoding="utf-8", newline="") as stream:
            table = csv.DictReader(stream)
            self.assertEqual(table.fieldnames, list(FIELDS))
            row, = table
        self.assertEqual(row["detalhe"], 'estado=fg; text="sample, with comma"')
        self.assertEqual(row["linha"], "4")
        self.assertIn("## Interpretation", (output / "LEIA-ME.md").read_text("utf-8"))

    def test_reruns_never_reuse_reports(self):
        self.write("package.txt", PACKAGE)
        self.run_cli()
        self.run_cli()
        outputs = list(self.dest.iterdir())
        self.assertEqual(len(outputs), 2)
        for out in outputs:
            self.assertEqual({p.name for p in out.iterdir()},
                             {"eventos.csv", "eventos.txt", "LEIA-ME.md", "fontes-sha256.txt"})
            if os.name == "posix":
                for file in [out, *out.iterdir()]:
                    self.assertEqual(file.stat().st_mode & 0o077, 0)

    def test_unsupported_collection(self):
        self.write("horario.txt", b"time only")
        self.run_cli(1)
        self.assertFalse(self.dest.exists())

    def test_zero_events_is_a_distinct_result(self):
        self.write("package.txt", PACKAGE.replace(b"2026-07", b"2026-17"))
        self.run_cli(3)
        output, = self.dest.iterdir()
        report = (output / "LEIA-ME.md").read_text("utf-8")
        self.assertIn("Nenhum evento reconhecido", report)
        self.assertIn("package.txt:2 — invalid_date", report)

    def test_early_date_is_flagged_and_clock_is_literal(self):
        self.write("package.txt", PACKAGE.replace(b"2026", b"1970"))
        self.write("horario.txt", b"clock\n# unexpected heading")
        self.run_cli()
        output, = self.dest.iterdir()
        report = (output / "LEIA-ME.md").read_text("utf-8")
        self.assertIn("Datas anteriores a 2000 — 1", report)
        self.assertIn("\n    # unexpected heading", report)

    def test_partial_result_warns_without_losing_valid_records(self):
        self.write("package.txt", PACKAGE)
        self.write("appops.txt", b"Access: [fg] unknown\n")
        self.run_cli()
        self.assertIn("LEIA-ME.md", self.stderr.getvalue())
        output, = self.dest.iterdir()
        self.assertIn("appops.txt:1", (output / "LEIA-ME.md").read_text("utf-8"))

    def test_output_inside_collection_is_refused(self):
        self.write("package.txt", PACKAGE)
        self.dest = self.root / "results"
        self.run_cli(1)
        self.assertFalse(self.dest.exists())

    def test_directory_cannot_stand_in_for_input_file(self):
        (self.root / "appops.txt").mkdir()
        self.run_cli(1)
        self.assertFalse(self.dest.exists())

    @unittest.skipUnless(os.name == "posix", "requires POSIX symlinks")
    def test_symbolic_link_to_file_is_refused(self):
        self.write("unrelated.txt", PACKAGE)
        (self.root / "package.txt").symlink_to("unrelated.txt")
        self.run_cli(1)
        self.assertFalse(self.dest.exists())

    @unittest.skipUnless(os.name == "posix", "requires POSIX symlinks")
    def test_symbolic_link_to_folder_is_refused(self):
        self.write("private/permissoes.txt", PACKAGE)
        (self.root / "02-autorizacoes").symlink_to("private", target_is_directory=True)
        self.run_cli(1)
        self.assertFalse(self.dest.exists())
