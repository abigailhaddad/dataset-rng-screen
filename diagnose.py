import subprocess
import sys
import tempfile
from pathlib import Path

import scan

dataset = next(d for d in scan.read_list(Path("lists"), "mendeley") if d.doi == "10.17632/kjbw9vdmx9.1")
files, _ = scan.mendeley_files(dataset)
chosen, problems = scan.choose_files(files)
print("files:", [(name, size) for name, size, _ in files], problems, flush=True)
path = Path(tempfile.mkdtemp()) / "file.sav"
name, _, link = next(f for f in chosen if f[0].endswith(".sav"))
path.write_bytes(scan.fetch(link, scan.MAX_FILE_BYTES))

code = """
import sys, pyreadstat
limit = int(sys.argv[2])
table = pyreadstat.read_sav(sys.argv[1], **({'row_limit': limit} if limit else {}))[0]
print(pyreadstat.__version__, 'row_limit', limit, 'read', table.shape, flush=True)
"""
for version in ["1.3.9", "1.3.8", "1.3.7", "1.3.6", "1.3.5"]:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", f"pyreadstat=={version}"], check=True)
    for limit in ["20000", "0"]:
        done = subprocess.run([sys.executable, "-c", code, str(path), limit])
        print(f"pyreadstat {version} row_limit {limit}: exit {done.returncode}", flush=True)
