from __future__ import annotations

from core.pfd import (
    attribute_closure,
    find_candidate_keys,
    is_superkey,
    project_pfds,
)
from core.utils import format_attrs, format_pfd


def _min_degree(
    pfds: list[tuple[frozenset[str], frozenset[str], float]],
) -> float:
    """Return the minimum certainty degree among all PFDs (default 0)."""
    if not pfds:
        return 0.0
    return min(deg for _, _, deg in pfds)




def decompose_bcnf(
    all_attrs: frozenset[str],
    pfds: list[tuple[frozenset[str], frozenset[str], float]],
) -> tuple[
    list[tuple[frozenset[str], list[tuple[frozenset[str], frozenset[str], float]]]],
    list[str],
]:
   
    threshold = _min_degree(pfds)
    result: list[
        tuple[frozenset[str], list[tuple[frozenset[str], frozenset[str], float]]]
    ] = [(all_attrs, list(pfds))]
    steps: list[str] = []

    changed = True
    while changed:
        changed = False
        for i, (ri_attrs, ri_pfds) in enumerate(result):
            violation = None
            for pfd in ri_pfds:
                lhs, rhs, deg = pfd
                # Skip trivial FDs
                if rhs <= lhs:
                    continue
                if not is_superkey(lhs, ri_attrs, ri_pfds, threshold):
                    violation = pfd
                    break

            if violation is not None:
                lhs, rhs, deg = violation
                r1_attrs = frozenset(lhs | rhs)
                r2_attrs = frozenset(ri_attrs - (rhs - lhs))
                r1_pfds = project_pfds(ri_pfds, r1_attrs)
                r2_pfds = project_pfds(ri_pfds, r2_attrs)

                steps.append(
                    f"Violation: {format_pfd(violation)} in {format_attrs(ri_attrs)} "
                    f"(LHS is not a superkey). "
                    f"Decompose into {format_attrs(r1_attrs)} and {format_attrs(r2_attrs)}."
                )

                result.pop(i)
                result.append((r1_attrs, r1_pfds))
                result.append((r2_attrs, r2_pfds))
                changed = True
                break

    steps.append(
        f"BCNF decomposition complete → {len(result)} relation(s)."
    )
    return result, steps




def check_lossless(
    original_attrs: frozenset[str],
    decomposition: list[
        tuple[frozenset[str], list[tuple[frozenset[str], frozenset[str], float]]]
    ],
    pfds: list[tuple[frozenset[str], frozenset[str], float]],
) -> bool:
 
    if len(decomposition) <= 1:
        return True

    threshold = _min_degree(pfds)
    schemas = [attrs for attrs, _ in decomposition]

   
    attrs_list = sorted(original_attrs)
    n = len(schemas)
    m = len(attrs_list)
    attr_idx = {a: j for j, a in enumerate(attrs_list)}


    table: list[list[int]] = []
    sub_counter = 1
    for i, schema in enumerate(schemas):
        row: list[int] = []
        for j, attr in enumerate(attrs_list):
            if attr in schema:
                row.append(0)  # distinguished 'a' value
            else:
                row.append(sub_counter)
                sub_counter += 1
        table.append(row)

   
    changed = True
    while changed:
        changed = False
        for lhs, rhs, deg in pfds:
            if deg < threshold:
                continue
            lhs_cols = [attr_idx[a] for a in lhs if a in attr_idx]
            rhs_cols = [attr_idx[a] for a in rhs if a in attr_idx]

         
            groups: dict[tuple[int, ...], list[int]] = {}
            for i in range(n):
                key = tuple(table[i][c] for c in lhs_cols)
                groups.setdefault(key, []).append(i)

            for _, rows in groups.items():
                if len(rows) < 2:
                    continue
                for col in rhs_cols:
                    vals = [table[r][col] for r in rows]
                    target = 0 if 0 in vals else min(vals)
                    for r in rows:
                        if table[r][col] != target:
                            table[r][col] = target
                            changed = True


    for row in table:
        if all(v == 0 for v in row):
            return True
    return False


def check_dependency_preserving(
    original_pfds: list[tuple[frozenset[str], frozenset[str], float]],
    decomposition: list[
        tuple[frozenset[str], list[tuple[frozenset[str], frozenset[str], float]]]
    ],
) -> bool:
   
    all_projected: list[tuple[frozenset[str], frozenset[str], float]] = []
    for _, rpfds in decomposition:
        all_projected.extend(rpfds)

    for lhs, rhs, deg in original_pfds:
        cl = attribute_closure(lhs, all_projected, deg)
        if not rhs <= cl:
            return False
    return True
