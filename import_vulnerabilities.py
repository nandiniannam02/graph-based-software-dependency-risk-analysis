
import json
from pathlib import Path
from getpass import getpass
from neo4j import GraphDatabase

URI = "neo4j://127.0.0.1:7687"
DATABASE = "dependencyresearch"
USERNAME = "neo4j"

# Read the saved OSV comparison results
with Path("jinja2_version_comparison.json").open(
    "r", encoding="utf-8-sig"
) as file:
    data = json.load(file)

historical = data["comparison"]["3.1.4"]

# Verify the package before importing
if historical["package"] != "jinja2":
    raise ValueError("Unexpected package name")

if historical["version"] != "3.1.4":
    raise ValueError("Unexpected package version")

vulnerability_ids = historical["vulnerability_ids"]

if len(vulnerability_ids) != 6:
    raise ValueError("Expected six vulnerability IDs")

print("Vulnerability records loaded:", len(vulnerability_ids))

password = getpass("Enter your Neo4j password: ")

with GraphDatabase.driver(
    URI, auth=(USERNAME, password)
) as driver:

    driver.verify_connectivity()
    print("Connected to Neo4j.")

    # Confirm that Jinja2 3.1.4 exists
    records, _, _ = driver.execute_query(
        """
        MATCH (p:PackageVersion {id: $package_id})
        RETURN count(p) AS total
        """,
        package_id="jinja2@3.1.4",
        database_=DATABASE
    )

    if records[0]["total"] != 1:
        raise ValueError(
            "Jinja2 3.1.4 not found. Import stopped."
        )

    # Import vulnerability records and relationships
    driver.execute_query(
        """
        MATCH (p:PackageVersion {id: $package_id})
        UNWIND $ids AS vulnerability_id
        MERGE (v:Vulnerability {id: vulnerability_id})
        MERGE (p)-[:AFFECTED_BY]->(v)
        """,
        package_id="jinja2@3.1.4",
        ids=vulnerability_ids,
        database_=DATABASE
    )

    # Verify the import
    records, _, _ = driver.execute_query(
        """
        MATCH (p:PackageVersion {id: $package_id})
              -[:AFFECTED_BY]->(v:Vulnerability)
        RETURN count(DISTINCT v) AS total
        """,
        package_id="jinja2@3.1.4",
        database_=DATABASE
    )

    count = records[0]["total"]

    print("\n--- VULNERABILITY IMPORT SUMMARY ---")
    print("Package: Jinja2 3.1.4")
    print("Linked vulnerability records:", count)

    if count == len(vulnerability_ids):
        print("Vulnerability import verified!")
    else:
        print("WARNING: Counts do not match.")

print("\nImport process completed.")
