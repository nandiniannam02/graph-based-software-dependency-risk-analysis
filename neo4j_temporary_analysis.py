
import uuid
from neo4j import GraphDatabase

URI = "neo4j://127.0.0.1:7687"
DATABASE = "dependencyresearch"


def analyze_without_saving(
    password,
    package_name,
    package_version,
    packages,
    edges,
    osv_results
):
    root_id = f"{package_name}@{package_version}"
    token = uuid.uuid4().hex

    package_rows = []
    expected_ids = set()

    osv_lookup = {
        row["packageId"]: row
        for row in osv_results
    }

    for package in packages:
        package_id = (
            f"{package['package']}@{package['version']}"
        )

        expected_ids.add(package_id)

        osv = osv_lookup.get(package_id)

        if osv is None:
            raise ValueError(
                f"Missing OSV results for {package_id}"
            )

        package_rows.append({
            "id": package_id,
            "name": package["package"],
            "version": package["version"],
            "advisories": osv["advisoryRecords"]
        })

    if root_id not in expected_ids:
        raise ValueError("Root package is missing.")

    edge_rows = []

    for edge in edges:
        source = edge["source"]
        target = edge["dependency"]

        if source not in expected_ids or target not in expected_ids:
            raise ValueError(
                f"Invalid dependency: {source} -> {target}"
            )

        edge_rows.append({
            "source": source,
            "target": target
        })

    driver = GraphDatabase.driver(
        URI,
        auth=("neo4j", password)
    )

    try:
        driver.verify_connectivity()

        with driver.session(database=DATABASE) as session:
            tx = session.begin_transaction(timeout=60)

            try:
                # Create an isolated temporary graph.
                tx.run(
                    """
                    CREATE (run:PreviewRun {token: $token})
                    WITH run
                    UNWIND $packages AS p
                    CREATE (n:PreviewPackage {
                        token: $token,
                        package_id: p.id,
                        name: p.name,
                        version: p.version,
                        advisories: p.advisories
                    })
                    CREATE (run)-[:HAS_PACKAGE]->(n)
                    """,
                    token=token,
                    packages=package_rows
                ).consume()

                # Create the temporary dependency edges.
                tx.run(
                    """
                    UNWIND $edges AS edge
                    MATCH (run:PreviewRun {token: $token})
                          -[:HAS_PACKAGE]->(source:PreviewPackage {
                              package_id: edge.source
                          })
                    MATCH (run)-[:HAS_PACKAGE]->(target:PreviewPackage {
                              package_id: edge.target
                          })
                    CREATE (source)-[:DEPENDS_ON]->(target)
                    """,
                    token=token,
                    edges=edge_rows
                ).consume()

                # Retrieve the graph through Neo4j.
                graph_packages = tx.run(
                    """
                    MATCH (run:PreviewRun {token: $token})
                          -[:HAS_PACKAGE]->(p:PreviewPackage)
                    RETURN
                        p.package_id AS id,
                        p.name AS name,
                        p.version AS version,
                        p.advisories AS advisories
                    ORDER BY name
                    """,
                    token=token
                ).data()

                graph_edges = tx.run(
                    """
                    MATCH (run:PreviewRun {token: $token})
                          -[:HAS_PACKAGE]->(source:PreviewPackage)
                          -[:DEPENDS_ON]->(target:PreviewPackage)
                    WHERE target.token = $token
                    RETURN
                        source.package_id AS source,
                        target.package_id AS target
                    """,
                    token=token
                ).data()

                if (
                    len(graph_packages) != len(package_rows)
                    or len(graph_edges) != len(edge_rows)
                ):
                    raise RuntimeError(
                        "Temporary graph counts do not match."
                    )

                # Neo4j graph traversal and review flags.
                analysis = tx.run(
                    """
                    MATCH (run:PreviewRun {token: $token})
                          -[:HAS_PACKAGE]->(root:PreviewPackage {
                              package_id: $root_id
                          })

                    MATCH path =
                        (root)-[:DEPENDS_ON*1..10]->
                        (target:PreviewPackage)

                    WHERE target.token = $token

                    RETURN
                        target.package_id AS package,
                        min(length(path)) AS minimumDepth,
                        max(length(path)) AS maximumDepth,
                        count(path) AS pathCount,
                        target.advisories AS advisoryRecords

                    ORDER BY pathCount DESC, minimumDepth
                    """,
                    token=token,
                    root_id=root_id
                ).data()

                result = {
                    "root": root_id,
                    "packages": graph_packages,
                    "edges": graph_edges,
                    "analysis": analysis
                }

            finally:
                # Never commit this temporary graph.
                tx.rollback()

        return result

    finally:
        driver.close()
