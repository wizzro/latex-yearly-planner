"""Test sync.py against a stand-in for rmapi that keeps the documents in a directory. Usage: python3 test_sync.py"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RMAPI = """#!/usr/bin/env python3
import os, shutil, sys, time, zipfile
from pathlib import Path
cloud = Path(os.environ["CLOUD"])
# update.sh sets a date that zip files cannot hold.
os.environ.pop("SOURCE_DATE_EPOCH", None)
if os.environ.get("HANG"):
    time.sleep(30)
command, *args = [a for a in sys.argv[1:] if a not in ("-ni", "--content-only")]
if command == "ls":
    for f in sorted((cloud / args[0].strip("/")).iterdir()):
        print(f"[d]\\t{f.name}" if f.is_dir() else f"[f]\\t{f.stem}")
elif command == "mkdir":
    (cloud / args[0].strip("/")).mkdir()
elif command == "get":
    source = cloud / (args[0].strip("/") + ".zip")
    shutil.copy(source, source.stem + ".rmdoc")
elif command == "put" and not os.environ.get("LOSE_UPLOADS"):
    target = cloud / args[1].strip("/") / (Path(args[0]).stem + ".zip")
    files = {}
    if target.exists():
        with zipfile.ZipFile(target) as z:
            files = {n: z.read(n) for n in z.namelist()}
    files["id.pdf"] = Path(args[0]).read_bytes()
    with zipfile.ZipFile(target, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
"""


def make_pdf(pages, note="", target_y=100):
    """A small PDF with a link target on each page."""
    kids = " ".join(f"{3 + n} 0 R" for n in range(pages))
    names = " ".join(f"(d{n}) [{3 + n} 0 R /XYZ 10 {target_y} null]" for n in range(pages))
    objects = [f"<</Type/Catalog/Pages 2 0 R/Names<</Dests<</Names[{names}]>>>>>>", f"<</Type/Pages/Count {pages}/Kids[{kids}]>>"]
    objects += ["<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>"] * pages
    out, offsets = f"%PDF-1.5\n%{note}\n", []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj{body}endobj\n"
    start = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010} 00000 n \n" for o in offsets)
    return (out + f"trailer<</Size {len(objects) + 1}/Root 1 0 R>>\nstartxref\n{start}\n%%EOF\n").encode()


class SyncTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        for name in ("bin", "cloud"):
            (self.dir / name).mkdir()
        shutil.copy(HERE / "sync.py", self.dir)
        (self.dir / "bin/rmapi").write_text(RMAPI)
        (self.dir / "bin/rmapi").chmod(0o755)
        self.document = self.dir / "cloud/Agenda/planner.zip"

    def sync(self, pdf, **env):
        (self.dir / "planner.pdf").write_bytes(pdf)
        env = {**os.environ, "PATH": f"{self.dir / 'bin'}:{os.environ['PATH']}", "CLOUD": str(self.dir / "cloud"), **env}
        result = subprocess.run([sys.executable, "sync.py", "planner.pdf", "/Agenda"], cwd=self.dir, env=env, capture_output=True, text=True)
        return result.returncode, result.stdout + result.stderr

    def write_by_hand(self):
        with zipfile.ZipFile(self.document, "a") as z:
            z.writestr("id/page1.rm", b"strokes")

    def content(self, name):
        with zipfile.ZipFile(self.document) as z:
            return z.read(name)

    def test_update_keeps_handwriting_and_a_backup(self):
        self.assertIn("added /Agenda/planner", self.sync(make_pdf(3))[1])
        self.write_by_hand()
        new = make_pdf(3, "new event")
        self.assertEqual(self.sync(new), (0, "sync.py: updated /Agenda/planner\n"))
        self.assertEqual(self.content("id.pdf"), new)
        self.assertEqual(self.content("id/page1.rm"), b"strokes")
        backup, = (self.dir / "backups").iterdir()
        with zipfile.ZipFile(backup) as z:
            self.assertEqual((z.read("id.pdf"), z.read("id/page1.rm")), (make_pdf(3), b"strokes"))
        self.assertIn("up to date", self.sync(new)[1])
        self.assertEqual(len(list((self.dir / "backups").iterdir())), 1)

    def test_other_layouts_are_refused(self):
        self.sync(make_pdf(3))
        for other in (make_pdf(4), make_pdf(3, target_y=90)):
            code, output = self.sync(other)
            self.assertEqual(code, 1)
            self.assertIn("would move your handwriting", output)
            self.assertEqual(self.content("id.pdf"), make_pdf(3))

    def test_lost_upload_is_reported(self):
        self.sync(make_pdf(3))
        code, output = self.sync(make_pdf(3, "new"), LOSE_UPLOADS="1")
        self.assertEqual(code, 1)
        self.assertIn("did not change in the cloud", output)

    def test_stuck_rmapi_is_stopped(self):
        code, output = self.sync(make_pdf(3), HANG="1", RMAPI_TIMEOUT="1")
        self.assertEqual(code, 1)
        self.assertIn("did not finish in 1 seconds", output)

    def test_old_backups_are_removed(self):
        self.sync(make_pdf(3))
        (self.dir / "backups").mkdir()
        for n in range(35):
            (self.dir / f"backups/planner-2026-01-01T0000{n:02}.rmdoc").touch()
        (self.dir / "backups/planner-2-2026-01-01T000000.rmdoc").touch()
        self.sync(make_pdf(3, "new"))
        self.assertEqual(len(list((self.dir / "backups").glob("planner-2026*"))), 30)
        self.assertTrue((self.dir / "backups/planner-2-2026-01-01T000000.rmdoc").exists())


if __name__ == "__main__":
    unittest.main()
