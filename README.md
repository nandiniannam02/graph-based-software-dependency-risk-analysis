# Graph-Based Analysis and Visualization of Software Dependency Risks

A Python/Streamlit research prototype for investigating **version-specific Python package dependencies**, published OSV advisories, and Neo4j dependency paths. The application supports a persistent snapshot mode and a temporary Neo4j transaction mode that retrieves results before rolling back the preview graph.

## What it does

- Accepts a PyPI package name and exact version (optional application label).
- Runs `pip install --dry-run --ignore-installed --only-binary=:all: --report` to resolve packages **without installing the selected package**. The selected interpreter and current package-index state can affect the result.
- Converts resolved `Requires-Dist` metadata into directed package-to-package relationships.
- Queries the public OSV API (`POST https://api.osv.dev/v1/query`) for known advisories and associated CVE aliases. An advisory record is not necessarily one unique CVE.
- Uses Neo4j/Cypher to calculate shortest and longest dependency path depth and the number of matching paths, within a **10-hop bound**.
- Displays graph data retrieved from Neo4j using Streamlit's Graphviz chart, tables, and exports.
- Flags structural **review indicators** (`pathCount > 1`, `minimumDepth >= 3`). These are not evidence of previously unknown vulnerabilities or code-level exploitability.

## Repository contents

The scripts and experiment files are deliberately kept at the **original project root** because several experiments read JSON files using relative paths. This preserves the original workflow.

| Files | Purpose |
| --- | --- |
| `dynamic_analyzer.py` | Main interactive Streamlit dependency analyzer; contains commented previous iterations as in the uploaded original |
| `app.py` | Additional Streamlit Neo4j viewer from the original project |
| `build_dependency_edges.py` | Build version-specific dependency edges from pip-resolved metadata |
| `osv_lookup.py` | Query OSV and process advisory/CVE information |
| `neo4j_dynamic_import.py` | Save/reuse a version-aware dependency snapshot |
| `neo4j_temporary_analysis.py` | Create isolated preview nodes, query, and roll back the transaction |
| `neo4j_saved_view.py` | Retrieve committed graph nodes, relationships, and path analyses |
| `prepare_*`, `import_*`, `compare_versions.py`, `collect_vulnerabilities.py` | Controlled Flask/Requests/urllib3 experiment scripts |
| `evaluate_dependency_integrity.py`, `evaluate_vulnerability_integrity.py` | Graph and advisory integrity checks |
| `*.json`, `*_integrity_results.csv` | Experimental input/output data and validations supplied in the original ZIP |

## Requirements

- **Python 3.13** (the uploaded environment uses Python 3.13)
- A reachable **Neo4j database**, named `dependencyresearch` by default; the original scripts use `neo4j://127.0.0.1:7687`, user `neo4j`
- Internet access to PyPI and `api.osv.dev`
- Optional Graphviz system installation if your Streamlit setup requests it for rendering

The corrected `requirements.txt` includes the **five directly used app libraries**, pinned to versions found in the uploaded `.venv`; the original list included experiment-resolved packages but omitted the web/database libraries. The repository intentionally does **not** ship `.venv`. Install dependencies into your own environment.

### Setup (Windows PowerShell)

From the project root:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Start Neo4j Desktop or another Neo4j instance, make sure `dependencyresearch` exists, then launch:

```powershell
python -m streamlit run dynamic_analyzer.py --server.port 8502
```

For the optional viewer:

```powershell
python -m streamlit run app.py
```

Enter the Neo4j password **at runtime in Streamlit**, never in Git. The original scripts use a local Neo4j URI/database and will need configuration changes before cloud deployment. The Streamlit app is a **local research prototype**; it is not automatically a hosted public website.

## Reproducing the experiment and interpreting results

1. Run the web application and resolve a package/version, then check OSV records.
2. Use **Analyze Without Saving** to perform Neo4j path analysis and roll back the preview graph, or **Save Analysis to Neo4j** to create/reuse a saved snapshot.
3. Use the existing experiment scripts to construct and inspect controlled Flask/Requests graphs. Some scripts require an already running Neo4j database, appropriate stored snapshots, and input JSON files in this directory.
4. Review `dependency_integrity_results.csv` and `vulnerability_integrity_results.csv`, which are **saved results from prior tests**, not tests executed by a GitHub upload.
5. For the controlled version comparison, consult `requests_historical_graph.json` and `requests_updated_graph.json`: the tested Requests root stays at 2.31.0 while urllib3 varies. This is a manually selected comparison, not automatic upgrade monitoring.

**Limitations:** This tool resolves one selected package for the running Python environment; it does not automatically scan deployed applications or establish actual exploitability. OSV only returns published vulnerability data. Structural flags are heuristic investigation prompts, and saved snapshots do not implement comprehensive historical vulnerability monitoring. Path traversal is bounded to ten hops.

## Security and version control

The ZIP excludes the original Windows virtual environment (`.venv`), generated `__pycache__`, and a bundled third-party wheel in `test_packages`. Do not commit credentials, database dumps, `.env`, or private data. Audit the included JSON/CSV experiment files for public-sharing suitability before making your GitHub repository public.

## Academic use

If referenced in a paper, link to the actual public GitHub repository after publishing. This repository contains a research implementation and experiment artifacts, not proof of production readiness or superior performance to established SCA tools.
