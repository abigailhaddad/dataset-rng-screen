import faulthandler
import tempfile
from pathlib import Path

import scan

faulthandler.enable()
real = scan.screen_file


def traced(name, content, seconds=scan.SECONDS_PER_FILE):
    print(f"file {name!r}, {len(content)} bytes, starts {content[:8]!r}", flush=True)
    return real(name, content, seconds)


scan.screen_file = traced
datasets = scan.read_list(Path("lists"), "mendeley")[:4]
for dataset in datasets:
    print("next:", dataset.doi, flush=True)
    scan.run(scan.SITES["mendeley"], [dataset], Path(tempfile.mkdtemp()), 10, -1)
