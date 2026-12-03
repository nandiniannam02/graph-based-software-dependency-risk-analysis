
import json
from pathlib import Path
from getpass import getpass
from neo4j import GraphDatabase

URI = "neo4j://127.0.0.1:7687"
DATABASE = "dependencyresearch"
USERNAME = "neo4j"
SNAPSHOT_ID = "requests_historical"

# Read the verified Requests dataset
with Path("requests_historical_graph.json").open(
    encoding="utf-8-sig"
) as file:
    data = json.load(file)

packages = data["nodes"]
relationships = data["relationships"]
application = data["application"]
app_dependency = data["application_dependency"]

# Validate the dataset before importing
package_ids = {p["id"] for p in packages}

if len(packages) != 5 or len(package_ids) != 5:
    raise ValueError("Expected five unique packages")

if len(relationships) != 4:
    raise ValueError("Expected four package dependencies")

if app_dependency["from"] != application["id"]:
    raise ValueError("Application ID does not match")

if app_dependency["to"] not in package_ids:
    raise ValueError("Application dependency is missing")

for relation in relationships:
    if relation["from"] not in package_ids:
        raise ValueError("Missing parent package")
    if relation["to"] not in package_ids:
        raise ValueError("Missing child package")

print("Requests dataset validated successfully.")

password = getpass("Enter your Neo4j password: ")

with GraphDatabase.driver(
    URI, auth=(USERNAME, password)
) as driver:

    driver.verify_connectivity()
    print("Connected to Neo4j successfully.")

    # Create the separate Requests snapshot
    driver.execute_query(
        """
        MERGE (s:DependencySnapshot {id: $snapshot})
        SET s.root_package = 'requests'
        """,
        snapshot=SNAPSHOT_ID,
        database_=DATABASE
    )

    # Import application and package nodes
    rows = [
        {
            "key": f"{SNAPSHOT_ID}|{p['id']}",
            "id": p["id"],
            "name": p["name"],
            "version": p["version"]
        }
        for p in packages
    ]

    driver.execute_query(
        """
        MATCH (s:DependencySnapshot {id: $snapshot})
        UNWIND $rows AS row

        MERGE (p:PackageVersion {id: row.id})
        SET p.name = row.name,
            p.version = row.version

        MERGE (sp:SnapshotPackage {key: row.key})
        SET sp.id = row.id,
            sp.name = row.name,
            sp.version = row.version,
            sp.snapshot_id = $snapshot

        MERGE (s)-[:HAS_PACKAGE]->(sp)
        MERGE (sp)-[:REPRESENTS]->(p)
        """,
        snapshot=SNAPSHOT_ID,
        rows=rows,
        database_=DATABASE
    )

    driver.execute_query(
        """
        MATCH (s:DependencySnapshot {id: $snapshot})

        MERGE (a:Application {
            id: $application_id
        })
        SET a.name = $application_name,
            a.version = $application_version

        MERGE (s)-[:HAS_APPLICATION]->(a)

        WITH a
        MATCH (p:SnapshotPackage {key: $package_key})
        MERGE (a)-[:DEPENDS_ON]->(p)
        """,
        snapshot=SNAPSHOT_ID,
        application_id=application["id"],
        application_name=application["name"],
        application_version=application["version"],
        package_key=f"{SNAPSHOT_ID}|{app_dependency['to']}",
        database_=DATABASE
    )

    # Import package-to-package relationships
    rows = [
        {
            "parent": f"{SNAPSHOT_ID}|{r['from']}",
            "child": f"{SNAPSHOT_ID}|{r['to']}"
        }
        for r in relationships
    ]

    driver.execute_query(
        """
        UNWIND $rows AS row
        MATCH (parent:SnapshotPackage {key: row.parent})
        MATCH (child:SnapshotPackage {key: row.child})
        MERGE (parent)-[:DEPENDS_ON]->(child)
        """,
        rows=rows,
        database_=DATABASE
    )

    # Check the imported snapshot
    records, _, _ = driver.execute_query(
        """
        MATCH (s:DependencySnapshot {id: $snapshot})
        MATCH (s)-[:HAS_APPLICATION]->(a:Application)
        MATCH (s)-[:HAS_PACKAGE]->(p:SnapshotPackage)
        WITH s, a, count(DISTINCT p) AS packages

        OPTIONAL MATCH
            (a)-[ar:DEPENDS_ON]->(root:SnapshotPackage)

        WITH s, packages, count(ar) AS app_deps

        OPTIONAL MATCH
            (p:SnapshotPackage {snapshot_id: s.id})
            -[r:DEPENDS_ON]->
            (d:SnapshotPackage {snapshot_id: s.id})

        RETURN packages,
               app_deps,
               count(r) AS package_deps
        """,
        snapshot=SNAPSHOT_ID,
        database_=DATABASE
    )

    result = records[0]

    print("\n--- REQUESTS SNAPSHOT SUMMARY ---")
    print("Snapshot:", SNAPSHOT_ID)
    print("Application nodes: 1")
    print("Package nodes:", result["packages"])
    print("Application dependencies:", result["app_deps"])
    print("Package dependencies:", result["package_deps"])

    if (
        result["packages"] == 5
        and result["app_deps"] == 1
        and result["package_deps"] == 4
    ):
        print("Requests snapshot import verified!")
    else:
        raise ValueError("Imported counts do not match")

print("\nImport completed.")
