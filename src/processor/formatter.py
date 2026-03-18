"""GB/T 7714-2015 citation range formatter.

Formats a sorted list of citation reference numbers into the bracketed
range notation required by GB/T 7714.

Examples:
    [1, 2, 3]       -> "[1-3]"    (3+ consecutive -> hyphen range)
    [1, 3, 5]       -> "[1,3,5]"  (non-consecutive -> comma separated)
    [1, 2, 3, 5, 6] -> "[1-3,5,6]" (mixed)
    [1, 2]          -> "[1,2]"    (exactly 2 consecutive -> comma, per MIN_RUN_FOR_HYPHEN=3)

Public API:
    MIN_RUN_FOR_HYPHEN  -- module-level constant (default 3)
    Formatter           -- class with format_group(numbers) method
"""
from __future__ import annotations

MIN_RUN_FOR_HYPHEN = 3
# IMPORTANT: The separator character MUST be U+002D HYPHEN-MINUS (ASCII 0x2D).
# Do NOT use U+2013 EN DASH. The literal string "-" in Python source is 0x2D.
_HYPHEN = "-"   # U+002D, byte 0x2D


class Formatter:
    """Formats citation number groups per GB/T 7714-2015.

    The two-consecutive behavior is controlled by the module-level constant
    MIN_RUN_FOR_HYPHEN (default 3): a consecutive run of fewer than
    MIN_RUN_FOR_HYPHEN numbers is formatted with commas rather than a
    hyphen range.  Change MIN_RUN_FOR_HYPHEN to 2 if a target journal
    requires "[1-2]" for two consecutive citations.
    """

    def format_group(self, numbers: list) -> str:
        """Format a sorted list of citation numbers into a bracketed range string.

        Args:
            numbers: A pre-sorted list of integers (len >= 2).

        Returns:
            A bracketed string, e.g. "[1-3,5,6]".

        Raises:
            AssertionError: If numbers is not sorted or has fewer than 2 elements.
        """
        assert numbers == sorted(numbers), "numbers must be pre-sorted"
        assert len(numbers) >= 2, "single-item groups should not reach formatter"

        # Build consecutive runs
        runs: list = []
        current = [numbers[0]]
        for n in numbers[1:]:
            if n == current[-1] + 1:
                current.append(n)
            else:
                runs.append(current)
                current = [n]
        runs.append(current)

        # Format each run
        parts = []
        for run in runs:
            if len(run) == 1:
                parts.append(str(run[0]))
            elif len(run) < MIN_RUN_FOR_HYPHEN:
                # Two consecutive: comma separated per GB/T 7714 conservative
                # interpretation (MIN_RUN_FOR_HYPHEN=3 means 2 → comma)
                parts.append(",".join(str(x) for x in run))
            else:
                # Three or more consecutive: hyphen range using U+002D
                parts.append(f"{run[0]}{_HYPHEN}{run[-1]}")

        return "[" + ",".join(parts) + "]"
