"""When the start menu's recent files were opened (nozaos-recent-times)."""

import importlib.machinery
import importlib.util
import pathlib
import sys
import tempfile
import unittest

PROGRAM = pathlib.Path(__file__).resolve().parents[2] / "system_files/usr/libexec/nozaos-recent-times"
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("recent_times", str(PROGRAM))
recent_times = importlib.util.module_from_spec(importlib.util.spec_from_loader("recent_times", loader))
loader.exec_module(recent_times)

RECORD = """<?xml version="1.0" encoding="UTF-8"?>
<xbel version="1.0">
  <bookmark href="file:///nowhere/B%C3%A1o%20c%C3%A1o.odt" added="2026-12-24T01:00:00Z" modified="2026-12-24T03:00:00Z" visited="2026-12-24T02:00:00.123456Z"/>
  <bookmark href="file:///nowhere/no-time.txt"/>
  <bookmark href="https://example.org/page" added="2026-12-24T01:00:00Z"/>
</xbel>
"""


class RecentTimes(unittest.TestCase):
    def times(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "recently-used.xbel"
            if text is not None:
                path.write_text(text, encoding="utf-8")
            return recent_times.times(path)

    def test_the_newest_of_the_three_times_counts(self):
        self.assertEqual(self.times(RECORD), {"/nowhere/Báo cáo.odt": 1798081200})

    def test_no_record_or_a_broken_one_is_no_error(self):
        self.assertEqual(self.times(None), {})
        self.assertEqual(self.times("<xbel><bookmark"), {})


if __name__ == "__main__":
    unittest.main()
