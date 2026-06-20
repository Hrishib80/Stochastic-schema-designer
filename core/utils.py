from __future__ import annotations


def parse_fd_string(fd_string: str) -> tuple[frozenset[str], frozenset[str]]:
    normalised = fd_string.replace("→", "->")

    parts = normalised.split("->")
    if len(parts) != 2:
        raise ValueError(
            f"Invalid FD string '{fd_string}': expected exactly one '->' or '→' separator."
        )

    lhs_raw, rhs_raw = parts

    lhs = frozenset(
        attr.strip()
        for attr in lhs_raw.split(",")
        if attr.strip()
    )
    rhs = frozenset(
        attr.strip()
        for attr in rhs_raw.split(",")
        if attr.strip()
    )

    if not lhs:
        raise ValueError(f"Invalid FD string '{fd_string}': LHS is empty.")
    if not rhs:
        raise ValueError(f"Invalid FD string '{fd_string}': RHS is empty.")

    return lhs, rhs


def format_attrs(attrs: frozenset[str] | set[str]) -> str:
    if not attrs:
        return "{}"
    return "{" + ", ".join(sorted(attrs)) + "}"


def format_pfd(
    pfd: tuple[frozenset[str], frozenset[str], float],
) -> str:
    lhs, rhs, degree = pfd
    return f"{format_attrs(lhs)} → {format_attrs(rhs)} [α={degree}]"