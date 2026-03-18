"""Tests for Formatter class and MIN_RUN_FOR_HYPHEN constant.

All tests cover GB/T 7714-2015 citation range formatting rules.
Separator must be U+002D HYPHEN-MINUS (ASCII 0x2D), never U+2013 EN DASH.
Two-consecutive behavior controlled by MIN_RUN_FOR_HYPHEN=3.
"""
import pytest
from processor.formatter import Formatter, MIN_RUN_FOR_HYPHEN


class TestMinRunForHyphen:
    """Tests for the MIN_RUN_FOR_HYPHEN module-level constant."""

    def test_min_run_for_hyphen_is_three(self):
        """MIN_RUN_FOR_HYPHEN must be 3 so two consecutive yields comma."""
        assert MIN_RUN_FOR_HYPHEN == 3


class TestFormatterThreeConsecutive:
    """Three consecutive numbers must produce a hyphen range."""

    def test_three_consecutive_produces_hyphen_range(self):
        """[1,2,3] -> '[1-3]'"""
        assert Formatter().format_group([1, 2, 3]) == "[1-3]"

    def test_five_seven_produces_hyphen_range(self):
        """[5,6,7] -> '[5-7]'"""
        assert Formatter().format_group([5, 6, 7]) == "[5-7]"


class TestFormatterNonConsecutive:
    """Non-consecutive numbers must produce comma-separated list."""

    def test_nonconsecutive_produces_comma(self):
        """[1,3,5] -> '[1,3,5]'"""
        assert Formatter().format_group([1, 3, 5]) == "[1,3,5]"


class TestFormatterMixed:
    """Mixed consecutive and non-consecutive must segment correctly."""

    def test_mixed_three_plus_two(self):
        """[1,2,3,5,6] -> '[1-3,5,6]'"""
        assert Formatter().format_group([1, 2, 3, 5, 6]) == "[1-3,5,6]"

    def test_mixed_three_plus_one(self):
        """[2,3,4,6] -> '[2-4,6]'"""
        assert Formatter().format_group([2, 3, 4, 6]) == "[2-4,6]"


class TestFormatterTwoConsecutive:
    """Two consecutive numbers must produce comma (NOT hyphen) per MIN_RUN_FOR_HYPHEN=3."""

    def test_two_consecutive_produces_comma_not_hyphen(self):
        """[1,2] -> '[1,2]' (two consecutive = comma, not hyphen)"""
        assert Formatter().format_group([1, 2]) == "[1,2]"


class TestFormatterSeparatorIsHyphenMinus:
    """Separator must be U+002D HYPHEN-MINUS, never U+2013 EN DASH."""

    def test_no_en_dash_in_output(self):
        """Result must NOT contain UTF-8 encoding of en-dash (\\xe2\\x80\\x93)."""
        result = Formatter().format_group([1, 2, 3])
        assert b'\xe2\x80\x93' not in result.encode('utf-8'), (
            f"en-dash detected in output: {result!r}"
        )

    def test_separator_is_0x2d(self):
        """The '-' character in '[1-3]' must be byte 0x2D HYPHEN-MINUS."""
        result = Formatter().format_group([1, 2, 3])
        assert result == "[1-3]"
        # Confirm the character between '1' and '3' is ASCII hyphen-minus
        sep_char = result[2]  # '[1-3]' -> index 2 is '-'
        assert sep_char.encode('utf-8') == b'\x2d', (
            f"Expected 0x2D but got {sep_char.encode('utf-8')!r}"
        )
