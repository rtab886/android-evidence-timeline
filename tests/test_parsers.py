import unittest

from android_evidence_timeline.parsers import Event, Skipped, appops, packages


class PackageTests(unittest.TestCase):
    def test_user_scope_and_package_scope(self):
        rows = list(packages([
            "Package [org.example.one] (123):",
            "  User 10:",
            "    firstInstallTime=2026-01-01 22:00:00",
            "  lastUpdateTime=2026-01-02 01:02:03",
            "Package [org.example.two] (456):",
            "  firstInstallTime=2026-01-01T12:00:00.125",
        ], "package.txt"))
        self.assertEqual([r.user for r in rows], ["10", "", ""])
        self.assertEqual(rows[2].package, "org.example.two")
        self.assertEqual(rows[2].timestamp, "2026-01-01 12:00:00.125")
        self.assertEqual(rows[1].kind, "atualizacao_registrada")

    def test_incomplete_and_impossible_dates(self):
        rows = list(packages([
            "firstInstallTime=2026-01-01 01:02:03",
            "Package [org.example.one]",
            "  lastUpdateTime=2025-02-29 10:00:00",
            "  lastUpdateTime=2026-01-01 10:00:00+0300",
            "  firstInstallTime=unknown",
        ], "package.txt"))
        self.assertEqual([r.reason for r in rows],
                         ["missing_context", "invalid_date", "unsupported_time", "unsupported_time"])

    def test_unknown_package_never_inherits_previous_name(self):
        for header in ("Package [=formula]", "Package [missing", "Other section:"):
            with self.subTest(header=header):
                rows = list(packages([
                    "Package [org.example.one]", header,
                    "  firstInstallTime=2026-01-01 01:02:03",
                ], "package.txt"))
                self.assertEqual(rows, [Skipped("package.txt", 3, "missing_context")])


class AppOpsTests(unittest.TestCase):
    header = ["  Uid u10a123:", "    Package org.example.one:", "      CAMERA (allow):"]
    access = "        Access: [fg-s] 2026-01-01 10:00:00.123 duration=+4s"
    reject = "        Reject: [bg-s] 2026-01-01 12:34:56"

    def test_access_and_reject_have_distinct_kinds(self):
        rows = list(appops(self.header + [self.access, self.reject], "appops.txt"))
        self.assertEqual(rows[0], Event("2026-01-01 10:00:00.123", "org.example.one",
                                       "10", "acesso:CAMERA", "estado=fg-s; duration=+4s",
                                       "appops.txt", 4))
        self.assertEqual(rows[1].kind, "rejeicao:CAMERA")

    def test_context_resets_before_unrelated_lines(self):
        for header in ("  Uid u0a234:", "    Package org.example.two:", "      Unknown:"):
            with self.subTest(header=header):
                rows = list(appops(self.header + [header, self.access], "appops.txt"))
                self.assertEqual(rows, [Skipped("appops.txt", 5, "missing_context")])

    def test_numeric_uid_is_not_guessed(self):
        rows = list(appops(["  Uid 10001:"] + self.header[1:] + [self.access], "ops"))
        self.assertEqual(rows[0].user, "")

    def test_unsupported_time_is_reported(self):
        rows = list(appops(self.header + [
            "        Access: [fg] 3 minutes ago",
            "        Access: [fg] 2026-01-01 10:00:00Z",
            "        Reject: [bg] 2026-01-01 25:01:00",
        ], "ops"))
        self.assertEqual([r.reason for r in rows],
                         ["unsupported_time", "unsupported_time", "invalid_date"])
