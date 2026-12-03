
import json
import re
from pathlib import Path
from packaging.requirements import Requirement

def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()

# Read the previously generated pip resolution report
with open(
    "requests_historical_resolution.json",
    encoding="utf-8-sig"
) as file:
    report = json.load(file)

packages = {}
relationships = set()

# Collect the resolved package versions
for item in report["install"]:
    metadata = item["metadata"]
    name = normalize(metadata["name"])
    version = metadata["version"]

    packages[name] = {
        "id": f"{name}@{version}",
        "name": name,
        "version": version,
        "type": "PackageVersion"
    }

# Create verified dependency relationships
for item in report["install"]:
    metadata = item["metadata"]
    parent = normalize(metadata["name"])

    for requirement_text in metadata.get("requires_dist", []):
        requirement = Requirement(requirement_text)

        if requirement.marker is not None:
            if not requirement.marker.evaluate({"extra": ""}):
                continue

        child = normalize(requirement.name)

        if child in packages:
            child_version = packages[child]["version"]

            if not requirement.specifier.contains(
                child_version, prereleases=True
            ):
                raise ValueError(
                    f"Incompatible dependency: {parent} -> {child}"
                )

            relationships.add((
                packages[parent]["id"],
                packages[child]["id"]
            ))

# Confirm the expected package structure
if len(packages) != 5 or len(relationships) != 4:
    raise ValueError(
        "Unexpected dependency structure. Check the resolver report."
    )

# Add an explicitly modeled sample application
application = {
    "id": "sample-requests-app",
    "name": "Sample Python Application",
    "version": "1.0",
    "type": "Application"
}

output = {
    "scenario": "requests_historical",
    "application": application,
    "nodes": sorted(
        packages.values(),
        key=lambda item: item["name"]
    ),
    "relationships": [
        {
            "from": parent,
            "to": child,
            "type": "DEPENDS_ON"
        }
        for parent, child in sorted(relationships)
    ],
    "application_dependency": {
        "from": application["id"],
        "to": packages["requests"]["id"],
        "type": "DEPENDS_ON"
    }
}

Path("requests_historical_graph.json").write_text(
    json.dumps(output, indent=2),
    encoding="utf-8"
)

print("\n--- REQUESTS GRAPH SUMMARY ---")
print("Application nodes: 1")
print("Package nodes:", len(output["nodes"]))
print("Package dependency relationships:", len(output["relationships"]))
print("Application dependency relationships: 1")
print("Total relationships:", len(output["relationships"]) + 1)

print("\nSaved to requests_historical_graph.json")
