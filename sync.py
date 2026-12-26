"""Put a planner on the reMarkable, or replace its PDF there and keep the handwriting.

Usage: python3 sync.py <planner>.pdf [folder]

Needs rmapi (https://github.com/ddvk/rmapi), already paired, and pdfinfo (poppler).
On the reMarkable, the handwriting is stored apart from the PDF, by page. So the new PDF must have the same
pages in the same order, and this script refuses any other. Inspired by https://github.com/johnmaguire/remarkable-planner
"""
import datetime as dt
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

BACKUPS = Path(__file__).resolve().parent / "backups"
KEEP = 30


def run(*command, cwd=None):
    try:
        return subprocess.run(command, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    except FileNotFoundError:
        sys.exit(f"sync.py: {command[0]} is not installed")


def rmapi(*args, cwd=None):
    # Retry once: a command fails when the cloud token expires while it runs.
    for _ in range(2):
        result = run("rmapi", "-ni", *args, cwd=cwd)
        if result.returncode == 0:
            return result.stdout
    sys.exit(f"sync.py: rmapi {args[0]} failed: {(result.stderr + result.stdout).strip()}")


def layout(pdf):
    """What must not change under the handwriting: the pages, their size and the place of every link target."""
    info, targets = run("pdfinfo", str(pdf)), run("pdfinfo", "-dests", str(pdf))
    if info.returncode or targets.returncode:
        sys.exit(f"sync.py: cannot read {pdf}")
    size = re.findall(r"^(?:Pages|Page size):.*", info.stdout, re.MULTILINE)
    # The names of the days end with the time zone of the build.
    return size, re.sub(r'T00:00:00[^"]*', "", targets.stdout)


def download(path, name, folder):
    """The document as rmapi saves it: a zip with the PDF, the page list and the handwriting."""
    rmapi("get", path, cwd=folder)
    file = Path(folder, f"{name}.rmdoc")
    with zipfile.ZipFile(file) as document:
        pdf = next((n for n in document.namelist() if n.endswith(".pdf")), None)
        if pdf is None:
            sys.exit(f"sync.py: {path} is not a PDF")
        return file.read_bytes(), document.read(pdf), {n for n in document.namelist() if n.endswith(".rm")}


def main():
    pdf = Path(sys.argv[1]).resolve()
    folder = "/" + (sys.argv[2] if len(sys.argv) > 2 else "/").strip("/")
    name, path = pdf.stem, f"{folder.rstrip('/')}/{pdf.stem}"
    if not pdf.is_file():
        sys.exit(f"sync.py: {pdf} does not exist")

    if folder != "/":
        parent, _, last = folder.rpartition("/")
        if f"[d]\t{last}" not in rmapi("ls", parent or "/").splitlines():
            rmapi("mkdir", folder)
    found = rmapi("ls", folder).splitlines().count(f"[f]\t{name}")
    if found > 1:
        sys.exit(f"sync.py: {found} documents are named {path}: rename one")

    with tempfile.TemporaryDirectory() as tmp:
        strokes = set()
        if found:
            document, old, strokes = download(path, name, tmp)
            if old == pdf.read_bytes():
                print(f"sync.py: {path} is up to date")
                return
            old_pdf = Path(tmp, "old.pdf")
            old_pdf.write_bytes(old)
            if layout(old_pdf) != layout(pdf):
                sys.exit(f"sync.py: the pages of {path} and of the new PDF differ: replacing it would move your handwriting")
            BACKUPS.mkdir(exist_ok=True)
            backup = BACKUPS / f"{name}-{dt.datetime.now():%Y-%m-%dT%H%M%S}.rmdoc"
            backup.write_bytes(document)
            pattern = re.compile(re.escape(name) + r"-\d{4}-\d\d-\d\dT\d{6}\.rmdoc")
            copies = sorted(file for file in BACKUPS.iterdir() if pattern.fullmatch(file.name))
            for extra in copies[:-KEEP]:
                extra.unlink()

        rmapi("put", "--content-only", str(pdf), folder)

        # rmapi can report the success of an upload that did not reach the cloud.
        with tempfile.TemporaryDirectory() as check:
            _, new, kept = download(path, name, check)
        if new != pdf.read_bytes():
            sys.exit(f"sync.py: {path} did not change in the cloud: run this again")
        if not strokes <= kept:
            sys.exit(f"sync.py: handwritten pages are missing from {path}. The copy from before the upload is {backup}")
    print(f"sync.py: {'updated' if found else 'added'} {path}")


if __name__ == "__main__":
    main()
