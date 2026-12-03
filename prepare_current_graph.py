
import json
import re
from pathlib import Path

def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()

# Load the current installed dependency tree
with open("dependencies.json", encoding="utf-8-sig") as file:
    dependency_tree = json.load(file)

# Locate Flask in the dependency dataset
flask = next(
    (item for item in dependency_tree
     if normalize(item["package_name"]) == "flask"),
    None
)

if flask is None:
    raise ValueError("Flask was not found in dependencies.json")

nodes = {}
relationships = set()

def process_package(package):
    name = normalize(package["package_name"])
    version = package["installed_version"]
    package_id = f"{name}@{version}"

    nodes[package_id] = {
        "id": package_id,
        "name": name,
        "version": version
    }

    for dependency in package.get("dependencies", []):
        child_name = normalize(dependency["package_name"])
        child_version = dependency["installed_version"]
        child_id = f"{child_name}@{child_version}"

        relationships.add((package_id, child_id))
        process_package(dependency)

process_package(flask)

output = {
    "scenario": "flask_current",
    "root_package": "flask",
    "nodes": sorted(
        nodes.values(),
        key=lambda item: item["name"]
    ),
    "relationships": [
        {
            "from": parent,
            "to": child,
            "type": "DEPENDS_ON"
        }
        for parent, child in sorted(relationships)
    ]
}

# Save the graph data
Path("current_graph.json").write_text(
    json.dumps(output, indent=2),
    encoding="utf-8"
)

print("\n--- CURRENT GRAPH SUMMARY ---")
print("Package nodes:", len(output["nodes"]))
print("Dependency relationships:", len(output["relationships"]))

print("\nRelationships:")
for relation in output["relationships"]:
    print(relation["from"], "->", relation["to"])

print("\nSaved to current_graph.json")
