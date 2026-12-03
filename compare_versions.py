
import json
from pathlib import Path
from datetime import datetime, timezone

import requests

# OSV vulnerability database API
OSV_URL = "https://api.osv.dev/v1/query"

# Versions selected for comparison
versions = ["3.1.4", "3.1.6"]

comparison_results = {}

for version in versions:
    print(f"\nChecking Jinja2 version {version}...")

    payload = {
        "package": {
            "name": "jinja2",
            "ecosystem": "PyPI"
        },
        "version": version
    }

    vulnerabilities = []
    page_token = None

    try:
        while True:
            query = payload.copy()

            if page_token:
                query["page_token"] = page_token

            response = requests.post(
                OSV_URL,
                json=query,
                timeout=30
            )

            response.raise_for_status()
            data = response.json()

            vulnerabilities.extend(data.get("vulns", []))
            page_token = data.get("next_page_token")

            if not page_token:
                break

        # Remove duplicate vulnerability IDs
        ids = sorted(set(
            item["id"] for item in vulnerabilities
        ))

        comparison_results[version] = {
            "package": "jinja2",
            "version": version,
            "vulnerability_ids": ids,
            "count": len(ids)
        }

        print("HTTP status:", response.status_code)
        print("Vulnerability records:", len(ids))

        for vuln_id in ids:
            print(" -", vuln_id)

    except (requests.RequestException, ValueError) as error:
        print("Error:", error)
        print("Stop and check the error before continuing.")
        raise

output = {
    "source": "OSV",
    "checked_at": datetime.now(timezone.utc).isoformat(),
    "comparison": comparison_results
}

Path("jinja2_version_comparison.json").write_text(
    json.dumps(output, indent=2),
    encoding="utf-8"
)

print("\n--- COMPARISON SUMMARY ---")

for version, result in comparison_results.items():
    print(
        f"Jinja2 {version}: "
        f"{result['count']} vulnerability records"
    )

print("\nSaved to jinja2_version_comparison.json")
