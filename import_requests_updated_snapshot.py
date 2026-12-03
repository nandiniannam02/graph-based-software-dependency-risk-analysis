
import json
from getpass import getpass
from neo4j import GraphDatabase

URI = "neo4j://127.0.0.1:7687"
USERNAME = "neo4j"
DATABASE = "dependencyresearch"
FILE_NAME = "requests_updated_graph.json"

# 1. Load the prepared graph
with open(FILE_NAME, "r", encoding="utf-8") as file:
    graph = json.load(file)

snapshot_id = graph["scenario"]
application = graph["application"]
packages = graph["nodes"]
relationships = graph["relationships"]
application_dependency = graph["application_dependency"]

# Use a snapshot-specific application node so the
# historical and updated graphs remain separate.
application_id = f"{application['id']}@{snapshot_id}"

def package_key(package_id):
    return f"{snapshot_id}|{package_id}"

# 2. Import everything in one transaction
def import_graph(tx):

    # Create or match the snapshot
    tx.run(
        """
        MERGE (s:DependencySnapshot {id: $snapshot_id})
        SET s.root_package = 'requests'
        """,
        snapshot_id=snapshot_id
    ).consume()

    # Create the application for this snapshot
    tx.run(
        """
        MATCH (s:DependencySnapshot {id: $snapshot_id})
        MERGE (a:Application {id: $application_id})
        SET a.name = $name,
            a.version = $version,
            a.snapshot_id = $snapshot_id
        MERGE (s)-[:HAS_APPLICATION]->(a)
        """,
        snapshot_id=snapshot_id,
        application_id=application_id,
        name=application["name"],
        version=application["version"]
    ).consume()

    # Create package versions and snapshot packages
    for package in packages:
        tx.run(
            """
            MATCH (s:DependencySnapshot {id: $snapshot_id})

            MERGE (pv:PackageVersion {id: $package_id})
            SET pv.name = $name,
                pv.version = $version

            MERGE (sp:SnapshotPackage {key: $key})
            SET sp.id = $package_id,
                sp.name = $name,
                sp.version = $version,
                sp.snapshot_id = $snapshot_id

            MERGE (s)-[:HAS_PACKAGE]->(sp)
            MERGE (sp)-[:REPRESENTS]->(pv)
            """,
            snapshot_id=snapshot_id,
            key=package_key(package["id"]),
            package_id=package["id"],
            name=package["name"],
            version=package["version"]
        ).consume()

    # Create package-to-package dependencies
    for relationship in relationships:
        tx.run(
            """
            MATCH (a:SnapshotPackage {key: $from_key})
            MATCH (b:SnapshotPackage {key: $to_key})
            MERGE (a)-[:DEPENDS_ON]->(b)
            """,
            from_key=package_key(relationship["from"]),
            to_key=package_key(relationship["to"])
        ).consume()

    # Connect application to its root package
    tx.run(
        """
        MATCH (a:Application {id: $application_id})
        MATCH (p:SnapshotPackage {key: $root_key})
        MERGE (a)-[:DEPENDS_ON]->(p)
        """,
        application_id=application_id,
        root_key=package_key(application_dependency["to"])
    ).consume()


# 3. Connect and import
password = getpass("Enter your Neo4j password: ")

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, password)
)

try:
    driver.verify_connectivity()
    print("Connected to Neo4j successfully!")

    with driver.session(database=DATABASE) as session:
        session.execute_write(import_graph)

        # 4. Verify the imported snapshot
        result = session.run(
            """
            MATCH (s:DependencySnapshot {id: $snapshot_id})

            OPTIONAL MATCH (s)-[:HAS_PACKAGE]->(p:SnapshotPackage)
            WITH s, count(DISTINCT p) AS package_count

            OPTIONAL MATCH (s)-[:HAS_PACKAGE]->(x:SnapshotPackage)
                           -[r:DEPENDS_ON]->(y:SnapshotPackage)
            WITH s, package_count,
                 count(DISTINCT r) AS dependency_count

            OPTIONAL MATCH (s)-[:HAS_APPLICATION]->(a:Application)
                           -[ar:DEPENDS_ON]->(root:SnapshotPackage)

            RETURN package_count,
                   dependency_count,
                   count(DISTINCT ar) AS application_links
            """,
            snapshot_id=snapshot_id
        ).single()

        print("\nImport completed!")
        print("Snapshot:", snapshot_id)
        print("Package nodes:", result["package_count"])
        print("Package relationships:", result["dependency_count"])
        print("Application relationships:", result["application_links"])

finally:
    driver.close()
    print("Neo4j connection closed.")
