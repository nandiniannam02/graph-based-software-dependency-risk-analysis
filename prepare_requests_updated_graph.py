
import json
from pathlib import Path

# Files
resolution_file = Path("requests_updated_resolution.json")
historical_file = Path("requests_historical_graph.json")
output_file = Path("requests_updated_graph.json")

# Read the pip resolution report
with resolution_file.open("r", encoding="utf-8") as file:
    resolution = json.load(file)

# Read our existing historical graph structure
with historical_file.open("r", encoding="utf-8") as file:
    historical = json.load(file)

# Extract resolved package names and versions
packages = {}

for item in resolution["install"]:
    metadata = item["metadata"]

    name = metadata["name"].lower().replace("_", "-")
    version = metadata["version"]

    packages[name] = {
        "id": f"{name}@{version}",
        "name": name,
        "version": version,
        "type": "PackageVersion"
    }

# Ensure the package set matches our comparison scenario
historical_names = {
    node["name"].lower().replace("_", "-")
    for node in historical["nodes"]
}

if set(packages) != historical_names:
    raise ValueError(
        "The updated package set differs from the historical "
        "graph. Dependency relationships must be resolved again."
    )

# Convert an old package ID to the resolved version
def updated_id(old_id):
    name = old_id.rsplit("@", 1)[0]
    name = name.lower().replace("_", "-")
    return packages[name]["id"]

# Reuse the dependency structure only because the
# package set and declared relationships are unchanged
relationships = []

for relationship in historical["relationships"]:
    relationships.append({
        "from": updated_id(relationship["from"]),
        "to": updated_id(relationship["to"]),
        "type": relationship["type"]
    })

# Build the updated graph
updated_graph = {
    "scenario": "requests_updated",
    "application": historical["application"],
    "nodes": sorted(
        packages.values(),
        key=lambda item: item["name"]
    ),
    "relationships": relationships,
    "application_dependency": {
        "from": historical["application_dependency"]["from"],
        "to": updated_id(
            historical["application_dependency"]["to"]
        ),
        "type": "DEPENDS_ON"
    }
}

# Save JSON
with output_file.open("w", encoding="utf-8") as file:
    json.dump(updated_graph, file, indent=2)

# Verification
print("Updated graph prepared successfully!")
print("Scenario:", updated_graph["scenario"])
print("Package nodes:", len(updated_graph["nodes"]))
print("Package relationships:", len(relationships))
print("Application relationships: 1")

print("\nPackage versions:")
for package in updated_graph["nodes"]:
    print(" -", package["id"])
