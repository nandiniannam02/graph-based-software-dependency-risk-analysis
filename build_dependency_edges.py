
from packaging.requirements import Requirement, InvalidRequirement
from packaging.markers import default_environment
from packaging.utils import canonicalize_name


def build_dependency_edges(report):
    """
    Construct package dependency relationships
    from a pip installation report.

    Returns:
        edges: list of dependency relationships
        warnings: list of issues needing review
    """

    # Collect resolved packages.
    packages = {}

    for item in report.get("install", []):
        metadata = item["metadata"]
        name = canonicalize_name(metadata["name"])

        packages[name] = {
            "id": f"{name}@{metadata['version']}",
            "name": name,
            "version": metadata["version"],
            "requirements": metadata.get("requires_dist") or []
        }

    # Track extras activated by dependencies.
    active_extras = {
        name: set() for name in packages
    }

    environment = default_environment()

    edges = set()
    warnings = set()

    # Repeat because one dependency may activate
    # optional extras of another package.
    changed = True

    while changed:
        changed = False

        for parent_name, parent in packages.items():

            extras_to_check = (
                {""} | active_extras[parent_name]
            )

            for requirement_text in parent["requirements"]:

                try:
                    requirement = Requirement(requirement_text)
                except InvalidRequirement:
                    warnings.add(
                        f"Could not parse requirement: "
                        f"{parent_name}: {requirement_text}"
                    )
                    continue

                # Check environment markers and extras.
                if requirement.marker is not None:

                    applicable = any(
                        requirement.marker.evaluate(
                            environment={
                                **environment,
                                "extra": extra
                            }
                        )
                        for extra in extras_to_check
                    )

                    if not applicable:
                        continue

                target_name = canonicalize_name(
                    requirement.name
                )

                if target_name not in packages:
                    warnings.add(
                        f"Unresolved dependency: "
                        f"{parent_name} -> {target_name}"
                    )
                    continue

                target = packages[target_name]

                # Verify selected version satisfies
                # the declared requirement.
                if requirement.specifier:

                    if not requirement.specifier.contains(
                        target["version"],
                        prereleases=True
                    ):
                        warnings.add(
                            f"Version mismatch: "
                            f"{parent_name} requires "
                            f"{requirement_text}; resolved "
                            f"{target['id']}"
                        )
                        continue

                edges.add((
                    parent["id"],
                    target["id"]
                ))

                # A dependency may activate extras
                # on another resolved package.
                new_extras = (
                    set(requirement.extras)
                    - active_extras[target_name]
                )

                if new_extras:
                    active_extras[target_name].update(
                        new_extras
                    )
                    changed = True

    results = [
        {
            "source": source,
            "dependency": target
        }
        for source, target in sorted(edges)
    ]

    return results, sorted(warnings)
