
import json
from getpass import getpass
from neo4j import GraphDatabase

# Neo4j connection
URI = "neo4j://127.0.0.1:7687"
USERNAME = "neo4j"
DATABASE = "dependencyresearch"

# Read the updated OSV JSON
with open(
    "urllib3_updated_vulnerabilities.json",
    "r",
    encoding="utf-8"
) as file:
    data = json.load(file)

package_id = f"{data['package']}@{data['version']}"
vulnerabilities = data["vulnerabilities"]

print("Package:", package_id)
print("OSV records in JSON:", len(vulnerabilities))

password = getpass("Enter your Neo4j password: ")

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, password)
)

try:
    driver.verify_connectivity()
    print("Connected to Neo4j successfully!")

    with driver.session(database=DATABASE) as session:

        # Confirm updated package node exists
        result = session.run(
            """
            MATCH (p:PackageVersion {id: $package_id})
            RETURN p.id AS id
            """,
            package_id=package_id
        ).single()

        if result is None:
            raise ValueError(
                f"Package not found: {package_id}"
            )

        # Import advisory records
        for vulnerability in vulnerabilities:
            session.run(
                """
                MATCH (p:PackageVersion {id: $package_id})

                MERGE (v:Vulnerability {id: $vuln_id})

                SET v.summary = $summary,
                    v.aliases = $aliases,
                    v.published = $published,
                    v.modified = $modified

                MERGE (p)-[:AFFECTED_BY]->(v)
                """,
                package_id=package_id,
                vuln_id=vulnerability["id"],
                summary=vulnerability.get("summary", ""),
                aliases=vulnerability.get("aliases", []),
                published=vulnerability.get("published", ""),
                modified=vulnerability.get("modified", "")
            ).consume()

        # Verify both versions
        result = session.run(
            """
            MATCH (p:PackageVersion)
            WHERE p.id IN [
                'urllib3@1.26.18',
                'urllib3@2.5.0'
            ]

            OPTIONAL MATCH
                (p)-[:AFFECTED_BY]->(v:Vulnerability)

            RETURN
                p.id AS package,
                count(DISTINCT v) AS advisoryRecords
            ORDER BY package
            """
        )

        print("\nImport completed!")
        print("\nNeo4j vulnerability comparison:")

        for record in result:
            print(
                record["package"],
                "->",
                record["advisoryRecords"],
                "records"
            )

finally:
    driver.close()
    print("\nNeo4j connection closed.")
