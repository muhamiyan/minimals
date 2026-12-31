"""ERPNext-style account code generation (4-digit hierarchical numbering)."""
from __future__ import annotations


def next_child_account_code(
    parent_code: str,
    *,
    sibling_codes: set[str],
    existing_codes: set[str],
) -> str:
    """Return the next unused child code for ``parent_code``.

    ERPNext numbers use 4-digit hierarchical blocks: ``1000`` -> ``1100`` ->
    ``1110`` -> ``1111``. Each level increments at the next decimal place;
    codes already used by siblings (or anywhere else) are skipped.
    """
    code = (parent_code or "").strip()
    if code.isdigit() and len(code) == 4:
        last_nonzero = max(
            (index for index, char in enumerate(code) if char != "0"),
            default=-1,
        )
        remaining = len(code) - last_nonzero - 1
        if remaining >= 1:
            step = 10 ** (remaining - 1)
            base = int(code)
            upper = base + 10 * step
            for candidate in range(base + step, upper, step):
                if candidate >= 10 ** len(code):
                    break
                candidate_code = str(candidate).zfill(len(code))
                if (
                    candidate_code not in sibling_codes
                    and candidate_code not in existing_codes
                ):
                    return candidate_code

    prefix = code.rstrip(".") + "." if code else ""
    used_suffixes = [
        sibling[len(prefix):]
        for sibling in sibling_codes
        if sibling.startswith(prefix) and sibling[len(prefix):].isdigit()
    ]
    width = max([2, *(len(suffix) for suffix in used_suffixes)])
    sequence = 1
    while True:
        candidate_code = f"{prefix}{str(sequence).zfill(width)}"
        if candidate_code not in existing_codes:
            return candidate_code
        sequence += 1


__all__ = ["next_child_account_code"]
