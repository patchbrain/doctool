"""Tests for Grouper class — structural adjacency detection and MergeGroup formation.

All tests use programmatic docx fixtures from conftest.py.
Tests verify adjacency logic (CORE-05) and correct MergeGroup construction.
"""
import pytest
from docx import Document
from processor.grouper import Grouper
from processor.extractor import FieldExtractor, build_style_map


def _load_and_extract(docx_path):
    """Helper: load docx, build style_map, extract fields, return (doc, fields)."""
    doc = Document(str(docx_path))
    style_map = build_style_map(doc)
    extractor = FieldExtractor(style_map)
    fields = extractor.extract(doc)
    return doc, fields


class TestGrouperConsecutive:
    """Three adjacent consecutive REF fields produce one MergeGroup."""

    def test_consecutive_returns_one_group(self, doc_consecutive_refs):
        doc, fields = _load_and_extract(doc_consecutive_refs)
        groups = Grouper().group(fields, doc)
        assert len(groups) == 1

    def test_consecutive_group_has_three_fields(self, doc_consecutive_refs):
        doc, fields = _load_and_extract(doc_consecutive_refs)
        groups = Grouper().group(fields, doc)
        assert len(groups[0].fields) == 3

    def test_consecutive_before_string(self, doc_consecutive_refs):
        doc, fields = _load_and_extract(doc_consecutive_refs)
        groups = Grouper().group(fields, doc)
        assert groups[0].before == "[1][2][3]"

    def test_consecutive_after_string(self, doc_consecutive_refs):
        doc, fields = _load_and_extract(doc_consecutive_refs)
        groups = Grouper().group(fields, doc)
        assert groups[0].after == "[1-3]"


class TestGrouperNonConsecutive:
    """Three adjacent non-consecutive REF fields produce one MergeGroup."""

    def test_nonconsecutive_returns_one_group(self, doc_nonconsecutive_refs):
        doc, fields = _load_and_extract(doc_nonconsecutive_refs)
        groups = Grouper().group(fields, doc)
        assert len(groups) == 1

    def test_nonconsecutive_group_has_three_fields(self, doc_nonconsecutive_refs):
        doc, fields = _load_and_extract(doc_nonconsecutive_refs)
        groups = Grouper().group(fields, doc)
        assert len(groups[0].fields) == 3

    def test_nonconsecutive_after_string(self, doc_nonconsecutive_refs):
        doc, fields = _load_and_extract(doc_nonconsecutive_refs)
        groups = Grouper().group(fields, doc)
        assert groups[0].after == "[1,3,5]"


class TestGrouperMixed:
    """Five adjacent mixed-consecutive REF fields produce one MergeGroup."""

    def test_mixed_returns_one_group(self, doc_mixed_refs):
        doc, fields = _load_and_extract(doc_mixed_refs)
        groups = Grouper().group(fields, doc)
        assert len(groups) == 1

    def test_mixed_group_has_five_fields(self, doc_mixed_refs):
        doc, fields = _load_and_extract(doc_mixed_refs)
        groups = Grouper().group(fields, doc)
        assert len(groups[0].fields) == 5

    def test_mixed_after_string(self, doc_mixed_refs):
        doc, fields = _load_and_extract(doc_mixed_refs)
        groups = Grouper().group(fields, doc)
        assert groups[0].after == "[1-3,5,6]"


class TestGrouperSeparated:
    """Two pairs separated by plain text produce two MergeGroups."""

    def test_separated_returns_two_groups(self, doc_separated_refs):
        doc, fields = _load_and_extract(doc_separated_refs)
        groups = Grouper().group(fields, doc)
        assert len(groups) == 2

    def test_separated_first_group_after(self, doc_separated_refs):
        doc, fields = _load_and_extract(doc_separated_refs)
        groups = Grouper().group(fields, doc)
        assert groups[0].after == "[1,2]"

    def test_separated_second_group_after(self, doc_separated_refs):
        doc, fields = _load_and_extract(doc_separated_refs)
        groups = Grouper().group(fields, doc)
        assert groups[1].after == "[3,4]"


class TestGrouperNoRefs:
    """Document with no REF fields returns empty list."""

    def test_no_refs_returns_empty_list(self, doc_no_refs):
        doc, fields = _load_and_extract(doc_no_refs)
        groups = Grouper().group(fields, doc)
        assert groups == []


class TestGrouperMergeGroupProperties:
    """MergeGroup instances have correct default properties."""

    def test_selected_defaults_to_true(self, doc_consecutive_refs):
        doc, fields = _load_and_extract(doc_consecutive_refs)
        groups = Grouper().group(fields, doc)
        assert groups[0].selected is True

    def test_paragraph_index_matches_fields(self, doc_consecutive_refs):
        doc, fields = _load_and_extract(doc_consecutive_refs)
        groups = Grouper().group(fields, doc)
        group = groups[0]
        assert group.paragraph_index == group.fields[0].paragraph_index
