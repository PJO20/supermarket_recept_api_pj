"""Check an API over its Docker network using the Python already inside its image."""

import json
import sys
from urllib.request import Request, urlopen

base, expected_sha, expected_total = sys.argv[1:]
with urlopen(f"{base}/version", timeout=3) as response:
    actual_sha = json.load(response)["version"]
if actual_sha != expected_sha:
    raise ValueError(f"/version returned {actual_sha}, expected {expected_sha}.")

basket = {"items": [{"product_id": "apples", "quantity": 500}]}
request = Request(
    f"{base}/checkout",
    data=json.dumps(basket).encode(),
    headers={"Content-Type": "application/json"},
)
with urlopen(request, timeout=3) as response:
    actual_total = json.load(response)["total_cents"]
if actual_total != int(expected_total):
    raise ValueError(f"/checkout returned {actual_total} cents, expected {expected_total}.")
print(f"{base}  SHA {actual_sha}  |  500 g de pommes : {actual_total} centimes")
