
import requests

OSV_URL = "https://api.osv.dev/v1/query"


def fetch_osv_vulnerabilities(packages, progress_callback=None):
    """
    Check OSV for every resolved Python package version.

    Returns:
        results: successful package queries and their OSV records
        errors: packages that could not be checked
    """

    results = []
    errors = []

    with requests.Session() as http:

        for index, package in enumerate(packages):
            name = package["package"]
            version = package["version"]

            package_id = f"{name}@{version}"

            payload = {
                "package": {
                    "name": name,
                    "ecosystem": "PyPI"
                },
                "version": version
            }

            vulnerabilities = {}
            seen_pages = set()

            try:
                while True:
                    response = http.post(
                        OSV_URL,
                        json=payload,
                        timeout=30
                    )

                    response.raise_for_status()
                    data = response.json()

                    for vulnerability in data.get("vulns", []):
                        vulnerabilities[vulnerability["id"]] = (
                            vulnerability
                        )

                    next_token = data.get("next_page_token")

                    if not next_token:
                        break

                    if next_token in seen_pages:
                        raise RuntimeError(
                            "OSV returned a repeated page token."
                        )

                    seen_pages.add(next_token)
                    payload["page_token"] = next_token

                records = list(vulnerabilities.values())

                # Distinct CVEs from IDs and aliases
                cve_ids = set()

                for vulnerability in records:
                    identifiers = [
                        vulnerability["id"],
                        *vulnerability.get("aliases", [])
                    ]

                    for identifier in identifiers:
                        if identifier.startswith("CVE-"):
                            cve_ids.add(identifier)

                results.append({
                    "package": name,
                    "version": version,
                    "packageId": package_id,
                    "advisoryRecords": len(records),
                    "distinctCVEs": len(cve_ids),
                    "cveIds": sorted(cve_ids),
                    "vulnerabilities": records
                })

            except (requests.RequestException,
                    ValueError, RuntimeError) as error:

                errors.append({
                    "packageId": package_id,
                    "error": str(error)
                })

            if progress_callback:
                progress_callback(
                    index + 1,
                    len(packages),
                    package_id
                )

    return results, errors
