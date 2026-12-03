
import json
import re
from pathlib import Path
from packaging.requirements import Requirement

def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()

# Load pip's resolved package information
with open("historical_resolution.json", encoding="utf-8") as f:
    report = json.load(f)

packages = {}
relationships = set()

# Extract resolved package names and versions
for item in report["install"]:
    metadata = item["metadata"]
    name = normalize(metadata["name"])
    version = metadata["version"]

    packages[name] = {
        "id": f"{name}@{version}",
        "name": name,
        "version": version
    }

# Extract dependency relationships
for item in report["install"]:
    metadata = item["metadata"]
    parent_name = normalize(metadata["name"])

    for requirement_text in metadata.get("requires_dist", []):
        requirement = Requirement(requirement_text)

        # Skip optional or platform-inapplicable dependencies
        if requirement.marker is not None:
            if not requirement.marker.evaluate({"extra": ""}):
                continue

        child_name = normalize(requirement.name)

        if child_name in packages:
            relationships.add((
                packages[parent_name]["id"],
                packages[child_name]["id"]
            ))

# Save graph-ready information
output = {
    "scenario": "flask_with_jinja2_3.1.4",
    "root_package": "flask",
    "nodes": sorted(
        packages.values(),
        key=lambda p: p["name"]
    ),
    "relationships": [
        {"from": parent, "to": child, "type": "DEPENDS_ON"}
        for parent, child in sorted(relationships)
    ]
}

Path("historical_graph.json").write_text(
    json.dumps(output, indent=2),
    encoding="utf-8"
)

print("\n--- GRAPH DATASET SUMMARY ---")
print("Package nodes:", len(output["nodes"]))
print("Dependency relationships:", len(output["relationships"]))
print("\nRelationships:")

for relation in output["relationships"]:
    print(relation["from"], "->", relation["to"])

print("\nSaved to historical_graph.json")
