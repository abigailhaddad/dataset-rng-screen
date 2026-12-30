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


for host in ["api.figshare.com", "figshare.com", "ndownloader.figshare.com", "datadryad.org", "dataverse.harvard.edu",
             "api.osf.io", "osf.io"]:
    text = get(f"https://{host}/robots.txt")
    if text:
        print(text[:1500])

for name, prefix in [("mendeley", "10.17632"), ("zenodo", "10.5281"), ("figshare", "10.6084"), ("dryad", "10.5061"),
                     ("dataverse", "10.7910"), ("osf", "10.17605")]:
    query = {"prefix": prefix, "resource-type-id": "dataset", "page[size]": 2, "sort": "-created",
             "query": f"descriptions.description:({WORDS})"}
    text = get("https://api.datacite.org/dois?" + urllib.parse.urlencode(query), 2_000_000)
    if text:
        answer = json.loads(text)
        print(name, "total", answer["meta"]["total"])
        for record in answer["data"]:
            print(" ", record["id"], record["attributes"]["url"])
