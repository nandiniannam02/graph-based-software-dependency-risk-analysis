
import requests
import json

# OSV API endpoint
URL = "https://api.osv.dev/v1/query"

# Updated package details
package_name = "urllib3"
package_version = "2.5.0"

payload = {
    "package": {
        "name": package_name,
        "ecosystem": "PyPI"
    },
    "version": package_version
}

print("Checking OSV vulnerabilities...")
print("Package:", package_name)
print("Version:", package_version)

# Send request to OSV API
response = requests.post(
    URL,
    json=payload,
    timeout=30
)

response.raise_for_status()

# Convert JSON response into Python dictionary
data = response.json()

vulnerabilities = data.get("vulns", [])

# Extract distinct CVE identifiers
cve_ids = set()

for vuln in vulnerabilities:
    identifiers = [vuln["id"]] + vuln.get("aliases", [])

    for identifier in identifiers:
        if identifier.startswith("CVE-"):
            cve_ids.add(identifier)

# Save using the same structure as our historical data
result = {
    "package": package_name,
    "version": package_version,
    "vulnerabilities": vulnerabilities
}

with open(
    "urllib3_updated_vulnerabilities.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(result, file, indent=2)

print("\nOSV query completed!")
print("OSV advisory records:", len(vulnerabilities))
print("Distinct CVE identifiers:", len(cve_ids))

print("\nCVE identifiers:")
for cve in sorted(cve_ids):
    print("-", cve)

print("\nSaved to urllib3_updated_vulnerabilities.json")
