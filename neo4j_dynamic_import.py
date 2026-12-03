
import hashlib
import json

from neo4j import GraphDatabase


URI = "neo4j://127.0.0.1:7687"
DATABASE = "dependencyresearch"


def save_dynamic_analysis(
    password,
    package_name,
    package_version,
    application_name,
    packages,
    edges,
    osv_results
):
    # Verify that OSV results cover the resolved packages.
    expected_ids = {
        f"{p['package']}@{p['version']}"
        for p in packages
    }

    checked_ids = {
        item["packageId"]
        for item in osv_results
    }

    if expected_ids != checked_ids:
        raise ValueError(
            "OSV results do not match the resolved "
            "package configuration."
        )

    root_id = f"{package_name}@{package_version}"

    if root_id not in expected_ids:
        raise ValueError(
            "The selected root package is missing "
            "from the resolved package list."
        )

    # Validate the dependency relationships.
    for edge in edges:
        if (
            edge["source"] not in expected_ids
            or edge["dependency"] not in expected_ids
        ):
            raise ValueError(
                f"Invalid dependency edge: {edge}"
            )

    # Build a repeatable identifier for this analysis.
    identity = {
        "root": root_id,
        "application": application_name or "",
        "packages": sorted(expected_ids),
        "edges": sorted(
            (e["source"], e["dependency"])
            for e in edges
        )
    }

    identity_json = json.dumps(
        identity,
        sort_keys=True
    )

    fingerprint = hashlib.sha256(
        identity_json.encode("utf-8")
    ).hexdigest()[:16]

    snapshot_id = (
        f"dynamic_{package_name}_{fingerprint}"
    )

    # Prepare package records.
    package_rows = [
        {
            "id": f"{p['package']}@{p['version']}",
            "name": p["package"],
            "version": p["version"],
            "key": (
                f"{snapshot_id}|"
                f"{p['package']}@{p['version']}"
            )
        }
        for p in packages
    ]

    # Prepare snapshot-specific dependency edges.
    edge_rows = [
        {
            "source": (
                f"{snapshot_id}|{e['source']}"
            ),
            "target": (
                f"{snapshot_id}|{e['dependency']}"
            )
        }
        for e in edges
    ]

    # Prepare OSV advisory records.
    vulnerability_rows = []

    for item in osv_results:
        for vuln in item["vulnerabilities"]:
            vulnerability_rows.append({
                "package_id": item["packageId"],
                "id": vuln["id"],
                "summary": vuln.get("summary") or "",
                "aliases": vuln.get("aliases") or [],
                "published": vuln.get("published") or "",
                "modified": vuln.get("modified") or ""
            })

    application_id = (
        f"application@{snapshot_id}"
        if application_name
        else None
    )

    def import_transaction(tx):

        # A. Create or reuse the dependency snapshot.
        tx.run(
            """
            MERGE (s:DependencySnapshot {id: $snapshot})
            ON CREATE SET
                s.created_at = datetime()
            SET
                s.root_package = $root,
                s.root_version = $version,
                s.source = 'dynamic_analyzer'
            """,
            snapshot=snapshot_id,
            root=package_name,
            version=package_version
        ).consume()

        # B. Create reusable package versions and
        # snapshot-specific package nodes.
        tx.run(
            """
            UNWIND $packages AS item

            MATCH (s:DependencySnapshot {id: $snapshot})

            MERGE (pv:PackageVersion {id: item.id})
            SET pv.name = item.name,
                pv.version = item.version

            MERGE (sp:SnapshotPackage {key: item.key})
            SET sp.id = item.id,
                sp.name = item.name,
                sp.version = item.version,
                sp.snapshot_id = $snapshot

            MERGE (s)-[:HAS_PACKAGE]->(sp)
            MERGE (sp)-[:REPRESENTS]->(pv)
            """,
            snapshot=snapshot_id,
            packages=package_rows
        ).consume()

        # C. Create dependency relationships.
        tx.run(
            """
            UNWIND $edges AS edge

            MATCH (source:SnapshotPackage {
                key: edge.source
            })

            MATCH (target:SnapshotPackage {
                key: edge.target
            })

            MERGE (source)-[:DEPENDS_ON]->(target)
            """,
            edges=edge_rows
        ).consume()

        # D. Create or reuse vulnerability records.
        tx.run(
            """
            UNWIND $vulnerabilities AS item

            MATCH (pv:PackageVersion {
                id: item.package_id
            })

            MERGE (v:Vulnerability {id: item.id})

            SET v.summary = item.summary,
                v.aliases = item.aliases,
                v.published = item.published,
                v.modified = item.modified

            MERGE (pv)-[:AFFECTED_BY]->(v)
            """,
            vulnerabilities=vulnerability_rows
        ).consume()

        # E. Create an application only when provided.
        if application_id is not None:
            tx.run(
                """
                MATCH (s:DependencySnapshot {
                    id: $snapshot
                })

                MATCH (root:SnapshotPackage {
                    key: $root_key
                })

                MERGE (a:Application {
                    id: $application_id
                })

                SET a.name = $application_name,
                    a.snapshot_id = $snapshot

                MERGE (s)-[:HAS_APPLICATION]->(a)
                MERGE (a)-[:DEPENDS_ON]->(root)
                """,
                snapshot=snapshot_id,
                root_key=f"{snapshot_id}|{root_id}",
                application_id=application_id,
                application_name=application_name
            ).consume()

    # Connect to Neo4j.
    driver = GraphDatabase.driver(
        URI,
        auth=("neo4j", password)
    )

    try:
        driver.verify_connectivity()

        with driver.session(database=DATABASE) as session:

            # Import the complete analysis transactionally.
            session.execute_write(import_transaction)

            # Verify stored package and dependency counts.
            result = session.run(
                """
                MATCH (s:DependencySnapshot {id: $snapshot})

                OPTIONAL MATCH
                    (s)-[:HAS_PACKAGE]->(p:SnapshotPackage)

                WITH s, count(DISTINCT p) AS packageCount

                OPTIONAL MATCH
                    (s)-[:HAS_PACKAGE]->(:SnapshotPackage)
                       -[r:DEPENDS_ON]->(d:SnapshotPackage)

                WHERE d.snapshot_id = s.id

                RETURN
                    packageCount,
                    count(DISTINCT r) AS dependencyCount
                """,
                snapshot=snapshot_id
            ).single()

            actual_packages = result["packageCount"]
            actual_edges = result["dependencyCount"]

            if (
                actual_packages != len(package_rows)
                or actual_edges != len(edge_rows)
            ):
                raise RuntimeError(
                    "Neo4j counts differ from the source data. "
                    "Review the imported snapshot."
                )

        return {
            "snapshot": snapshot_id,
            "packages": actual_packages,
            "relationships": actual_edges,
            "osvRecords": sum(
                len(item["vulnerabilities"])
                for item in osv_results
            )
        }

    finally:
        driver.close()
