from __future__ import annotations

from core.pfd import (
    canonical_cover,
    find_candidate_keys,
    project_pfds,
)
from core.utils import format_attrs, format_pfd


def _min_degree(
    pfds: list[tuple[frozenset[str], frozenset[str], float]],
) -> float:
    
    if not pfds:
        return 0.0
    return min(deg for _, _, deg in pfds)


def decompose_3nf(
    all_attrs: frozenset[str],
    pfds: list[tuple[frozenset[str], frozenset[str], float]],
) -> tuple[
    list[tuple[frozenset[str], list[tuple[frozenset[str], frozenset[str], float]]]],
    list[str],
]:
    threshold = _min_degree(pfds)
    steps: list[str] = []

    fc, cc_steps = canonical_cover(pfds, all_attrs, threshold)
    steps.extend(cc_steps)

    result: list[
        tuple[frozenset[str], list[tuple[frozenset[str], frozenset[str], float]]]
    ] = []

    for lhs, rhs, deg in fc:
        schema_attrs = frozenset(lhs | rhs)
        schema_pfds: list[tuple[frozenset[str], frozenset[str], float]] = [
            (lhs, rhs, deg)
        ]
        result.append((schema_attrs, schema_pfds))
        steps.append(
            f"Create relation {format_attrs(schema_attrs)} "
            f"from {format_pfd((lhs, rhs, deg))}"
        )

    keys = find_candidate_keys(all_attrs, pfds, threshold)
    has_key = any(
        any(key <= schema_attrs for schema_attrs, _ in result)
        for key in keys
    )
    if not has_key and keys:
        key = keys[0]
        result.append((key, []))
        steps.append(
            f"No relation contains a candidate key — "
            f"added key relation {format_attrs(key)}"
        )
        
    final: list[
        tuple[frozenset[str], list[tuple[frozenset[str], frozenset[str], float]]]
    ] = []
    for i, (ai, fi) in enumerate(result):
        is_subset = False
        for j, (aj, _) in enumerate(result):
            if i != j and ai < aj:
                is_subset = True
                break
        if is_subset:
            steps.append(
                f"Removed {format_attrs(ai)} (subset of another relation)"
            )
        else:
            final.append((ai, fi))

    steps.append(
        f"3NF synthesis complete → {len(final)} relation(s)."
    )
    return final, steps
