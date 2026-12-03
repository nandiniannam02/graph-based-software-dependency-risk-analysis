
import json
from pathlib import Path
from getpass import getpass

from neo4j import GraphDatabase

# Neo4j connection settings
URI = "neo4j://127.0.0.1:7687"
DATABASE = "dependencyresearch"
USERNAME = "neo4j"

# Read historical dependency graph
with Path("historical_graph.json").open(
    "r", encoding="utf-8-sig"
) as file:
    data = json.load(file)

nodes = data["nodes"]
relationships = data["relationships"]

print("Dataset loaded successfully.")
print("Package nodes:", len(nodes))
print("Dependency relationships:", len(relationships))

# Stop if the dataset is not what we expect
if len(nodes) != 7 or len(relationships) != 8:
    raise ValueError("Unexpected dataset counts. Import stopped.")

# Request password securely
password = getpass("Enter your Neo4j password: ")

# Connect to Neo4j
with GraphDatabase.driver(
    URI, auth=(USERNAME, password)
) as driver:

    driver.verify_connectivity()
    print("\nConnected to Neo4j successfully.")

    # Create package-version nodes
    driver.execute_query(
        """
        UNWIND $nodes AS item
        MERGE (p:PackageVersion {id: item.id})
        SET p.name = item.name,
            p.version = item.version
        """,
        nodes=nodes,
        database_=DATABASE
    )

    print("Package nodes imported.")

    # Create dependency relationships
    driver.execute_query(
        """
        UNWIND $relationships AS item
        MATCH (parent:PackageVersion {id: item.from})
        MATCH (child:PackageVersion {id: item.to})
        MERGE (parent)-[:DEPENDS_ON]->(child)
        """,
        relationships=relationships,
        database_=DATABASE
    )

    print("Dependency relationships imported.")

    # Verify imported data
    node_records, _, _ = driver.execute_query(
        """
        MATCH (p:PackageVersion)
        RETURN count(p) AS total
        """,
        database_=DATABASE
    )

    relationship_records, _, _ = driver.execute_query(
        """
        MATCH ()-[r:DEPENDS_ON]->()
        RETURN count(r) AS total
        """,
        database_=DATABASE
    )

    node_count = node_records[0]["total"]
    relationship_count = relationship_records[0]["total"]

    print("\n--- NEO4J IMPORT SUMMARY ---")
    print("Package nodes:", node_count)
    print("Dependency relationships:", relationship_count)

    if node_count == 7 and relationship_count == 8:
        print("Historical graph import verified!")
    else:
        print("Counts differ from expected values. Please review.")

print("\nImport process completed.")
