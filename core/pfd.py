from __future__ import annotations

import itertools
from core.utils import format_attrs, format_pfd




def attribute_closure(
    attrs: frozenset[str],
    pfds: list[tuple[frozenset[str], frozenset[str], float]],
    threshold: float,
) -> frozenset[str]:
    closure = set(attrs)
    changed = True
    while changed:
        changed = False
        for lhs, rhs, deg in pfds:
            if deg >= threshold and lhs <= closure and not rhs <= closure:
                closure |= rhs
                changed = True
    return frozenset(closure)



def is_superkey(
    attrs: frozenset[str],
    all_attrs: frozenset[str],
    pfds: list[tuple[frozenset[str], frozenset[str], float]],
    threshold: float,
) -> bool:
    return attribute_closure(attrs, pfds, threshold) >= all_attrs


def find_candidate_keys(
    all_attrs: frozenset[str],
    pfds: list[tuple[frozenset[str], frozenset[str], float]],
    threshold: float,
) -> list[frozenset[str]]:
    rhs_attrs: set[str] = set()
    for _, rhs, deg in pfds:
        if deg >= threshold:
            rhs_attrs |= rhs
    must_have = frozenset(all_attrs - rhs_attrs)

    if is_superkey(must_have, all_attrs, pfds, threshold):
        return [must_have]

    remaining = sorted(all_attrs - must_have)

    candidate_keys: list[frozenset[str]] = []

    for size in range(0, len(remaining) + 1):
        for combo in itertools.combinations(remaining, size):
            candidate = must_have | frozenset(combo)
            # Skip if a known candidate key is already a subset
            if any(ck < candidate for ck in candidate_keys):
                continue
            if is_superkey(candidate, all_attrs, pfds, threshold):
                candidate_keys.append(candidate)

    return candidate_keys if candidate_keys else [all_attrs]



def canonical_cover(
    pfds: list[tuple[frozenset[str], frozenset[str], float]],
    all_attrs: frozenset[str],
    threshold: float,
) -> tuple[list[tuple[frozenset[str], frozenset[str], float]], list[str]]:
    steps: list[str] = []

    split: list[tuple[frozenset[str], frozenset[str], float]] = []
    for lhs, rhs, deg in pfds:
        for attr in sorted(rhs):
            split.append((lhs, frozenset({attr}), deg))
    steps.append(
        f"Split RHS → {len(split)} single-attribute PFDs"
    )

    current = list(split)
    i = 0
    while i < len(current):
        lhs, rhs, deg = current[i]
        if len(lhs) <= 1:
            i += 1
            continue
        reduced = False
        for attr in sorted(lhs):
            new_lhs = lhs - {attr}
            cl = attribute_closure(new_lhs, current, deg)
            if rhs <= cl:
                old_pfd = format_pfd((lhs, rhs, deg))
                current[i] = (new_lhs, rhs, deg)
                lhs = new_lhs  # update for next iteration on same PFD
                steps.append(
                    f"Remove extraneous attribute {attr} from LHS: "
                    f"{old_pfd} → {format_pfd(current[i])}"
                )
                reduced = True
                # Don't increment — check again with the new (smaller) LHS
                break
        if not reduced:
            i += 1

    i = 0
    while i < len(current):
        fd = current[i]
        rest = current[:i] + current[i + 1:]
        lhs, rhs, deg = fd
        cl = attribute_closure(lhs, rest, deg)
        if rhs <= cl:
            steps.append(f"Remove redundant PFD: {format_pfd(fd)}")
            current.pop(i)
        else:
            i += 1

    merged_map: dict[tuple[frozenset[str], float], frozenset[str]] = {}
    for lhs, rhs, deg in current:
        key = (lhs, deg)
        merged_map[key] = merged_map.get(key, frozenset()) | rhs

    merged: list[tuple[frozenset[str], frozenset[str], float]] = [
        (lhs, rhs, deg) for (lhs, deg), rhs in merged_map.items()
    ]

    if len(merged) < len(current):
        steps.append(
            f"Merged PFDs with same LHS & degree → {len(merged)} PFDs"
        )

    steps.append(f"Canonical cover computed: {len(merged)} PFDs")

    return merged, steps

def project_pfds(
    pfds: list[tuple[frozenset[str], frozenset[str], float]],
    sub_attrs: frozenset[str],
) -> list[tuple[frozenset[str], frozenset[str], float]]:
    degrees = sorted({deg for _, _, deg in pfds})
    sub = frozenset(sub_attrs)
    lhs_candidates: set[frozenset[str]] = set()
    for lhs, _, _ in pfds:
        isect = lhs & sub
        if isect:
            lhs_candidates.add(isect)
    for attr in sub:
        lhs_candidates.add(frozenset({attr}))

    projected: list[tuple[frozenset[str], frozenset[str], float]] = []
    seen: set[tuple[frozenset[str], frozenset[str], float]] = set()

    for deg in degrees:
        for lhs in lhs_candidates:
            cl = attribute_closure(lhs, pfds, deg)
            rhs = (cl & sub) - lhs
            if rhs:
                entry = (lhs, frozenset(rhs), deg)
                if entry not in seen:
                    seen.add(entry)
                    projected.append(entry)

    return projected
