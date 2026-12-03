
import json
from datetime import datetime, timezone
from pathlib import Path
import requests

URL = "https://api.osv.dev/v1/query"

payload = {
    "package": {
        "name": "urllib3",
        "ecosystem": "PyPI"
    },
    "version": "1.26.18"
}

vulnerabilities = {}
page_token = None

while True:
    query = payload.copy()
    if page_token:
        query["page_token"] = page_token

    response = requests.post(URL, json=query, timeout=30)
    response.raise_for_status()
    data = response.json()

    for vulnerability in data.get("vulns", []):
        vulnerabilities[vulnerability["id"]] = vulnerability

    page_token = data.get("next_page_token")
    if not page_token:
        break

output = {
    "source": "OSV",
    "checked_at": datetime.now(timezone.utc).isoformat(),
    "package": "urllib3",
    "version": "1.26.18",
    "vulnerabilities": list(vulnerabilities.values())
}

Path("urllib3_vulnerabilities.json").write_text(
    json.dumps(output, indent=2),
    encoding="utf-8"
)

print("\n--- URLLIB3 VULNERABILITY SUMMARY ---")
print("Package: urllib3")
print("Version: 1.26.18")
print("Vulnerability records:", len(vulnerabilities))

for vuln in vulnerabilities.values():
    print("ID:", vuln["id"])
    print("Aliases:", ", ".join(vuln.get("aliases", [])))

print("\nSaved to urllib3_vulnerabilities.json")
