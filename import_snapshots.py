
import json
from pathlib import Path
from getpass import getpass

from neo4j import GraphDatabase

URI = "neo4j://127.0.0.1:7687"
DATABASE = "dependencyresearch"
USERNAME = "neo4j"

FILES = {
    "flask_historical": "historical_graph.json",
    "flask_current": "current_graph.json"
}

snapshots = []

# Step 1: Read and validate both JSON files
for snapshot_id, filename in FILES.items():
    with Path(filename).open(encoding="utf-8-sig") as f:
        data = json.load(f)

    nodes = data["nodes"]
    relationships = data["relationships"]

    if len(nodes) != 7 or len(relationships) != 8:
        raise ValueError(f"Unexpected counts in {filename}")

    node_ids = {node["id"] for node in nodes}

    if len(node_ids) != len(nodes):
        raise ValueError(f"Duplicate package IDs in {filename}")

    for relation in relationships:
        if relation["from"] not in node_ids:
            raise ValueError("Missing parent package")
        if relation["to"] not in node_ids:
            raise ValueError("Missing child package")

    snapshots.append({
        "id": snapshot_id,
        "root_package": data["root_package"],
        "nodes": nodes,
        "relationships": relationships
    })

print("Both snapshot files validated successfully.")

# Step 2: Connect to Neo4j
password = getpass("Enter your Neo4j password: ")

with GraphDatabase.driver(
    URI, auth=(USERNAME, password)
) as driver:

    driver.verify_connectivity()
    print("Connected to Neo4j successfully.")

    for snapshot in snapshots:
        snapshot_id = snapshot["id"]
        print(f"\nImporting {snapshot_id}...")

        # Create the snapshot record
        driver.execute_query(
            """
            MERGE (s:DependencySnapshot {id: $id})
            SET s.root_package = $root_package
            """,
            id=snapshot_id,
            root_package=snapshot["root_package"],
            database_=DATABASE
        )

        # Create snapshot packages and link shared versions
        package_rows = [
            {
                "key": f"{snapshot_id}|{node['id']}",
                "id": node["id"],
                "name": node["name"],
                "version": node["version"]
            }
            for node in snapshot["nodes"]
        ]

        driver.execute_query(
            """
            MATCH (s:DependencySnapshot {id: $snapshot_id})
            UNWIND $rows AS row

            MERGE (p:PackageVersion {id: row.id})
            SET p.name = row.name,
                p.version = row.version

            MERGE (sp:SnapshotPackage {key: row.key})
            SET sp.id = row.id,
                sp.name = row.name,
                sp.version = row.version,
                sp.snapshot_id = $snapshot_id

            MERGE (s)-[:HAS_PACKAGE]->(sp)
            MERGE (sp)-[:REPRESENTS]->(p)
            """,
            snapshot_id=snapshot_id,
            rows=package_rows,
            database_=DATABASE
        )

        # Create dependencies only within this snapshot
        relationship_rows = [
            {
                "parent": f"{snapshot_id}|{r['from']}",
                "child": f"{snapshot_id}|{r['to']}"
            }
            for r in snapshot["relationships"]
        ]

        driver.execute_query(
            """
            UNWIND $rows AS row
            MATCH (parent:SnapshotPackage {key: row.parent})
            MATCH (child:SnapshotPackage {key: row.child})
            MERGE (parent)-[:DEPENDS_ON]->(child)
            """,
            rows=relationship_rows,
            database_=DATABASE
        )

        print("Snapshot imported.")

    # Step 3: Verify snapshot counts
    records, _, _ = driver.execute_query(
        """
        MATCH (s:DependencySnapshot)
        OPTIONAL MATCH (s)-[:HAS_PACKAGE]->(p:SnapshotPackage)
        WITH s, count(DISTINCT p) AS packages
        OPTIONAL MATCH
          (a:SnapshotPackage {snapshot_id: s.id})
          -[r:DEPENDS_ON]->
          (b:SnapshotPackage {snapshot_id: s.id})
        RETURN s.id AS snapshot,
               packages,
               count(r) AS dependencies
        ORDER BY snapshot
        """,
        database_=DATABASE
    )

    print("\n--- SNAPSHOT IMPORT SUMMARY ---")

    for record in records:
        print(
            f"{record['snapshot']}: "
            f"{record['packages']} packages, "
            f"{record['dependencies']} relationships"
        )

    if (
        len(records) != 2
        or any(
            r["packages"] != 7 or r["dependencies"] != 8
            for r in records
        )
    ):
        raise ValueError("Snapshot count verification failed")

    print("\nBoth snapshots verified successfully!")

print("Import completed.")
