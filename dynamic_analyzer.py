
# # import json
# # import re
# # import subprocess
# # import sys
# # import tempfile
# # from pathlib import Path
# # from build_dependency_edges import build_dependency_edges
# # from osv_lookup import fetch_osv_vulnerabilities
# # from neo4j_dynamic_import import save_dynamic_analysis
# # from neo4j_temporary_analysis import analyze_without_saving
# # from neo4j_saved_view import load_saved_graph
# # import pandas as pd
# # import streamlit as st
# # from packaging.utils import canonicalize_name
# # from packaging.version import Version, InvalidVersion


# # # -----------------------------------------
# # # 1. Page configuration
# # # -----------------------------------------

# # st.set_page_config(
# #     page_title="Dynamic Dependency Analyzer",
# #     page_icon="🔍",
# #     layout="wide"
# # )

# # st.title("Software Dependency Risk Analyzer")

# # st.write(
# #     "Enter a Python package and version to "
# #     "analyze its resolved dependencies."
# # )

# # st.info(
# #     "Resolve dependencies without installing packages, check OSV, "
# #     "and choose between temporary Neo4j analysis or saving a snapshot."
# # )


# # # -----------------------------------------
# # # 2. User input form
# # # -----------------------------------------

# # with st.form("dependency_input_form"):

# #     package_name = st.text_input(
# #         "Python Package Name",
# #         value="streamlit"
# #     )

# #     package_version = st.text_input(
# #         "Package Version",
# #         value="1.67.0"
# #     )

# #     application_name = st.text_input(
# #         "Application Name (Optional)",
# #         placeholder="Example: My Research Application"
# #     )

# #     submitted = st.form_submit_button(
# #         "Analyze Dependencies",
# #         type="primary"
# #     )


# # # -----------------------------------------
# # # 3. Resolve selected Python package
# # # -----------------------------------------

# # def resolve_dependencies(name, version):

# #     package_name = canonicalize_name(name)
# #     requirement = f"{package_name}=={version}"

# #     with tempfile.TemporaryDirectory() as temp_dir:

# #         report_file = Path(temp_dir) / "resolution.json"

# #         command = [
# #             sys.executable,
# #             "-m",
# #             "pip",
# #             "install",
# #             "--dry-run",
# #             "--ignore-installed",
# #             "--only-binary=:all:",
# #             "--disable-pip-version-check",
# #             "--no-input",
# #             "--quiet",
# #             "--report",
# #             str(report_file),
# #             requirement
# #         ]

# #         result = subprocess.run(
# #             command,
# #             capture_output=True,
# #             text=True,
# #             timeout=180,
# #             check=False
# #         )

# #         if result.returncode != 0:
# #             raise RuntimeError(
# #                 result.stderr.strip()
# #                 or result.stdout.strip()
# #                 or "Dependency resolution failed."
# #             )

# #         if not report_file.exists():
# #             raise RuntimeError(
# #                 "pip did not generate a resolution report."
# #             )

# #         with report_file.open(
# #             "r", encoding="utf-8"
# #         ) as file:
# #             return json.load(file)


# # # -----------------------------------------
# # # 4. Validate and process the input
# # # -----------------------------------------

# # if submitted:

# #     package_name = package_name.strip()
# #     package_version = package_version.strip()
# #     application_name = application_name.strip()

# #     valid_name = re.fullmatch(
# #         r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?",
# #         package_name
# #     )

# #     if not valid_name:
# #         st.error("Enter a valid Python package name.")
# #         st.stop()

# #     try:
# #         Version(package_version)
# #     except InvalidVersion:
# #         st.error("Enter a valid exact package version.")
# #         st.stop()

# #     with st.spinner("Resolving package dependencies..."):

# #         try:
# #             report = resolve_dependencies(
# #                 package_name,
# #                 package_version
# #             )

# #         except subprocess.TimeoutExpired:
# #             st.error("Dependency resolution timed out.")
# #             st.stop()

# #         except Exception as error:
# #             st.error(f"Resolution failed: {error}")
# #             st.stop()

# #     packages = []

# #     for item in report.get("install", []):

# #         metadata = item["metadata"]

# #         packages.append({
# #             "package": canonicalize_name(
# #                 metadata["name"]
# #             ),
# #             "version": metadata["version"],
# #             "directly_requested": bool(
# #                 item.get("requested", False)
# #             )
# #         })

# #     st.session_state["resolved_packages"] = packages
# #     st.session_state["resolution_report"] = report
# #     st.session_state["selected_package"] = (
# #         canonicalize_name(package_name)
# #     )
# #     st.session_state["selected_version"] = package_version
# #     st.session_state["application_name"] = application_name


# # # -----------------------------------------
# # # 5. Display analysis results
# # # -----------------------------------------

# # if "resolution_report" in st.session_state:

# #     packages = st.session_state["resolved_packages"]

# #     selected_package = st.session_state["selected_package"]
# #     selected_version = st.session_state["selected_version"]
# #     application_name = st.session_state["application_name"]

# #     st.success("Dependency resolution completed!")

# #     st.subheader("Analysis Summary")

# #     col1, col2, col3 = st.columns(3)

# #     col1.metric("Total Packages", len(packages))
# #     col2.metric(
# #         "Other Resolved Packages",
# #         max(len(packages) - 1, 0)
# #     )
# #     col3.metric(
# #         "Python Version",
# #         f"{sys.version_info.major}.{sys.version_info.minor}"
# #     )

# #     st.write(
# #         "**Selected package:**",
# #         f"{selected_package} {selected_version}"
# #     )

# #     if application_name:
# #         st.write(
# #             "**Application name:**",
# #             application_name
# #         )
# #     else:
# #         st.write(
# #             "**Application name:** Not specified "
# #             "(package-only analysis)"
# #         )

# #     st.subheader("Resolved Package Versions")

# #     st.dataframe(
# #         pd.DataFrame(packages),
# #         hide_index=True,
# #         use_container_width=True
# #     )

# #     st.download_button(
# #         "Download Resolution JSON",
# #         data=json.dumps(
# #             st.session_state["resolution_report"],
# #             indent=2
# #         ),
# #         file_name="dynamic_resolution.json",
# #         mime="application/json"
# #     )

# #     st.caption(
# #         "These results reflect pip's resolution for the current "
# #         "Python environment. OSV and Neo4j analysis are available below."
# #     )

    
# #     # Build dependency relationships dynamically
# #     edges, warnings = build_dependency_edges(
# #         st.session_state["resolution_report"]
# #     )

# #     st.subheader("Dependency Relationships")

# #     st.metric("Dependency Relationships", len(edges))

# #     if edges:
# #         st.dataframe(
# #             pd.DataFrame(edges),
# #             hide_index=True,
# #             use_container_width=True
# #         )
# #     else:
# #         st.warning(
# #             "No dependency relationships were identified."
# #         )

# #     if warnings:
# #         st.warning(
# #             "Some dependency relationships need review."
# #         )
# #         with st.expander("View dependency warnings"):
# #             for warning in warnings:
# #                 st.write(warning)

    
# #     # -----------------------------------------
# #     # Step 11C: Automatic OSV vulnerability check
# #     # -----------------------------------------

# #     st.subheader("OSV Vulnerability Analysis")

# #     # Identify the exact resolved package configuration.
# #     # This prevents displaying results from an older analysis.
# #     package_key = tuple(sorted(
# #         (p["package"], p["version"])
# #         for p in packages
# #     ))

# #     if st.button("Check Known Vulnerabilities", type="primary"):

# #         progress = st.progress(0)
# #         status = st.empty()

# #         def update_progress(current, total, package_id):
# #             progress.progress(current / total)
# #             status.text(
# #                 f"Checked {current}/{total}: {package_id}"
# #             )

# #         with st.spinner("Checking package versions using OSV..."):
# #             osv_results, osv_errors = (
# #                 fetch_osv_vulnerabilities(
# #                     packages,
# #                     progress_callback=update_progress
# #                 )
# #             )

# #         st.session_state["osv_results"] = osv_results
# #         st.session_state["osv_errors"] = osv_errors
# #         st.session_state["osv_package_key"] = package_key

# #         progress.empty()
# #         status.empty()

# #     # Display results only for the currently resolved packages.
# #     if (
# #         st.session_state.get("osv_package_key") == package_key
# #         and "osv_results" in st.session_state
# #     ):

# #         osv_results = st.session_state["osv_results"]
# #         osv_errors = st.session_state["osv_errors"]

# #         total_advisories = sum(
# #             row["advisoryRecords"]
# #             for row in osv_results
# #         )

# #         affected_packages = sum(
# #             row["advisoryRecords"] > 0
# #             for row in osv_results
# #         )

# #         col1, col2, col3 = st.columns(3)

# #         col1.metric(
# #             "Packages Successfully Checked",
# #             f"{len(osv_results)}/{len(packages)}"
# #         )

# #         col2.metric(
# #             "Packages With OSV Records",
# #             affected_packages
# #         )

# #         col3.metric(
# #             "OSV Advisory Matches",
# #             total_advisories
# #         )

# #         st.subheader("Package Vulnerability Results")

# #         table_data = [
# #             {
# #                 "package": row["package"],
# #                 "version": row["version"],
# #                 "advisoryRecords": row["advisoryRecords"],
# #                 "distinctCVEs": row["distinctCVEs"]
# #             }
# #             for row in osv_results
# #         ]

# #         st.dataframe(
# #             pd.DataFrame(table_data),
# #             hide_index=True,
# #             use_container_width=True
# #         )

# #         if osv_errors:
# #             st.warning(
# #                 f"{len(osv_errors)} package(s) could not "
# #                 "be checked. Their vulnerability status "
# #                 "is unknown."
# #             )

# #             with st.expander("View OSV query errors"):
# #                 st.dataframe(
# #                     pd.DataFrame(osv_errors),
# #                     hide_index=True
# #                 )
# #         else:
# #             st.success(
# #                 "OSV queries completed for all "
# #                 "resolved package versions."
# #             )

# #         # Preserve the full OSV results for Neo4j import.
# #         st.download_button(
# #             "Download OSV Results JSON",
# #             data=json.dumps(
# #                 {
# #                     "packages": osv_results,
# #                     "errors": osv_errors
# #                 },
# #                 indent=2
# #             ),
# #             file_name="dynamic_osv_results.json",
# #             mime="application/json"
# #         )

# #         st.caption(
# #             "A zero count means OSV returned no matching "
# #             "records for that package version at query time. "
# #             "It does not establish that the package is secure."
# #         )


        
# #         # -----------------------------------------
# #         # Step 11D: Save analysis to Neo4j
# #         # -----------------------------------------

# #         st.divider()
# #         st.subheader("Neo4j Graph Analysis")

# #         st.write(
# #             "Save this resolved dependency configuration "
# #             "in Neo4j for graph-based analysis."
# #         )

# #         neo4j_password = st.text_input(
# #             "Neo4j Password",
# #             type="password",
# #             key="dynamic_neo4j_password"
# #         )

# #         if st.button(
# #             "Save Analysis to Neo4j",
# #             type="primary"
# #         ):

# #             if not neo4j_password:
# #                 st.error("Enter your Neo4j password.")

# #             elif osv_errors:
# #                 st.error(
# #                     "Some OSV checks failed. "
# #                     "Complete them before saving."
# #                 )

# #             elif warnings:
# #                 st.error(
# #                     "Dependency warnings were detected. "
# #                     "Review them before importing."
# #                 )

# #             else:
# #                 try:
# #                     with st.spinner(
# #                         "Creating the Neo4j graph..."
# #                     ):

# #                         result = save_dynamic_analysis(
# #                             password=neo4j_password,
# #                             package_name=selected_package,
# #                             package_version=selected_version,
# #                             application_name=application_name,
# #                             packages=packages,
# #                             edges=edges,
# #                             osv_results=osv_results
# #                         )

# #                     st.session_state[
# #                         "saved_dynamic_snapshot"
# #                     ] = result
# #                     st.session_state["saved_snapshot_key"] = (
# #                         package_key,
# #                         tuple(sorted(
# #                             (e["source"], e["dependency"])
# #                             for e in edges
# #                         )),
# #                         application_name
# #                     )

# #                 except Exception as error:
# #                     st.error(
# #                         f"Neo4j import failed: {error}"
# #                     )

# #         current_saved_key = (
# #             package_key,
# #             tuple(sorted(
# #                 (e["source"], e["dependency"])
# #                 for e in edges
# #             )),
# #             application_name
# #         )

# #         if (
# #             "saved_dynamic_snapshot" in st.session_state
# #             and st.session_state.get("saved_snapshot_key") == current_saved_key
# #         ):
# #             result = st.session_state["saved_dynamic_snapshot"]

# #             st.success("Analysis saved to Neo4j!")
# #             st.write("**Snapshot:**", result["snapshot"])

# #             col1, col2, col3 = st.columns(3)
# #             col1.metric("Packages", result["packages"])
# #             col2.metric("Dependency Links", result["relationships"])
# #             col3.metric("OSV Records", result["osvRecords"])

# #             st.subheader("Saved Dependency Graph")
# #             try:
# #                 # These nodes and relationships are read from Neo4j,
# #                 # not from the original pip resolution report.
# #                 saved_graph = load_saved_graph(
# #                     neo4j_password,
# #                     result["snapshot"]
# #                 )

# #                 dot = [
# #                     "digraph SavedDependencies {",
# #                     "rankdir=TB;",
# #                     'graph [pad=0.3, nodesep=0.5, ranksep=0.6];',
# #                     'node [shape=box, style="rounded,filled"];',
# #                     'edge [color="#64748B"];'
# #                 ]

# #                 root_id = f"{selected_package}@{selected_version}"
# #                 for p in saved_graph["packages"]:
# #                     label = (
# #                         f"{p['name']} {p['version']}\n"
# #                         f"OSV records: {p['advisories']}"
# #                     )
# #                     if p["id"] == root_id:
# #                         color = "#D5F5E3"
# #                     elif p["advisories"] > 0:
# #                         color = "#FADBD8"
# #                     else:
# #                         color = "#D6EAF8"

# #                     dot.append(
# #                         f"{json.dumps(p['id'])} "
# #                         f"[label={json.dumps(label)}, "
# #                         f"fillcolor={json.dumps(color)}];"
# #                     )

# #                 for edge in saved_graph["edges"]:
# #                     dot.append(
# #                         f"{json.dumps(edge['source'])} -> "
# #                         f"{json.dumps(edge['target'])};"
# #                     )

# #                 for app in saved_graph["applications"]:
# #                     app_id = "application:" + app["id"]
# #                     dot.append(
# #                         f"{json.dumps(app_id)} "
# #                         f"[label={json.dumps(app['name'])}, "
# #                         'shape=oval, fillcolor="#D5F5E3"];'
# #                     )
# #                     dot.append(
# #                         f"{json.dumps(app_id)} -> "
# #                         f"{json.dumps(app['root'])};"
# #                     )

# #                 dot.append("}")
# #                 st.graphviz_chart(
# #                     "\n".join(dot),
# #                     use_container_width=True
# #                 )
# #                 st.caption("Graph retrieved from the saved Neo4j snapshot.")

# #                 # Neo4j-computed graph analysis for saved snapshots.
# #                 # The root is excluded from the dependency-depth table.
# #                 analysis_rows = saved_graph["analysis"]  # returned by neo4j_saved_view_v2
# #                 review_count = sum(
# #                     row["pathCount"] > 1 for row in analysis_rows
# #                 )

# #                 st.subheader("Saved Snapshot — Cypher Analysis")
# #                 metric1, metric2, metric3 = st.columns(3)
# #                 metric1.metric("Packages in Snapshot", len(saved_graph["packages"]))
# #                 metric2.metric("Analyzed Dependencies", len(analysis_rows))
# #                 metric3.metric("Multiple-Path Review Flags", review_count)

# #                 if analysis_rows:
# #                     st.dataframe(
# #                         pd.DataFrame(analysis_rows),
# #                         hide_index=True,
# #                         use_container_width=True,
# #                     )
# #                 else:
# #                     st.info("No reachable dependencies found within 10 levels.")

# #                 st.caption(
# #                     "Dependency depths and review flags are calculated by Neo4j "
# #                     "Cypher queries. The traversal is limited to 10 dependency "
# #                     "links. Multiple paths indicate a structure for review, "
# #                     "not a confirmed vulnerability."
# #                 )

# #             except Exception as error:
# #                 st.error(f"Could not load saved graph: {error}")

# #         # Step 11F: Temporary Neo4j analysis

# #         st.divider()
# #         st.subheader("Analyze Without Saving")

# #         st.write(
# #             "Use Neo4j to analyze the graph without "
# #             "creating a permanent snapshot."
# #         )

# #         preview_key = (
# #             package_key,
# #             tuple(sorted(
# #                 (e["source"], e["dependency"])
# #                 for e in edges
# #             ))
# #         )

# #         if st.button("Analyze Graph Without Saving"):

# #             if not neo4j_password:
# #                 st.error("Enter your Neo4j password above.")

# #             elif osv_errors:
# #                 st.error(
# #                     "Some OSV checks failed. "
# #                     "Complete them before analysis."
# #                 )

# #             elif warnings:
# #                 st.error(
# #                     "Dependency warnings require review."
# #                 )

# #             else:
# #                 try:
# #                     with st.spinner(
# #                         "Running temporary Neo4j analysis..."
# #                     ):
# #                         preview = analyze_without_saving(
# #                             password=neo4j_password,
# #                             package_name=selected_package,
# #                             package_version=selected_version,
# #                             packages=packages,
# #                             edges=edges,
# #                             osv_results=osv_results
# #                         )

# #                     st.session_state["preview_result"] = preview
# #                     st.session_state["preview_key"] = preview_key

# #                 except Exception as error:
# #                     st.error(f"Analysis failed: {error}")

# #         if (
# #             st.session_state.get("preview_key") == preview_key
# #             and "preview_result" in st.session_state
# #         ):
# #             preview = st.session_state["preview_result"]

# #             st.success(
# #                 "Neo4j analysis completed. "
# #                 "Temporary database changes rolled back."
# #             )

# #             c1, c2, c3 = st.columns(3)

# #             c1.metric(
# #                 "Packages",
# #                 len(preview["packages"])
# #             )

# #             c2.metric(
# #                 "Dependency Links",
# #                 len(preview["edges"])
# #             )

# #             review_count = sum(
# #                 row["pathCount"] > 1
# #                 for row in preview["analysis"]
# #             )

# #             c3.metric(
# #                 "Multiple-Path Review Flags",
# #                 review_count
# #             )

# #             st.subheader("Neo4j Dependency Analysis")

# #             st.dataframe(
# #                 pd.DataFrame(preview["analysis"]),
# #                 hide_index=True,
# #                 use_container_width=True
# #             )

# #             # Render the graph returned by Neo4j.
# #             dot = [
# #                 "digraph G {",
# #                 "rankdir=TB;",
# #                 'node [shape=box, style="rounded,filled"];',
# #                 'edge [color="#64748B"];'
# #             ]

# #             for p in preview["packages"]:
# #                 label = (
# #                     f"{p['name']} {p['version']}\n"
# #                     f"OSV records: {p['advisories']}"
# #                 )

# #                 if p["id"] == preview["root"]:
# #                     color = "#D5F5E3"
# #                 elif p["advisories"] > 0:
# #                     color = "#FADBD8"
# #                 else:
# #                     color = "#D6EAF8"

# #                 dot.append(
# #                     f"{json.dumps(p['id'])} "
# #                     f"[label={json.dumps(label)}, "
# #                     f"fillcolor={json.dumps(color)}];"
# #                 )

# #             for edge in preview["edges"]:
# #                 dot.append(
# #                     f"{json.dumps(edge['source'])} -> "
# #                     f"{json.dumps(edge['target'])};"
# #                 )

# #             dot.append("}")

# #             st.subheader("Graph Retrieved from Neo4j")

# #             st.graphviz_chart(
# #                 "\n".join(dot),
# #                 use_container_width=True
# #             )

# #             st.caption(
# #                 "Green = selected root package. "
# #                 "Red = linked OSV records. "
# #                 "Blue = no records linked in this analysis."
# #             )



# import json
# import re
# import subprocess
# import sys
# import tempfile
# from pathlib import Path
# from build_dependency_edges import build_dependency_edges
# from osv_lookup import fetch_osv_vulnerabilities
# from neo4j_dynamic_import import save_dynamic_analysis
# from neo4j_temporary_analysis import analyze_without_saving
# from neo4j_saved_view import load_saved_graph
# import pandas as pd
# import streamlit as st
# from packaging.utils import canonicalize_name
# from packaging.version import Version, InvalidVersion


# # -----------------------------------------
# # Explainable structural review indicators
# # -----------------------------------------
# def show_potential_risk_areas(analysis_rows, *, key):
#     """Render structural review findings computed from Neo4j Cypher data."""
#     st.subheader("Potential Risk Areas")

#     items = []
#     for row in analysis_rows:
#         paths = int(row.get("pathCount") or 0)
#         depth = int(row.get("minimumDepth") or 0)
#         advisories = int(row.get("advisoryRecords") or 0)
#         multiple = paths > 1
#         deep = depth >= 3
#         if not (multiple or deep):
#             continue
#         reasons = []
#         if multiple:
#             reasons.append("Multiple dependency paths")
#         if deep:
#             reasons.append("Deep dependency (minimum depth >= 3)")
#         items.append({
#             "package": str(row["package"]).rsplit("@", 1)[0],
#             "version": row.get(
#                 "version",
#                 str(row.get("package", "")).rsplit("@", 1)[-1]
#                 if "@" in str(row.get("package", ""))
#                 else "N/A"
#             ),
#             "minimumDepth": depth,
#             "pathCount": paths,
#             "linkedOSVRecords": advisories,
#             "reasonForReview": "; ".join(reasons),
#         })

#     multiple_count = sum(int(r.get("pathCount") or 0) > 1 for r in analysis_rows)
#     deep_count = sum(int(r.get("minimumDepth") or 0) >= 3 for r in analysis_rows)
#     c1, c2, c3 = st.columns(3)
#     c1.metric("Packages for structural review", len(items))
#     c2.metric("Multiple-path flags", multiple_count)
#     c3.metric("Deep-dependency flags", deep_count)

#     st.caption(
#         "Review counts can overlap: a package may satisfy both rules. "
#         "Flags reflect graph structure, not confirmed or predicted vulnerabilities."
#     )

#     if items:
#         df = pd.DataFrame(items).sort_values(
#             ["pathCount", "minimumDepth", "package"],
#             ascending=[False, False, True],
#         )
#         st.dataframe(df, hide_index=True, use_container_width=True)
#         st.download_button(
#             "Download Potential Risk Areas CSV",
#             data=df.to_csv(index=False).encode("utf-8"),
#             file_name="potential_risk_areas.csv",
#             mime="text/csv",
#             key=f"risk_csv_{key}",
#         )
#     else:
#         st.info("No packages matched the selected structural review rules.")

#     st.info(
#         "Known vulnerability matches and structural review flags are different. "
#         "A flag does not prove a new or unknown vulnerability exists. "
#         "A zero OSV count does not establish that a package is secure."
#     )


# # -----------------------------------------
# # 1. Page configuration
# # -----------------------------------------

# st.set_page_config(
#     page_title="Dynamic Dependency Analyzer",
#     page_icon="🔍",
#     layout="wide"
# )

# st.title("Software Dependency Risk Analyzer")

# st.write(
#     "Enter a Python package and version to "
#     "analyze its resolved dependencies."
# )

# st.info(
#     "Resolve dependencies without installing packages, check OSV, "
#     "and choose between temporary Neo4j analysis or saving a snapshot."
# )


# # -----------------------------------------
# # 2. User input form
# # -----------------------------------------

# with st.form("dependency_input_form"):

#     package_name = st.text_input(
#         "Python Package Name",
#         value="streamlit"
#     )

#     package_version = st.text_input(
#         "Package Version",
#         value="1.67.0"
#     )

#     application_name = st.text_input(
#         "Application Name (Optional)",
#         placeholder="Example: My Research Application"
#     )

#     submitted = st.form_submit_button(
#         "Analyze Dependencies",
#         type="primary"
#     )


# # -----------------------------------------
# # 3. Resolve selected Python package
# # -----------------------------------------

# def resolve_dependencies(name, version):

#     package_name = canonicalize_name(name)
#     requirement = f"{package_name}=={version}"

#     with tempfile.TemporaryDirectory() as temp_dir:

#         report_file = Path(temp_dir) / "resolution.json"

#         command = [
#             sys.executable,
#             "-m",
#             "pip",
#             "install",
#             "--dry-run",
#             "--ignore-installed",
#             "--only-binary=:all:",
#             "--disable-pip-version-check",
#             "--no-input",
#             "--quiet",
#             "--report",
#             str(report_file),
#             requirement
#         ]

#         result = subprocess.run(
#             command,
#             capture_output=True,
#             text=True,
#             timeout=180,
#             check=False
#         )

#         if result.returncode != 0:
#             raise RuntimeError(
#                 result.stderr.strip()
#                 or result.stdout.strip()
#                 or "Dependency resolution failed."
#             )

#         if not report_file.exists():
#             raise RuntimeError(
#                 "pip did not generate a resolution report."
#             )

#         with report_file.open(
#             "r", encoding="utf-8"
#         ) as file:
#             return json.load(file)


# # -----------------------------------------
# # 4. Validate and process the input
# # -----------------------------------------

# if submitted:

#     package_name = package_name.strip()
#     package_version = package_version.strip()
#     application_name = application_name.strip()

#     valid_name = re.fullmatch(
#         r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?",
#         package_name
#     )

#     if not valid_name:
#         st.error("Enter a valid Python package name.")
#         st.stop()

#     try:
#         Version(package_version)
#     except InvalidVersion:
#         st.error("Enter a valid exact package version.")
#         st.stop()

#     with st.spinner("Resolving package dependencies..."):

#         try:
#             report = resolve_dependencies(
#                 package_name,
#                 package_version
#             )

#         except subprocess.TimeoutExpired:
#             st.error("Dependency resolution timed out.")
#             st.stop()

#         except Exception as error:
#             st.error(f"Resolution failed: {error}")
#             st.stop()

#     packages = []

#     for item in report.get("install", []):

#         metadata = item["metadata"]

#         packages.append({
#             "package": canonicalize_name(
#                 metadata["name"]
#             ),
#             "version": metadata["version"],
#             "directly_requested": bool(
#                 item.get("requested", False)
#             )
#         })

#     st.session_state["resolved_packages"] = packages
#     st.session_state["resolution_report"] = report
#     st.session_state["selected_package"] = (
#         canonicalize_name(package_name)
#     )
#     st.session_state["selected_version"] = package_version
#     st.session_state["application_name"] = application_name


# # -----------------------------------------
# # 5. Display analysis results
# # -----------------------------------------

# if "resolution_report" in st.session_state:

#     packages = st.session_state["resolved_packages"]

#     selected_package = st.session_state["selected_package"]
#     selected_version = st.session_state["selected_version"]
#     application_name = st.session_state["application_name"]

#     st.success("Dependency resolution completed!")

#     st.subheader("Analysis Summary")

#     col1, col2, col3 = st.columns(3)

#     col1.metric("Total Packages", len(packages))
#     col2.metric(
#         "Other Resolved Packages",
#         max(len(packages) - 1, 0)
#     )
#     col3.metric(
#         "Python Version",
#         f"{sys.version_info.major}.{sys.version_info.minor}"
#     )

#     st.write(
#         "**Selected package:**",
#         f"{selected_package} {selected_version}"
#     )

#     if application_name:
#         st.write(
#             "**Application name:**",
#             application_name
#         )
#     else:
#         st.write(
#             "**Application name:** Not specified "
#             "(package-only analysis)"
#         )

#     st.subheader("Resolved Package Versions")

#     st.dataframe(
#         pd.DataFrame(packages),
#         hide_index=True,
#         use_container_width=True
#     )

#     st.download_button(
#         "Download Resolution JSON",
#         data=json.dumps(
#             st.session_state["resolution_report"],
#             indent=2
#         ),
#         file_name="dynamic_resolution.json",
#         mime="application/json"
#     )

#     st.caption(
#         "These results reflect pip's resolution for the current "
#         "Python environment. OSV and Neo4j analysis are available below."
#     )

    
#     # Build dependency relationships dynamically
#     edges, warnings = build_dependency_edges(
#         st.session_state["resolution_report"]
#     )

#     st.subheader("Dependency Relationships")

#     st.metric("Dependency Relationships", len(edges))

#     if edges:
#         st.dataframe(
#             pd.DataFrame(edges),
#             hide_index=True,
#             use_container_width=True
#         )
#     else:
#         st.warning(
#             "No dependency relationships were identified."
#         )

#     if warnings:
#         st.warning(
#             "Some dependency relationships need review."
#         )
#         with st.expander("View dependency warnings"):
#             for warning in warnings:
#                 st.write(warning)

    
#     # -----------------------------------------
#     # Step 11C: Automatic OSV vulnerability check
#     # -----------------------------------------

#     st.subheader("OSV Vulnerability Analysis")

#     # Identify the exact resolved package configuration.
#     # This prevents displaying results from an older analysis.
#     package_key = tuple(sorted(
#         (p["package"], p["version"])
#         for p in packages
#     ))

#     if st.button("Check Known Vulnerabilities", type="primary"):

#         progress = st.progress(0)
#         status = st.empty()

#         def update_progress(current, total, package_id):
#             progress.progress(current / total)
#             status.text(
#                 f"Checked {current}/{total}: {package_id}"
#             )

#         with st.spinner("Checking package versions using OSV..."):
#             osv_results, osv_errors = (
#                 fetch_osv_vulnerabilities(
#                     packages,
#                     progress_callback=update_progress
#                 )
#             )

#         st.session_state["osv_results"] = osv_results
#         st.session_state["osv_errors"] = osv_errors
#         st.session_state["osv_package_key"] = package_key

#         progress.empty()
#         status.empty()

#     # Display results only for the currently resolved packages.
#     if (
#         st.session_state.get("osv_package_key") == package_key
#         and "osv_results" in st.session_state
#     ):

#         osv_results = st.session_state["osv_results"]
#         osv_errors = st.session_state["osv_errors"]

#         total_advisories = sum(
#             row["advisoryRecords"]
#             for row in osv_results
#         )

#         affected_packages = sum(
#             row["advisoryRecords"] > 0
#             for row in osv_results
#         )

#         col1, col2, col3 = st.columns(3)

#         col1.metric(
#             "Packages Successfully Checked",
#             f"{len(osv_results)}/{len(packages)}"
#         )

#         col2.metric(
#             "Packages With OSV Records",
#             affected_packages
#         )

#         col3.metric(
#             "OSV Advisory Matches",
#             total_advisories
#         )

#         st.subheader("Package Vulnerability Results")

#         table_data = [
#             {
#                 "package": row["package"],
#                 "version": row["version"],
#                 "advisoryRecords": row["advisoryRecords"],
#                 "distinctCVEs": row["distinctCVEs"]
#             }
#             for row in osv_results
#         ]

#         st.dataframe(
#             pd.DataFrame(table_data),
#             hide_index=True,
#             use_container_width=True
#         )

#         if osv_errors:
#             st.warning(
#                 f"{len(osv_errors)} package(s) could not "
#                 "be checked. Their vulnerability status "
#                 "is unknown."
#             )

#             with st.expander("View OSV query errors"):
#                 st.dataframe(
#                     pd.DataFrame(osv_errors),
#                     hide_index=True
#                 )
#         else:
#             st.success(
#                 "OSV queries completed for all "
#                 "resolved package versions."
#             )

#         # Display the matching CVEs for each package.
#         with st.expander("View CVE Details"):
#             for row in osv_results:
#                 if row["advisoryRecords"] > 0:
#                     st.markdown(
#                         f"**{row['packageId']}**"
#                     )
#                     st.write(
#                         "OSV records:",
#                         row["advisoryRecords"]
#                     )
#                     st.write(
#                         "Distinct CVE identifiers:",
#                         ", ".join(row["cveIds"])
#                         if row["cveIds"]
#                         else "None identified"
#                     )

#         # Preserve the full OSV results for Neo4j import.
#         st.download_button(
#             "Download OSV Results JSON",
#             data=json.dumps(
#                 {
#                     "packages": osv_results,
#                     "errors": osv_errors
#                 },
#                 indent=2
#             ),
#             file_name="dynamic_osv_results.json",
#             mime="application/json"
#         )

#         st.caption(
#             "A zero count means OSV returned no matching "
#             "records for that package version at query time. "
#             "It does not establish that the package is secure."
#         )


        
#         # -----------------------------------------
#         # Step 11D: Save analysis to Neo4j
#         # -----------------------------------------

#         st.divider()
#         st.subheader("Neo4j Graph Analysis")

#         st.write(
#             "Save this resolved dependency configuration "
#             "in Neo4j for graph-based analysis."
#         )

#         neo4j_password = st.text_input(
#             "Neo4j Password",
#             type="password",
#             key="dynamic_neo4j_password"
#         )

#         if st.button(
#             "Save Analysis to Neo4j",
#             type="primary"
#         ):

#             if not neo4j_password:
#                 st.error("Enter your Neo4j password.")

#             elif osv_errors:
#                 st.error(
#                     "Some OSV checks failed. "
#                     "Complete them before saving."
#                 )

#             elif warnings:
#                 st.error(
#                     "Dependency warnings were detected. "
#                     "Review them before importing."
#                 )

#             else:
#                 try:
#                     with st.spinner(
#                         "Creating the Neo4j graph..."
#                     ):

#                         result = save_dynamic_analysis(
#                             password=neo4j_password,
#                             package_name=selected_package,
#                             package_version=selected_version,
#                             application_name=application_name,
#                             packages=packages,
#                             edges=edges,
#                             osv_results=osv_results
#                         )

#                     st.session_state[
#                         "saved_dynamic_snapshot"
#                     ] = result
#                     st.session_state["saved_snapshot_key"] = (
#                         package_key,
#                         tuple(sorted(
#                             (e["source"], e["dependency"])
#                             for e in edges
#                         )),
#                         application_name
#                     )

#                 except Exception as error:
#                     st.error(
#                         f"Neo4j import failed: {error}"
#                     )

#         current_saved_key = (
#             package_key,
#             tuple(sorted(
#                 (e["source"], e["dependency"])
#                 for e in edges
#             )),
#             application_name
#         )

#         if (
#             "saved_dynamic_snapshot" in st.session_state
#             and st.session_state.get("saved_snapshot_key") == current_saved_key
#         ):
#             result = st.session_state["saved_dynamic_snapshot"]

#             st.success("Analysis saved to Neo4j!")
#             st.write("**Snapshot:**", result["snapshot"])

#             col1, col2, col3 = st.columns(3)
#             col1.metric("Packages", result["packages"])
#             col2.metric("Dependency Links", result["relationships"])
#             col3.metric("OSV Records", result["osvRecords"])

#             st.subheader("Saved Dependency Graph")
#             try:
#                 # These nodes and relationships are read from Neo4j,
#                 # not from the original pip resolution report.
#                 saved_graph = load_saved_graph(
#                     neo4j_password,
#                     result["snapshot"]
#                 )

#                 dot = [
#                     "digraph SavedDependencies {",
#                     "rankdir=TB;",
#                     'graph [pad=0.3, nodesep=0.5, ranksep=0.6];',
#                     'node [shape=box, style="rounded,filled"];',
#                     'edge [color="#64748B"];'
#                 ]

#                 root_id = f"{selected_package}@{selected_version}"
#                 for p in saved_graph["packages"]:
#                     label = (
#                         f"{p['name']} {p['version']}\n"
#                         f"OSV records: {p['advisories']}"
#                     )
#                     if p["id"] == root_id:
#                         color = "#D5F5E3"
#                     elif p["advisories"] > 0:
#                         color = "#FADBD8"
#                     else:
#                         color = "#D6EAF8"

#                     dot.append(
#                         f"{json.dumps(p['id'])} "
#                         f"[label={json.dumps(label)}, "
#                         f"fillcolor={json.dumps(color)}];"
#                     )

#                 for edge in saved_graph["edges"]:
#                     dot.append(
#                         f"{json.dumps(edge['source'])} -> "
#                         f"{json.dumps(edge['target'])};"
#                     )

#                 for app in saved_graph["applications"]:
#                     app_id = "application:" + app["id"]
#                     dot.append(
#                         f"{json.dumps(app_id)} "
#                         f"[label={json.dumps(app['name'])}, "
#                         'shape=oval, fillcolor="#D5F5E3"];'
#                     )
#                     dot.append(
#                         f"{json.dumps(app_id)} -> "
#                         f"{json.dumps(app['root'])};"
#                     )

#                 dot.append("}")
#                 st.graphviz_chart(
#                     "\n".join(dot),
#                     use_container_width=True
#                 )
#                 st.caption("Graph retrieved from the saved Neo4j snapshot.")

#                 # Neo4j-computed graph analysis for saved snapshots.
#                 # The root is excluded from the dependency-depth table.
#                 analysis_rows = saved_graph["analysis"]
#                 review_count = sum(
#                     row["pathCount"] > 1 for row in analysis_rows
#                 )

#                 st.subheader("Saved Snapshot — Cypher Analysis")
#                 metric1, metric2, metric3 = st.columns(3)
#                 metric1.metric("Packages in Snapshot", len(saved_graph["packages"]))
#                 metric2.metric("Analyzed Dependencies", len(analysis_rows))
#                 metric3.metric("Multiple-Path Review Flags", review_count)

#                 if analysis_rows:
#                     st.dataframe(
#                         pd.DataFrame(analysis_rows),
#                         hide_index=True,
#                         use_container_width=True,
#                     )
#                 else:
#                     st.info("No reachable dependencies found within 10 levels.")

#                 st.caption(
#                     "Dependency depths and review flags are calculated by Neo4j "
#                     "Cypher queries. The traversal is limited to 10 dependency "
#                     "links. Multiple paths indicate a structure for review, "
#                     "not a confirmed vulnerability."
#                 )

#                 show_potential_risk_areas(analysis_rows, key="saved")

#             except Exception as error:
#                 st.error(f"Could not load saved graph: {error}")

#         # Step 11F: Temporary Neo4j analysis

#         st.divider()
#         st.subheader("Analyze Without Saving")

#         st.write(
#             "Use Neo4j to analyze the graph without "
#             "creating a permanent snapshot."
#         )

#         preview_key = (
#             package_key,
#             tuple(sorted(
#                 (e["source"], e["dependency"])
#                 for e in edges
#             ))
#         )

#         if st.button("Analyze Graph Without Saving"):

#             if not neo4j_password:
#                 st.error("Enter your Neo4j password above.")

#             elif osv_errors:
#                 st.error(
#                     "Some OSV checks failed. "
#                     "Complete them before analysis."
#                 )

#             elif warnings:
#                 st.error(
#                     "Dependency warnings require review."
#                 )

#             else:
#                 try:
#                     with st.spinner(
#                         "Running temporary Neo4j analysis..."
#                     ):
#                         preview = analyze_without_saving(
#                             password=neo4j_password,
#                             package_name=selected_package,
#                             package_version=selected_version,
#                             packages=packages,
#                             edges=edges,
#                             osv_results=osv_results
#                         )

#                     st.session_state["preview_result"] = preview
#                     st.session_state["preview_key"] = preview_key

#                 except Exception as error:
#                     st.error(f"Analysis failed: {error}")

#         if (
#             st.session_state.get("preview_key") == preview_key
#             and "preview_result" in st.session_state
#         ):
#             preview = st.session_state["preview_result"]

#             st.success(
#                 "Neo4j analysis completed. "
#                 "Temporary database changes rolled back."
#             )

#             c1, c2, c3 = st.columns(3)

#             c1.metric(
#                 "Packages",
#                 len(preview["packages"])
#             )

#             c2.metric(
#                 "Dependency Links",
#                 len(preview["edges"])
#             )

#             review_count = sum(
#                 row["pathCount"] > 1
#                 for row in preview["analysis"]
#             )

#             c3.metric(
#                 "Multiple-Path Review Flags",
#                 review_count
#             )

#             st.subheader("Neo4j Dependency Analysis")

#             st.dataframe(
#                 pd.DataFrame(preview["analysis"]),
#                 hide_index=True,
#                 use_container_width=True
#             )

#             # Render the graph returned by Neo4j.
#             dot = [
#                 "digraph G {",
#                 "rankdir=TB;",
#                 'node [shape=box, style="rounded,filled"];',
#                 'edge [color="#64748B"];'
#             ]

#             for p in preview["packages"]:
#                 label = (
#                     f"{p['name']} {p['version']}\n"
#                     f"OSV records: {p['advisories']}"
#                 )

#                 if p["id"] == preview["root"]:
#                     color = "#D5F5E3"
#                 elif p["advisories"] > 0:
#                     color = "#FADBD8"
#                 else:
#                     color = "#D6EAF8"

#                 dot.append(
#                     f"{json.dumps(p['id'])} "
#                     f"[label={json.dumps(label)}, "
#                     f"fillcolor={json.dumps(color)}];"
#                 )

#             for edge in preview["edges"]:
#                 dot.append(
#                     f"{json.dumps(edge['source'])} -> "
#                     f"{json.dumps(edge['target'])};"
#                 )

#             dot.append("}")

#             st.subheader("Graph Retrieved from Neo4j")

#             st.graphviz_chart(
#                 "\n".join(dot),
#                 use_container_width=True
#             )

#             st.caption(
#                 "Green = selected root package. "
#                 "Red = linked OSV records. "
#                 "Blue = no records linked in this analysis."
#             )

#             show_potential_risk_areas(preview["analysis"], key="temporary")




import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from build_dependency_edges import build_dependency_edges
from osv_lookup import fetch_osv_vulnerabilities
from neo4j_dynamic_import import save_dynamic_analysis
from neo4j_temporary_analysis import analyze_without_saving
from neo4j_saved_view import load_saved_graph
import pandas as pd
import streamlit as st
from packaging.utils import canonicalize_name
from packaging.version import Version, InvalidVersion


# -----------------------------------------
# Explainable structural review indicators
# -----------------------------------------
def show_potential_risk_areas(analysis_rows, *, key):
    """Render structural review findings computed from Neo4j Cypher data."""
    st.subheader("Potential Risk Areas")

    items = []
    for row in analysis_rows:
        paths = int(row.get("pathCount") or 0)
        depth = int(row.get("minimumDepth") or 0)
        advisories = int(row.get("advisoryRecords") or 0)
        multiple = paths > 1
        deep = depth >= 3
        if not (multiple or deep):
            continue
        reasons = []
        if multiple:
            reasons.append("Multiple dependency paths")
        if deep:
            reasons.append("Deep dependency (minimum depth >= 3)")
        items.append({
            "package": str(row["package"]).rsplit("@", 1)[0],
            "version": row.get("version") or (str(row["package"]).rsplit("@", 1)[1] if "@" in str(row["package"]) else "N/A"),
            "minimumDepth": depth,
            "pathCount": paths,
            "linkedOSVRecords": advisories,
            "reasonForReview": "; ".join(reasons),
        })

    multiple_count = sum(int(r.get("pathCount") or 0) > 1 for r in analysis_rows)
    deep_count = sum(int(r.get("minimumDepth") or 0) >= 3 for r in analysis_rows)
    c1, c2, c3 = st.columns(3)
    c1.metric("Packages for structural review", len(items))
    c2.metric("Multiple-path flags", multiple_count)
    c3.metric("Deep-dependency flags", deep_count)

    st.caption(
        "Review counts can overlap: a package may satisfy both rules. "
        "Flags reflect graph structure, not confirmed or predicted vulnerabilities."
    )

    if items:
        df = pd.DataFrame(items).sort_values(
            ["pathCount", "minimumDepth", "package"],
            ascending=[False, False, True],
        )
        st.dataframe(df, hide_index=True, use_container_width=True)
        st.download_button(
            "Download Potential Risk Areas CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="potential_risk_areas.csv",
            mime="text/csv",
            key=f"risk_csv_{key}",
        )
    else:
        st.info("No packages matched the selected structural review rules.")

    st.info(
        "Known vulnerability matches and structural review flags are different. "
        "A flag does not prove a new or unknown vulnerability exists. "
        "A zero OSV count does not establish that a package is secure."
    )


# -----------------------------------------
# 1. Page configuration
# -----------------------------------------

st.set_page_config(
    page_title="Dynamic Dependency Analyzer",
    page_icon="🔍",
    layout="wide"
)

st.title("Software Dependency Risk Analyzer")

st.write(
    "Enter a Python package and version to "
    "analyze its resolved dependencies."
)

st.info(
    "Resolve dependencies without installing packages, check OSV, "
    "and choose between temporary Neo4j analysis or saving a snapshot."
)


# -----------------------------------------
# 2. User input form
# -----------------------------------------

with st.form("dependency_input_form"):

    package_name = st.text_input(
        "Python Package Name",
        value="streamlit"
    )

    package_version = st.text_input(
        "Package Version",
        value="1.67.0"
    )

    application_name = st.text_input(
        "Application Name (Optional)",
        placeholder="Example: My Research Application"
    )

    submitted = st.form_submit_button(
        "Analyze Dependencies",
        type="primary"
    )


# -----------------------------------------
# 3. Resolve selected Python package
# -----------------------------------------

def resolve_dependencies(name, version):

    package_name = canonicalize_name(name)
    requirement = f"{package_name}=={version}"

    with tempfile.TemporaryDirectory() as temp_dir:

        report_file = Path(temp_dir) / "resolution.json"

        command = [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--dry-run",
            "--ignore-installed",
            "--only-binary=:all:",
            "--disable-pip-version-check",
            "--no-input",
            "--quiet",
            "--report",
            str(report_file),
            requirement
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=180,
            check=False
        )

        if result.returncode != 0:
            raise RuntimeError(
                result.stderr.strip()
                or result.stdout.strip()
                or "Dependency resolution failed."
            )

        if not report_file.exists():
            raise RuntimeError(
                "pip did not generate a resolution report."
            )

        with report_file.open(
            "r", encoding="utf-8"
        ) as file:
            return json.load(file)


# -----------------------------------------
# 4. Validate and process the input
# -----------------------------------------

if submitted:

    package_name = package_name.strip()
    package_version = package_version.strip()
    application_name = application_name.strip()

    valid_name = re.fullmatch(
        r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?",
        package_name
    )

    if not valid_name:
        st.error("Enter a valid Python package name.")
        st.stop()

    try:
        Version(package_version)
    except InvalidVersion:
        st.error("Enter a valid exact package version.")
        st.stop()

    with st.spinner("Resolving package dependencies..."):

        try:
            report = resolve_dependencies(
                package_name,
                package_version
            )

        except subprocess.TimeoutExpired:
            st.error("Dependency resolution timed out.")
            st.stop()

        except Exception as error:
            st.error(f"Resolution failed: {error}")
            st.stop()

    packages = []

    for item in report.get("install", []):

        metadata = item["metadata"]

        packages.append({
            "package": canonicalize_name(
                metadata["name"]
            ),
            "version": metadata["version"],
            "directly_requested": bool(
                item.get("requested", False)
            )
        })

    st.session_state["resolved_packages"] = packages
    st.session_state["resolution_report"] = report
    st.session_state["selected_package"] = (
        canonicalize_name(package_name)
    )
    st.session_state["selected_version"] = package_version
    st.session_state["application_name"] = application_name


# -----------------------------------------
# 5. Display analysis results
# -----------------------------------------

if "resolution_report" in st.session_state:

    packages = st.session_state["resolved_packages"]

    selected_package = st.session_state["selected_package"]
    selected_version = st.session_state["selected_version"]
    application_name = st.session_state["application_name"]

    st.success("Dependency resolution completed!")

    st.subheader("Analysis Summary")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Packages", len(packages))
    col2.metric(
        "Other Resolved Packages",
        max(len(packages) - 1, 0)
    )
    col3.metric(
        "Python Version",
        f"{sys.version_info.major}.{sys.version_info.minor}"
    )

    st.write(
        "**Selected package:**",
        f"{selected_package} {selected_version}"
    )

    if application_name:
        st.write(
            "**Application name:**",
            application_name
        )
    else:
        st.write(
            "**Application name:** Not specified "
            "(package-only analysis)"
        )

    st.subheader("Resolved Package Versions")

    st.dataframe(
        pd.DataFrame(packages),
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download Resolution JSON",
        data=json.dumps(
            st.session_state["resolution_report"],
            indent=2
        ),
        file_name="dynamic_resolution.json",
        mime="application/json"
    )

    st.caption(
        "These results reflect pip's resolution for the current "
        "Python environment. OSV and Neo4j analysis are available below."
    )

    
    # Build dependency relationships dynamically
    edges, warnings = build_dependency_edges(
        st.session_state["resolution_report"]
    )

    st.subheader("Dependency Relationships")

    st.metric("Dependency Relationships", len(edges))

    if edges:
        st.dataframe(
            pd.DataFrame(edges),
            hide_index=True,
            use_container_width=True
        )
    else:
        st.warning(
            "No dependency relationships were identified."
        )

    if warnings:
        st.warning(
            "Some dependency relationships need review."
        )
        with st.expander("View dependency warnings"):
            for warning in warnings:
                st.write(warning)

    
    # -----------------------------------------
    # Step 11C: Automatic OSV vulnerability check
    # -----------------------------------------

    st.subheader("OSV Vulnerability Analysis")

    # Identify the exact resolved package configuration.
    # This prevents displaying results from an older analysis.
    package_key = tuple(sorted(
        (p["package"], p["version"])
        for p in packages
    ))

    if st.button("Check Known Vulnerabilities", type="primary"):

        progress = st.progress(0)
        status = st.empty()

        def update_progress(current, total, package_id):
            progress.progress(current / total)
            status.text(
                f"Checked {current}/{total}: {package_id}"
            )

        with st.spinner("Checking package versions using OSV..."):
            osv_results, osv_errors = (
                fetch_osv_vulnerabilities(
                    packages,
                    progress_callback=update_progress
                )
            )

        st.session_state["osv_results"] = osv_results
        st.session_state["osv_errors"] = osv_errors
        st.session_state["osv_package_key"] = package_key

        progress.empty()
        status.empty()

    # Display results only for the currently resolved packages.
    if (
        st.session_state.get("osv_package_key") == package_key
        and "osv_results" in st.session_state
    ):

        osv_results = st.session_state["osv_results"]
        osv_errors = st.session_state["osv_errors"]

        total_advisories = sum(
            row["advisoryRecords"]
            for row in osv_results
        )

        affected_packages = sum(
            row["advisoryRecords"] > 0
            for row in osv_results
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Packages Successfully Checked",
            f"{len(osv_results)}/{len(packages)}"
        )

        col2.metric(
            "Packages With OSV Records",
            affected_packages
        )

        col3.metric(
            "OSV Advisory Matches",
            total_advisories
        )

        st.subheader("Package Vulnerability Results")

        table_data = [
            {
                "package": row["package"],
                "version": row["version"],
                "advisoryRecords": row["advisoryRecords"],
                "distinctCVEs": row["distinctCVEs"]
            }
            for row in osv_results
        ]

        st.dataframe(
            pd.DataFrame(table_data),
            hide_index=True,
            use_container_width=True
        )

        if osv_errors:
            st.warning(
                f"{len(osv_errors)} package(s) could not "
                "be checked. Their vulnerability status "
                "is unknown."
            )

            with st.expander("View OSV query errors"):
                st.dataframe(
                    pd.DataFrame(osv_errors),
                    hide_index=True
                )
        else:
            st.success(
                "OSV queries completed for all "
                "resolved package versions."
            )

        # Display detailed OSV advisories grouped by distinct CVEs.
        vulnerability_rows = []
        advisory_rows = []

        for package_result in osv_results:
            package_id = package_result.get("packageId", "")
            cve_map = {}

            for advisory in package_result.get("vulnerabilities", []):
                advisory_id = advisory.get("id", "Unknown")
                aliases = advisory.get("aliases") or []
                cve_ids = sorted({alias for alias in aliases if alias.startswith("CVE-")})
                severity = (advisory.get("database_specific") or {}).get("severity") or "Not provided"
                summary = advisory.get("summary") or "No summary provided"
                fixed_versions = sorted({
                    event["fixed"]
                    for affected in advisory.get("affected", [])
                    for version_range in affected.get("ranges", [])
                    for event in version_range.get("events", [])
                    if "fixed" in event
                })
                fixed_text = ", ".join(fixed_versions) if fixed_versions else "Not specified"
                advisory_rows.append({
                    "package": package_id,
                    "advisoryID": advisory_id,
                    "CVE IDs": ", ".join(cve_ids) if cve_ids else "None listed",
                    "severity": severity,
                    "summary": summary,
                    "fixedVersion(s)": fixed_text,
                })

                for cve_id in cve_ids:
                    item = cve_map.setdefault(cve_id, {
                        "package": package_id,
                        "CVE": cve_id,
                        "severity": "Not provided",
                        "description": "No summary provided",
                        "fixedVersion(s)": set(),
                        "advisoryIDs": set(),
                    })
                    item["advisoryIDs"].add(advisory_id)
                    item["fixedVersion(s)"].update(fixed_versions)
                    # Prefer details from a GHSA advisory over the PYSEC duplicate.
                    if advisory_id.startswith("GHSA-") or item["description"] == "No summary provided":
                        item["description"] = summary
                    if severity != "Not provided":
                        item["severity"] = severity

            for item in cve_map.values():
                item["advisoryIDs"] = ", ".join(sorted(item["advisoryIDs"]))
                item["fixedVersion(s)"] = (
                    ", ".join(sorted(item["fixedVersion(s)"]))
                    if item["fixedVersion(s)"] else "Not specified"
                )
                vulnerability_rows.append(item)

        if advisory_rows:
            st.subheader("Known Vulnerability Details")
            unique_df = pd.DataFrame(vulnerability_rows)
            advisory_df = pd.DataFrame(advisory_rows)

            st.metric("Distinct CVE IDs", len(unique_df))
            if not unique_df.empty:
                st.dataframe(unique_df, hide_index=True, use_container_width=True)
                st.download_button(
                    "Download Unique CVEs CSV",
                    data=unique_df.to_csv(index=False).encode("utf-8"),
                    file_name="unique_cve_details.csv", mime="text/csv",
                    key="download_unique_cve_details"
                )
            else:
                st.info("OSV returned advisories without CVE aliases.")

            with st.expander(f"View all {len(advisory_df)} original OSV advisory records"):
                st.dataframe(advisory_df, hide_index=True, use_container_width=True)
                st.download_button(
                    "Download All Advisory Records CSV",
                    data=advisory_df.to_csv(index=False).encode("utf-8"),
                    file_name="all_osv_advisories.csv", mime="text/csv",
                    key="download_all_osv_advisories"
                )
            st.caption("A CVE may appear in multiple advisory records. Fixed versions are as listed in the advisories; review compatibility and all remaining CVEs before upgrading.")

        # Preserve the full OSV results for Neo4j import.
        st.download_button(
            "Download OSV Results JSON",
            data=json.dumps(
                {
                    "packages": osv_results,
                    "errors": osv_errors
                },
                indent=2
            ),
            file_name="dynamic_osv_results.json",
            mime="application/json"
        )

        st.caption(
            "A zero count means OSV returned no matching "
            "records for that package version at query time. "
            "It does not establish that the package is secure."
        )


        
        # -----------------------------------------
        # Step 11D: Save analysis to Neo4j
        # -----------------------------------------

        st.divider()
        st.subheader("Neo4j Graph Analysis")

        st.write(
            "Save this resolved dependency configuration "
            "in Neo4j for graph-based analysis."
        )

        neo4j_password = st.text_input(
            "Neo4j Password",
            type="password",
            key="dynamic_neo4j_password"
        )

        if st.button(
            "Save Analysis to Neo4j",
            type="primary"
        ):

            if not neo4j_password:
                st.error("Enter your Neo4j password.")

            elif osv_errors:
                st.error(
                    "Some OSV checks failed. "
                    "Complete them before saving."
                )

            elif warnings:
                st.error(
                    "Dependency warnings were detected. "
                    "Review them before importing."
                )

            else:
                try:
                    with st.spinner(
                        "Creating the Neo4j graph..."
                    ):

                        result = save_dynamic_analysis(
                            password=neo4j_password,
                            package_name=selected_package,
                            package_version=selected_version,
                            application_name=application_name,
                            packages=packages,
                            edges=edges,
                            osv_results=osv_results
                        )

                    st.session_state[
                        "saved_dynamic_snapshot"
                    ] = result
                    st.session_state["saved_snapshot_key"] = (
                        package_key,
                        tuple(sorted(
                            (e["source"], e["dependency"])
                            for e in edges
                        )),
                        application_name
                    )

                except Exception as error:
                    st.error(
                        f"Neo4j import failed: {error}"
                    )

        current_saved_key = (
            package_key,
            tuple(sorted(
                (e["source"], e["dependency"])
                for e in edges
            )),
            application_name
        )

        if (
            "saved_dynamic_snapshot" in st.session_state
            and st.session_state.get("saved_snapshot_key") == current_saved_key
        ):
            result = st.session_state["saved_dynamic_snapshot"]

            st.success("Analysis saved to Neo4j!")
            st.write("**Snapshot:**", result["snapshot"])

            col1, col2, col3 = st.columns(3)
            col1.metric("Packages", result["packages"])
            col2.metric("Dependency Links", result["relationships"])
            col3.metric("OSV Records", result["osvRecords"])

            st.subheader("Saved Dependency Graph")
            try:
                # These nodes and relationships are read from Neo4j,
                # not from the original pip resolution report.
                saved_graph = load_saved_graph(
                    neo4j_password,
                    result["snapshot"]
                )

                dot = [
                    "digraph SavedDependencies {",
                    "rankdir=TB;",
                    'graph [pad=0.3, nodesep=0.5, ranksep=0.6];',
                    'node [shape=box, style="rounded,filled"];',
                    'edge [color="#64748B"];'
                ]

                root_id = f"{selected_package}@{selected_version}"
                for p in saved_graph["packages"]:
                    label = (
                        f"{p['name']} {p['version']}\n"
                        f"OSV records: {p['advisories']}"
                    )
                    if p["id"] == root_id:
                        color = "#D5F5E3"
                    elif p["advisories"] > 0:
                        color = "#FADBD8"
                    else:
                        color = "#D6EAF8"

                    dot.append(
                        f"{json.dumps(p['id'])} "
                        f"[label={json.dumps(label)}, "
                        f"fillcolor={json.dumps(color)}];"
                    )

                for edge in saved_graph["edges"]:
                    dot.append(
                        f"{json.dumps(edge['source'])} -> "
                        f"{json.dumps(edge['target'])};"
                    )

                for app in saved_graph["applications"]:
                    app_id = "application:" + app["id"]
                    dot.append(
                        f"{json.dumps(app_id)} "
                        f"[label={json.dumps(app['name'])}, "
                        'shape=oval, fillcolor="#D5F5E3"];'
                    )
                    dot.append(
                        f"{json.dumps(app_id)} -> "
                        f"{json.dumps(app['root'])};"
                    )

                dot.append("}")
                st.graphviz_chart(
                    "\n".join(dot),
                    use_container_width=True
                )
                st.caption("Graph retrieved from the saved Neo4j snapshot.")

                # Neo4j-computed graph analysis for saved snapshots.
                # The root is excluded from the dependency-depth table.
                analysis_rows = saved_graph["analysis"]
                review_count = sum(
                    row["pathCount"] > 1 for row in analysis_rows
                )

                st.subheader("Saved Snapshot — Cypher Analysis")
                metric1, metric2, metric3 = st.columns(3)
                metric1.metric("Packages in Snapshot", len(saved_graph["packages"]))
                metric2.metric("Analyzed Dependencies", len(analysis_rows))
                metric3.metric("Multiple-Path Review Flags", review_count)

                if analysis_rows:
                    st.dataframe(
                        pd.DataFrame(analysis_rows),
                        hide_index=True,
                        use_container_width=True,
                    )
                else:
                    st.info("No reachable dependencies found within 10 levels.")

                st.caption(
                    "Dependency depths and review flags are calculated by Neo4j "
                    "Cypher queries. The traversal is limited to 10 dependency "
                    "links. Multiple paths indicate a structure for review, "
                    "not a confirmed vulnerability."
                )

                show_potential_risk_areas(analysis_rows, key="saved")

            except Exception as error:
                st.error(f"Could not load saved graph: {error}")

        # Step 11F: Temporary Neo4j analysis

        st.divider()
        st.subheader("Analyze Without Saving")

        st.write(
            "Use Neo4j to analyze the graph without "
            "creating a permanent snapshot."
        )

        preview_key = (
            package_key,
            tuple(sorted(
                (e["source"], e["dependency"])
                for e in edges
            ))
        )

        if st.button("Analyze Graph Without Saving"):

            if not neo4j_password:
                st.error("Enter your Neo4j password above.")

            elif osv_errors:
                st.error(
                    "Some OSV checks failed. "
                    "Complete them before analysis."
                )

            elif warnings:
                st.error(
                    "Dependency warnings require review."
                )

            else:
                try:
                    with st.spinner(
                        "Running temporary Neo4j analysis..."
                    ):
                        preview = analyze_without_saving(
                            password=neo4j_password,
                            package_name=selected_package,
                            package_version=selected_version,
                            packages=packages,
                            edges=edges,
                            osv_results=osv_results
                        )

                    st.session_state["preview_result"] = preview
                    st.session_state["preview_key"] = preview_key

                except Exception as error:
                    st.error(f"Analysis failed: {error}")

        if (
            st.session_state.get("preview_key") == preview_key
            and "preview_result" in st.session_state
        ):
            preview = st.session_state["preview_result"]

            st.success(
                "Neo4j analysis completed. "
                "Temporary database changes rolled back."
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Packages",
                len(preview["packages"])
            )

            c2.metric(
                "Dependency Links",
                len(preview["edges"])
            )

            review_count = sum(
                row["pathCount"] > 1
                for row in preview["analysis"]
            )

            c3.metric(
                "Multiple-Path Review Flags",
                review_count
            )

            st.subheader("Neo4j Dependency Analysis")

            st.dataframe(
                pd.DataFrame(preview["analysis"]),
                hide_index=True,
                use_container_width=True
            )

            # Render the graph returned by Neo4j.
            dot = [
                "digraph G {",
                "rankdir=TB;",
                'node [shape=box, style="rounded,filled"];',
                'edge [color="#64748B"];'
            ]

            for p in preview["packages"]:
                label = (
                    f"{p['name']} {p['version']}\n"
                    f"OSV records: {p['advisories']}"
                )

                if p["id"] == preview["root"]:
                    color = "#D5F5E3"
                elif p["advisories"] > 0:
                    color = "#FADBD8"
                else:
                    color = "#D6EAF8"

                dot.append(
                    f"{json.dumps(p['id'])} "
                    f"[label={json.dumps(label)}, "
                    f"fillcolor={json.dumps(color)}];"
                )

            for edge in preview["edges"]:
                dot.append(
                    f"{json.dumps(edge['source'])} -> "
                    f"{json.dumps(edge['target'])};"
                )

            dot.append("}")

            st.subheader("Graph Retrieved from Neo4j")

            st.graphviz_chart(
                "\n".join(dot),
                use_container_width=True
            )

            st.caption(
                "Green = selected root package. "
                "Red = linked OSV records. "
                "Blue = no records linked in this analysis."
            )

            show_potential_risk_areas(preview["analysis"], key="temporary")
