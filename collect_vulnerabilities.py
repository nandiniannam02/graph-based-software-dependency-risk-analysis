
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

OSV_URL = "https://api.osv.dev/v1/query"

# Load the dependency dataset
with open("dependencies.json", "r", encoding="utf-8-sig") as file:
    dependency_tree = json.load(file)

# Collect unique package names and versions
packages = {}

def collect_packages(node):
    name = node["package_name"]
    version = node["installed_version"]

    normalized_name = re.sub(
        r"[-_.]+", "-", name
    ).lower()

    packages[(normalized_name, version)] = {
        "name": normalized_name,
        "version": version
    }

    for dependency in node.get("dependencies", []):
        collect_packages(dependency)

for root in dependency_tree:
    collect_packages(root)

print(f"Found {len(packages)} unique package versions.")

results = []
failed = []

# Check each package against OSV
for package in packages.values():
    name = package["name"]
    version = package["version"]

    print(f"Checking {name} {version}...")

    payload = {
        "package": {
            "name": name,
            "ecosystem": "PyPI"
        },
        "version": version
    }

    try:
        vulnerabilities = []
        page_token = None

        while True:
            query = dict(payload)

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

        results.append({
            "package": name,
            "version": version,
            "vulnerabilities": vulnerabilities
        })

        print(f"  Found {len(vulnerabilities)} records")

    except (requests.RequestException, ValueError) as error:
        failed.append({
            "package": name,
            "version": version,
            "error": str(error)
        })
        print(f"  ERROR: {error}")

output = {
    "source": "OSV",
    "checked_at": datetime.now(timezone.utc).isoformat(),
    "results": results,
    "failed_queries": failed
}

Path("vulnerabilities.json").write_text(
    json.dumps(output, indent=2),
    encoding="utf-8"
)

affected = sum(
    1 for item in results if item["vulnerabilities"]
)

print("\n--- SUMMARY ---")
print("Packages checked:", len(results))
print("Packages with vulnerability records:", affected)
print("Failed queries:", len(failed))
print("Saved to vulnerabilities.json")
