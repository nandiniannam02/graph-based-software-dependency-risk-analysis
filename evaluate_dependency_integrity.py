
import json
import csv
from pathlib import Path
from getpass import getpass
from neo4j import GraphDatabase

URI = "neo4j://127.0.0.1:7687"
DATABASE = "dependencyresearch"

# Map each Neo4j snapshot to its source JSON file.
SOURCES = {
    "flask_historical": "historical_graph.json",
    "flask_current": "current_graph.json",
    "requests_historical": "requests_historical_graph.json",
    "requests_updated": "requests_updated_graph.json",
}


def compare_snapshot(session, snapshot_id, filename):
    # Read the original graph JSON.
    with Path(filename).open("r", encoding="utf-8") as f:
        data = json.load(f)

    expected_packages = {
        node["id"] for node in data["nodes"]
    }

    expected_links = {
        (edge["from"], edge["to"])
        for edge in data["relationships"]
        if edge["type"] == "DEPENDS_ON"
    }

    # Retrieve actual packages from Neo4j.
    packages_result = session.run(
        """
        MATCH (s:DependencySnapshot {id: $snapshot})
              -[:HAS_PACKAGE]->(p:SnapshotPackage)
        RETURN p.id AS packageId
        """,
        snapshot=snapshot_id
    )

    actual_packages = {
        record["packageId"] for record in packages_result
    }

    # Retrieve actual dependency relationships.
    links_result = session.run(
        """
        MATCH (s:DependencySnapshot {id: $snapshot})
              -[:HAS_PACKAGE]->(p:SnapshotPackage)
              -[:DEPENDS_ON]->(d:SnapshotPackage)
        WHERE d.snapshot_id = s.id
        RETURN p.id AS source, d.id AS target
        """,
        snapshot=snapshot_id
    )

    actual_links = {
        (record["source"], record["target"])
        for record in links_result
    }

    missing_packages = expected_packages - actual_packages
    extra_packages = actual_packages - expected_packages

    missing_links = expected_links - actual_links
    extra_links = actual_links - expected_links

    # Requests JSON files also specify an application link.
    expected_app = data.get("application_dependency")
    application_ok = True

    if expected_app:
        app_result = session.run(
            """
            MATCH (s:DependencySnapshot {id: $snapshot})
                  -[:HAS_APPLICATION]->(a:Application)
                  -[:DEPENDS_ON]->(p:SnapshotPackage)
            WHERE p.snapshot_id = s.id
            RETURN collect(DISTINCT p.id) AS rootPackages
            """,
            snapshot=snapshot_id
        ).single()

        actual_roots = set(app_result["rootPackages"])

        application_ok = (
            actual_roots == {expected_app["to"]}
        )

    passed = not (
        missing_packages
        or extra_packages
        or missing_links
        or extra_links
    ) and application_ok

    print(f"\nSnapshot: {snapshot_id}")
    print(
        f"Packages: {len(actual_packages)}/"
        f"{len(expected_packages)}"
    )
    print(
        f"Dependency links: {len(actual_links)}/"
        f"{len(expected_links)}"
    )
    print("Application link:", "PASS" if application_ok else "FAIL")
    print("Overall:", "PASS" if passed else "FAIL")

    if missing_packages:
        print("Missing packages:", sorted(missing_packages))
    if extra_packages:
        print("Unexpected packages:", sorted(extra_packages))
    if missing_links:
        print("Missing links:", sorted(missing_links))
    if extra_links:
        print("Unexpected links:", sorted(extra_links))

    return {
        "snapshot": snapshot_id,
        "expected_packages": len(expected_packages),
        "actual_packages": len(actual_packages),
        "expected_links": len(expected_links),
        "actual_links": len(actual_links),
        "application_check": "PASS" if application_ok else "FAIL",
        "result": "PASS" if passed else "FAIL",
    }


def main():
    password = getpass("Enter your Neo4j password: ")

    driver = GraphDatabase.driver(
        URI,
        auth=("neo4j", password)
    )

    try:
        driver.verify_connectivity()
        print("Connected to Neo4j successfully!")

        results = []

        with driver.session(database=DATABASE) as session:
            for snapshot_id, filename in SOURCES.items():
                result = compare_snapshot(
                    session, snapshot_id, filename
                )
                results.append(result)

        # Save experimental verification results.
        output_file = "dependency_integrity_results.csv"

        with open(output_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=list(results[0].keys())
            )
            writer.writeheader()
            writer.writerows(results)

        passed = sum(
            result["result"] == "PASS"
            for result in results
        )

        print("\n-----------------------------")
        print("FINAL EVALUATION SUMMARY")
        print("-----------------------------")
        print(f"Snapshots passed: {passed}/{len(results)}")
        print("Results saved to:", output_file)

    finally:
        driver.close()
        print("Neo4j connection closed.")


if __name__ == "__main__":
    main()
