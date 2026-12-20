"""Regression tests for untrusted text at the report boundary."""

import csv
import hashlib
from pathlib import Path
import tempfile
import unittest

from android_evidence_timeline.collection import Timeline, collect
from android_evidence_timeline.parsers import Event
from android_evidence_timeline.report import write_report


class ReportTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.inputs = self.root / "inputs"
        self.inputs.mkdir()

    def test_appops_controls_are_visible_in_both_formats(self):
        raw = (
            "Uid u0a123:\n"
            "  Package org.example.notes:\n"
            "    CAMERA (allow):\n"
            '      Access: [fg\x1b] 2026-02-05 10:00:00 texto="ação, café" | x\x07y\u202e!\n'
            "      Reject: [bg\x9b] 2026-02-05 10:00:01 literal=\\x1b\n"
        ).encode("utf-8")
        source = self.inputs / "appops.txt"
        source.write_bytes(raw)
        data = collect(self.inputs)
        expected = [
            r'estado=fg\x1b; texto="ação, café" \x7c x\x07y\u202e!',
            r"estado=bg\x9b; literal=\\x1b",
        ]
        report = write_report(data, self.root, "pt")
        with (report / "eventos.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([r["detalhe"] for r in rows], expected)
        self.assertEqual([r["linha"] for r in rows], ["4", "5"])
        lines = (report / "eventos.txt").read_text("utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        for line, detail in zip(lines, expected):
            self.assertEqual(line.count(" | "), 5)
            self.assertIn(f" | {detail} | appops.txt:", line)
        self.assertEqual(source.read_bytes(), raw)
        self.assertIn("\x1b", data.events[0].detail)
        self.assertEqual((report / "fontes-sha256.txt").read_text("utf-8"),
                         f"{hashlib.sha256(raw).hexdigest()}  appops.txt\n")

    def test_clock_preserves_physical_lines_only(self):
        raw = "a\x1bb\x85c\rD\u2028E\u2029F\u2066G\u2069\r\n# segunda | hora\n"
        (self.inputs / "horario.txt").write_bytes(raw.encode("utf-8"))
        (self.inputs / "package.txt").write_bytes(b"")
        data = collect(self.inputs)
        expected = (r"    a\x1bb\x85c\x0dD\u2028E\u2029F\u2066G\u2069" + "\n"
                    r"    # segunda \x7c hora" + "\n")
        for lang in ("pt", "en"):
            with self.subTest(lang=lang):
                report = write_report(data, self.root, lang)
                notes = (report / "LEIA-ME.md").read_text("utf-8")
                self.assertIn(expected, notes)
                self.assertNotIn("\x1b", notes)

    def test_control_ranges_cannot_add_rows_or_fields(self):
        codes = [*range(32), *range(127, 160), 0x061C, 0x200E, 0x200F,
                 *range(0x202A, 0x202F), *range(0x2066, 0x206A), 0xFEFF, 0xE0001]
        chars = "".join(map(chr, codes))
        event = Event("2026-02-05 10:00:00", "org.example.notes", "0",
                      "acesso:CAMERA", chars, "appops.txt", 4)
        out = write_report(Timeline(events=[event]), self.root, "en")
        text = (out / "eventos.txt").read_text("utf-8")
        self.assertEqual(len(text.splitlines()), 1)
        with (out / "eventos.csv").open(encoding="utf-8", newline="") as stream:
            row, = csv.DictReader(stream)
        self.assertTrue(row["detalhe"].isascii())
        self.assertTrue(row["detalhe"].isprintable())
        self.assertIn(row["detalhe"], text)
        self.assertEqual(row["detalhe"].count("\\"), len(codes))

    def test_printable_unicode_and_literal_escapes_remain_distinct(self):
        event = Event("2026-02-05 10:00:00", "org.example.notes", "",
                      "acesso:CAMERA", "São Paulo · 東京 | \\x7c", "appops.txt", 4)
        out = write_report(Timeline(events=[event]), self.root, "pt")
        self.assertIn(r"São Paulo · 東京 \x7c \\x7c", (out / "eventos.txt").read_text("utf-8"))
