
# from neo4j import GraphDatabase

# URI = "neo4j://127.0.0.1:7687"
# DATABASE = "dependencyresearch"


# def load_saved_graph(password, snapshot_id):
#     driver = GraphDatabase.driver(
#         URI,
#         auth=("neo4j", password)
#     )

#     try:
#         driver.verify_connectivity()

#         with driver.session(database=DATABASE) as session:

#             # Retrieve packages and linked OSV records
#             packages = session.run(
#                 """
#                 MATCH (s:DependencySnapshot {id: $snapshot})
#                       -[:HAS_PACKAGE]->(sp:SnapshotPackage)

#                 OPTIONAL MATCH
#                     (sp)-[:REPRESENTS]->(:PackageVersion)
#                         -[:AFFECTED_BY]->(v:Vulnerability)

#                 RETURN
#                     sp.id AS id,
#                     sp.name AS name,
#                     sp.version AS version,
#                     count(DISTINCT v) AS advisories

#                 ORDER BY name
#                 """,
#                 snapshot=snapshot_id
#             ).data()

#             # Retrieve relationships from Neo4j
#             edges = session.run(
#                 """
#                 MATCH (s:DependencySnapshot {id: $snapshot})
#                       -[:HAS_PACKAGE]->(source:SnapshotPackage)
#                       -[:DEPENDS_ON]->(target:SnapshotPackage)

#                 WHERE target.snapshot_id = s.id

#                 RETURN DISTINCT
#                     source.id AS source,
#                     target.id AS target
#                 """,
#                 snapshot=snapshot_id
#             ).data()

#             # Application nodes are optional
#             applications = session.run(
#                 """
#                 MATCH (s:DependencySnapshot {id: $snapshot})
#                       -[:HAS_APPLICATION]->(a:Application)
#                       -[:DEPENDS_ON]->(root:SnapshotPackage)

#                 WHERE root.snapshot_id = s.id

#                 RETURN
#                     a.id AS id,
#                     a.name AS name,
#                     root.id AS root
#                 """,
#                 snapshot=snapshot_id
#             ).data()

#         return {
#             "packages": packages,
#             "edges": edges,
#             "applications": applications
#         }

#     finally:
#         driver.close()



from neo4j import GraphDatabase

# ------------------------------------------
# Neo4j connection settings
# ------------------------------------------

URI = "neo4j://127.0.0.1:7687"
DATABASE = "dependencyresearch"


def load_saved_graph(password, snapshot_id):
    """
    Retrieve a saved dependency graph and calculate
    dependency depth, paths, and review flags.
    """

    driver = GraphDatabase.driver(
        URI,
        auth=("neo4j", password)
    )

    try:
        driver.verify_connectivity()

        with driver.session(database=DATABASE) as session:

            # ----------------------------------
            # 1. Retrieve package nodes
            # ----------------------------------

            packages = session.run(
                """
                MATCH (s:DependencySnapshot {id: $snapshot})
                      -[:HAS_PACKAGE]->(sp:SnapshotPackage)

                OPTIONAL MATCH
                    (sp)-[:REPRESENTS]->(pv:PackageVersion)
                        -[:AFFECTED_BY]->(v:Vulnerability)

                RETURN
                    sp.id AS id,
                    sp.name AS name,
                    sp.version AS version,
                    count(DISTINCT v) AS advisories

                ORDER BY name
                """,
                snapshot=snapshot_id
            ).data()

            # ----------------------------------
            # 2. Retrieve dependency edges
            # ----------------------------------

            edges = session.run(
                """
                MATCH (s:DependencySnapshot {id: $snapshot})
                      -[:HAS_PACKAGE]->(source:SnapshotPackage)
                      -[:DEPENDS_ON]->(target:SnapshotPackage)

                WHERE target.snapshot_id = s.id

                RETURN DISTINCT
                    source.id AS source,
                    target.id AS target

                ORDER BY source, target
                """,
                snapshot=snapshot_id
            ).data()

            # ----------------------------------
            # 3. Retrieve optional applications
            # ----------------------------------

            applications = session.run(
                """
                MATCH (s:DependencySnapshot {id: $snapshot})
                      -[:HAS_APPLICATION]->(a:Application)
                      -[:DEPENDS_ON]->(root:SnapshotPackage)

                WHERE root.snapshot_id = s.id

                RETURN
                    a.id AS id,
                    a.name AS name,
                    root.id AS root

                ORDER BY name
                """,
                snapshot=snapshot_id
            ).data()

            if not packages:
                raise ValueError(
                    f"Snapshot not found or empty: {snapshot_id}"
                )

            # ----------------------------------
            # 4. Calculate dependency analysis
            # ----------------------------------

            analysis = session.run(
                """
                MATCH (s:DependencySnapshot {id: $snapshot})
                      -[:HAS_PACKAGE]->(root:SnapshotPackage)

                WHERE root.id =
                    s.root_package + '@' + s.root_version

                MATCH path =
                    (root)-[:DEPENDS_ON*1..10]->
                    (target:SnapshotPackage)

                WHERE target.snapshot_id = s.id
                  AND all(
                      n IN nodes(path)
                      WHERE n.snapshot_id = s.id
                  )

                WITH
                    target,
                    min(length(path)) AS minimumDepth,
                    max(length(path)) AS maximumDepth,
                    count(path) AS pathCount

                OPTIONAL MATCH
                    (target)-[:REPRESENTS]->(pv:PackageVersion)
                            -[:AFFECTED_BY]->(v:Vulnerability)

                RETURN
                    target.name AS package,
                    target.version AS version,
                    minimumDepth,
                    maximumDepth,
                    pathCount,
                    count(DISTINCT v) AS advisoryRecords,

                    CASE
                        WHEN pathCount > 1
                        THEN 'REVIEW: Multiple dependency paths'
                        ELSE 'No multiple-path flag'
                    END AS reviewFlag

                ORDER BY
                    pathCount DESC,
                    minimumDepth,
                    package
                """,
                snapshot=snapshot_id
            ).data()

            # ----------------------------------
            # 5. Return graph and analysis data
            # ----------------------------------

            return {
                "packages": packages,
                "edges": edges,
                "applications": applications,
                "analysis": analysis
            }

    finally:
        driver.close()
