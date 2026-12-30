import time
import urllib.request

import scan

open_url = urllib.request.urlopen
urllib.request.urlopen = lambda request, timeout: open_url(request, timeout=300)

for name in ["figshare", "mendeley"]:
    before = "2026-12-31T00:00:00Z"
    for page in range(5):
        start = time.monotonic()
        records = scan.listing_page(scan.SITES[name].prefix, before)
        print(name, page, "seconds", round(time.monotonic() - start), flush=True)
        if not records:
            print(name, page, "empty", before)
            break
        created = [r["attributes"]["created"] for r in records]
        print(name, page, "before", before, "records", len(records), "first", created[0], "last", created[-1],
              "oldest", min(created))
        if created[-1] == before:
            break
        before = created[-1]
