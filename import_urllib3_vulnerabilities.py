
import json
from getpass import getpass
from neo4j import GraphDatabase

# ------------------------------------------
# 1. Neo4j connection details
# ------------------------------------------

URI = "neo4j://127.0.0.1:7687"
USERNAME = "neo4j"
DATABASE = "dependencyresearch"

PASSWORD = getpass("Enter your Neo4j password: ")

# ------------------------------------------
# 2. Read the existing OSV JSON file
# ------------------------------------------

with open(
    "urllib3_vulnerabilities.json",
    "r",
    encoding="utf-8"
) as file:
    data = json.load(file)

vulnerabilities = data["vulnerabilities"]

package_id = f"{data['package']}@{data['version']}"

print("\nPackage:", package_id)
print("OSV records found:", len(vulnerabilities))

# ------------------------------------------
# 3. Connect to Neo4j
# ------------------------------------------

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

try:
    driver.verify_connectivity()
    print("Connected to Neo4j successfully!")

    # --------------------------------------
    # 4. Import vulnerability records
    # --------------------------------------

    with driver.session(database=DATABASE) as session:

        # Confirm that the package exists
        result = session.run(
            """
            MATCH (p:PackageVersion {id: $package_id})
            RETURN p.id AS id
            """,
            package_id=package_id
        ).single()

        if result is None:
            raise ValueError(
                f"Package {package_id} not found in Neo4j."
            )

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

        # ----------------------------------
        # 5. Verify imported records
        # ----------------------------------

        result = session.run(
            """
            MATCH (p:PackageVersion {id: $package_id})
                  -[:AFFECTED_BY]->(v:Vulnerability)

            RETURN count(DISTINCT v) AS total
            """,
            package_id=package_id
        ).single()

        print("\nImport completed!")
        print("Package:", package_id)
        print(
            "OSV records in JSON:",
            len(vulnerabilities)
        )
        print(
            "Linked vulnerability records:",
            result["total"]
        )

finally:
    driver.close()
    print("Neo4j connection closed.")
