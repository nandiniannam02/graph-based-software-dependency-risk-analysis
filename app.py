
import json

import pandas as pd
import streamlit as st
from neo4j import GraphDatabase


# --------------------------------------------------
# 1. Streamlit page settings
# --------------------------------------------------

st.set_page_config(
    page_title="Software Dependency Risk Analyzer",
    page_icon="🔍",
    layout="wide"
)

st.title("Software Dependency Risk Analyzer")

st.caption(
    "Graph-Based Analysis and Visualization "
    "of Software Dependency Risks"
)


# --------------------------------------------------
# 2. Neo4j connection
# --------------------------------------------------

URI = "neo4j://127.0.0.1:7687"
DATABASE = "dependencyresearch"

st.sidebar.header("Neo4j Connection")

password = st.sidebar.text_input(
    "Neo4j Password",
    type="password"
)

if not password:
    st.info(
        "Enter your Neo4j password in the sidebar "
        "to view the research dashboard."
    )
    st.stop()


# --------------------------------------------------
# 3. Retrieve data from Neo4j
# --------------------------------------------------

driver = None

try:
    driver = GraphDatabase.driver(
        URI,
        auth=("neo4j", password)
    )

    driver.verify_connectivity()

    st.sidebar.success("Connected to Neo4j!")

    with driver.session(database=DATABASE) as session:

        # Get all dependency snapshots
        snapshots = session.run(
            """
            MATCH (s:DependencySnapshot)
            RETURN s.id AS snapshot
            ORDER BY snapshot
            """
        ).data()

        snapshot_names = [
            item["snapshot"]
            for item in snapshots
        ]

        if not snapshot_names:
            st.warning(
                "No dependency snapshots were found "
                "in the selected database."
            )
            st.stop()

        # Select the snapshot to analyze
        selected_snapshot = st.selectbox(
            "Select Dependency Snapshot",
            snapshot_names
        )

        # ------------------------------------------
        # 4. Snapshot overview
        # ------------------------------------------

        summary = session.run(
            """
            MATCH (s:DependencySnapshot {id: $snapshot})

            OPTIONAL MATCH
                (s)-[:HAS_PACKAGE]->(p:SnapshotPackage)

            WITH
                s,
                count(DISTINCT p) AS packages

            OPTIONAL MATCH
                (s)-[:HAS_PACKAGE]->(:SnapshotPackage)
                   -[r:DEPENDS_ON]->(d:SnapshotPackage)

            WHERE d.snapshot_id = s.id

            RETURN
                packages,
                count(DISTINCT r) AS relationships
            """,
            snapshot=selected_snapshot
        ).single()

        # ------------------------------------------
        # 5. Package and vulnerability information
        # ------------------------------------------

        package_data = session.run(
            """
            MATCH (s:DependencySnapshot {id: $snapshot})
                  -[:HAS_PACKAGE]->(p:SnapshotPackage)

            OPTIONAL MATCH
                (p)-[:REPRESENTS]->(pv:PackageVersion)
                   -[:AFFECTED_BY]->(v:Vulnerability)

            RETURN
                p.id AS packageId,
                p.name AS package,
                p.version AS version,
                count(DISTINCT v) AS advisoryRecords

            ORDER BY package
            """,
            snapshot=selected_snapshot
        ).data()

        # ------------------------------------------
        # 6. Dependency relationships
        # ------------------------------------------

        dependency_data = session.run(
            """
            MATCH (s:DependencySnapshot {id: $snapshot})
                  -[:HAS_PACKAGE]->(p:SnapshotPackage)
                  -[:DEPENDS_ON]->(d:SnapshotPackage)

            WHERE d.snapshot_id = s.id

            RETURN
                p.id AS sourceId,
                p.name AS source,
                d.id AS dependencyId,
                d.name AS dependency

            ORDER BY source, dependency
            """,
            snapshot=selected_snapshot
        ).data()

        # ------------------------------------------
        # 7. Application-to-package relationships
        # ------------------------------------------

        application_data = session.run(
            """
            MATCH (s:DependencySnapshot {id: $snapshot})
                  -[:HAS_APPLICATION]->(a:Application)
                  -[:DEPENDS_ON]->(p:SnapshotPackage)

            WHERE p.snapshot_id = s.id

            RETURN
                a.id AS applicationId,
                a.name AS application,
                p.id AS rootPackageId

            ORDER BY application
            """,
            snapshot=selected_snapshot
        ).data()


    # --------------------------------------------------
    # 8. Display snapshot summary
    # --------------------------------------------------

    st.subheader("Snapshot Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Packages",
        summary["packages"]
    )

    col2.metric(
        "Dependency Relationships",
        summary["relationships"]
    )

    col3.metric(
        "OSV Advisory Matches",
        sum(
            item["advisoryRecords"]
            for item in package_data
        )
    )

    st.divider()


    # --------------------------------------------------
    # 9. Display package vulnerability information
    # --------------------------------------------------

    st.subheader("Package Vulnerability Information")

    if package_data:

        package_df = pd.DataFrame(package_data)

        st.dataframe(
            package_df[
                ["package", "version", "advisoryRecords"]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No packages found for this snapshot.")


    # --------------------------------------------------
    # 10. Display dependency relationships
    # --------------------------------------------------

    st.subheader("Dependency Relationships")

    if dependency_data:

        dependency_df = pd.DataFrame(dependency_data)

        st.dataframe(
            dependency_df[
                ["source", "dependency"]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(
            "No package-to-package dependency "
            "relationships found."
        )


    # --------------------------------------------------
    # 11. Build visual dependency graph
    # --------------------------------------------------

    st.subheader("Dependency Graph")

    dot = [
        "digraph Dependencies {",
        "rankdir=TB;",
        "graph [pad=0.3, nodesep=0.5, ranksep=0.7];",
        "node [shape=box, style=\"rounded,filled\", "
        "fontname=\"Arial\", fontsize=12];",
        "edge [color=\"#64748B\", arrowsize=0.8];"
    ]

    # Add package-version nodes
    for item in package_data:

        package_id = item["packageId"]

        label = (
            f"{item['package']} {item['version']}\n"
            f"OSV records: {item['advisoryRecords']}"
        )

        # Red indicates that OSV records are linked.
        # Blue means no records are linked in Neo4j.
        if item["advisoryRecords"] > 0:
            color = "#FADBD8"
        else:
            color = "#D6EAF8"

        dot.append(
            f"{json.dumps(package_id)} "
            f"[label={json.dumps(label)}, "
            f"fillcolor={json.dumps(color)}];"
        )

    # Add package dependency edges
    for item in dependency_data:

        source_id = item["sourceId"]
        dependency_id = item["dependencyId"]

        dot.append(
            f"{json.dumps(source_id)} -> "
            f"{json.dumps(dependency_id)} "
            '[label="DEPENDS_ON"];'
        )

    # Add application nodes and their connections
    for item in application_data:

        application_id = (
            "application:" + item["applicationId"]
        )

        dot.append(
            f"{json.dumps(application_id)} "
            f"[label={json.dumps(item['application'])}, "
            'shape=oval, fillcolor="#D5F5E3"];'
        )

        dot.append(
            f"{json.dumps(application_id)} -> "
            f"{json.dumps(item['rootPackageId'])} "
            '[label="DEPENDS_ON"];'
        )

    dot.append("}")

    st.graphviz_chart(
        "\n".join(dot),
        use_container_width=True
    )

    
    st.markdown("#### Understanding the Dependency Graph")

    st.caption(
    "🔴 OSV advisories linked  |  "
    "🔵 No advisories linked  |  "
    "🟢 Application  |  "
    "→ Dependency relationship"
    )

    st.markdown(
        "**Important:** The absence of linked OSV records does not "
        "guarantee that a package is secure. Similarly, a known "
        "vulnerability record does not automatically mean an "
        "application is exploitable."
    )
 


# --------------------------------------------------
# 12. Handle connection errors
# --------------------------------------------------

except Exception as error:

    st.error(
        f"Unable to load the research dashboard: {error}"
    )

finally:

    if driver is not None:
        driver.close()
