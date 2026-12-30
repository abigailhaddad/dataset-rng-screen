import json
import time
import urllib.error
import urllib.parse
import urllib.request

WORDS = "patients OR participants OR respondents OR students OR survey OR subjects OR volunteers OR clinical"


def get(url, limit=200_000):
    time.sleep(3)
    request = urllib.request.Request(url, headers={"User-Agent": "dataset-rng-screen/1.0", "Accept": "*/*"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read(limit)
            print(f"\n### {response.status} {url}\n-> {response.url.split('?')[0]}")
            return body.decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError) as error:
        print(f"\n### FAILED {url}: {error}")
        return None



text = get("https://api.figshare.com/v2/articles/35516158/versions/1", 2_000_000)
if text:
    files = json.loads(text)["files"]
    print(text[:300])
    print([(f["name"], f["size"], f["download_url"]) for f in files][:5])
    if files:
        body = get(files[0]["download_url"], 2000)
        print(len(body or ""))

for doi in ["10.5061/dryad.np5hqc094", "10.5061/dryad.6wwpzgngk"]:
    text = get("https://datadryad.org/api/v2/datasets/" + urllib.parse.quote("doi:" + doi, safe=""))
    if not text:
        continue
    version = json.loads(text)["_links"]["stash:version"]["href"]
    text = get("https://datadryad.org" + version + "/files", 2_000_000)
    if not text:
        continue
    files = json.loads(text)["_embedded"]["stash:files"]
    print([(f["path"], f["size"]) for f in files][:5])
    link = files[0]["_links"].get("stash:download", {}).get("href")
    print("download link", link)
    if link:
        body = get("https://datadryad.org" + link, 2000)
        print(len(body or ""))
