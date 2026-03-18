"""Tests for src/processor/extractor.py.

Covers CORE-01 (both superscript detection paths) and structural extraction
correctness per the FieldExtractor contract.

Run without Word fixture files:
    pytest tests/test_extractor.py -x -q -m "not requires_word_fixture"

Run the full suite (skips test if fixture missing):
    pytest tests/test_extractor.py -x -q
"""
import pytest
from pathlib import Path
from docx import Document
from lxml import etree

from processor.extractor import FieldExtractor, build_style_map

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W = f'{{{WNS}}}'


# ---------------------------------------------------------------------------
# Helper: build a run element with w:rStyle (style-inherited superscript)
# ---------------------------------------------------------------------------

def _make_run_with_rstyle(style_id: str) -> etree._Element:
    """Create an lxml run element whose rPr references a named character style."""
    run = etree.Element(f'{W}r')
    rPr = etree.SubElement(run, f'{W}rPr')
    rStyle = etree.SubElement(rPr, f'{W}rStyle')
    rStyle.set(f'{W}val', style_id)
    return run


# ---------------------------------------------------------------------------
# Test 1: doc_consecutive_refs → 3 FieldInfo objects
# ---------------------------------------------------------------------------

def test_extract_returns_three_fields(doc_consecutive_refs):
    doc = Document(str(doc_consecutive_refs))
    style_map = build_style_map(doc)
    extractor = FieldExtractor(style_map)
    fields = extractor.extract(doc)
    assert len(fields) == 3


# ---------------------------------------------------------------------------
# Test 2: all 3 FieldInfo.is_superscript == True (inline vertAlign)
# ---------------------------------------------------------------------------

def test_extract_inline_superscript_detected(doc_consecutive_refs):
    doc = Document(str(doc_consecutive_refs))
    style_map = build_style_map(doc)
    extractor = FieldExtractor(style_map)
    fields = extractor.extract(doc)
    assert all(f.is_superscript for f in fields), (
        "All fields in doc_consecutive_refs should be superscript via inline vertAlign"
    )


# ---------------------------------------------------------------------------
# Test 3: display_number values are [1, 2, 3] in document order
# ---------------------------------------------------------------------------

def test_extract_display_numbers(doc_consecutive_refs):
    doc = Document(str(doc_consecutive_refs))
    style_map = build_style_map(doc)
    extractor = FieldExtractor(style_map)
    fields = extractor.extract(doc)
    assert [f.display_number for f in fields] == [1, 2, 3]


# ---------------------------------------------------------------------------
# Test 4: bookmark_name values are ["_Ref111", "_Ref222", "_Ref333"] in order
# ---------------------------------------------------------------------------

def test_extract_bookmark_names(doc_consecutive_refs):
    doc = Document(str(doc_consecutive_refs))
    style_map = build_style_map(doc)
    extractor = FieldExtractor(style_map)
    fields = extractor.extract(doc)
    assert [f.bookmark_name for f in fields] == ["_Ref111", "_Ref222", "_Ref333"]


# ---------------------------------------------------------------------------
# Test 5: doc_no_refs → extract() returns empty list
# ---------------------------------------------------------------------------

def test_no_refs_returns_empty(doc_no_refs):
    doc = Document(str(doc_no_refs))
    style_map = build_style_map(doc)
    extractor = FieldExtractor(style_map)
    fields = extractor.extract(doc)
    assert fields == []


# ---------------------------------------------------------------------------
# Test 6: doc_separated_refs → 4 FieldInfo objects (separator is grouper concern)
# ---------------------------------------------------------------------------

def test_separated_refs_returns_four_fields(doc_separated_refs):
    doc = Document(str(doc_separated_refs))
    style_map = build_style_map(doc)
    extractor = FieldExtractor(style_map)
    fields = extractor.extract(doc)
    assert len(fields) == 4, (
        "Extractor should return all 4 fields; grouping is a grouper concern"
    )


# ---------------------------------------------------------------------------
# Test 7: paragraph_index is 0 for all fields in single-paragraph documents
# ---------------------------------------------------------------------------

def test_paragraph_index_single_paragraph(doc_consecutive_refs):
    doc = Document(str(doc_consecutive_refs))
    style_map = build_style_map(doc)
    extractor = FieldExtractor(style_map)
    fields = extractor.extract(doc)
    assert all(f.paragraph_index == 0 for f in fields)


# ---------------------------------------------------------------------------
# Test 8: split instrText — field with instrText across two runs is one field
# ---------------------------------------------------------------------------

def test_split_instr_text_detected():
    """A field whose instrText is spread across two consecutive runs must be
    detected as a single FieldInfo with the correct bookmark_name."""
    doc = Document()
    para = doc.add_paragraph("")
    p_elem = para._p

    # Build a field with instrText split across two w:r elements
    def _superscript_run() -> etree._Element:
        r = etree.Element(f'{W}r')
        rPr = etree.SubElement(r, f'{W}rPr')
        va = etree.SubElement(rPr, f'{W}vertAlign')
        va.set(f'{W}val', 'superscript')
        return r

    # Begin run
    begin_r = _superscript_run()
    fc_begin = etree.SubElement(begin_r, f'{W}fldChar')
    fc_begin.set(f'{W}fldCharType', 'begin')
    p_elem.append(begin_r)

    # Instr run 1 (partial)
    instr_r1 = _superscript_run()
    it1 = etree.SubElement(instr_r1, f'{W}instrText')
    it1.text = ' REF _Ref'
    p_elem.append(instr_r1)

    # Instr run 2 (partial continuation)
    instr_r2 = _superscript_run()
    it2 = etree.SubElement(instr_r2, f'{W}instrText')
    it2.text = 'SplitTest \\r \\h '
    p_elem.append(instr_r2)

    # Separator run
    sep_r = _superscript_run()
    fc_sep = etree.SubElement(sep_r, f'{W}fldChar')
    fc_sep.set(f'{W}fldCharType', 'separate')
    p_elem.append(sep_r)

    # Result run
    result_r = _superscript_run()
    t_e = etree.SubElement(result_r, f'{W}t')
    t_e.text = '[99]'
    p_elem.append(result_r)

    # End run
    end_r = _superscript_run()
    fc_end = etree.SubElement(end_r, f'{W}fldChar')
    fc_end.set(f'{W}fldCharType', 'end')
    p_elem.append(end_r)

    # Run extractor — style_map is empty for this pure-inline test
    extractor = FieldExtractor({})
    fields = extractor.extract(doc)

    assert len(fields) == 1, "Split instrText field should be detected as one field"
    assert fields[0].bookmark_name == "_RefSplitTest"
    assert fields[0].display_number == 99


# ---------------------------------------------------------------------------
# Test 9: build_style_map returns a dict (may be empty for inline fixtures)
# ---------------------------------------------------------------------------

def test_build_style_map_returns_dict(doc_consecutive_refs):
    doc = Document(str(doc_consecutive_refs))
    result = build_style_map(doc)
    assert isinstance(result, dict), "build_style_map must return a dict"


# ---------------------------------------------------------------------------
# Test 10: style-inherited superscript via style_map lookup
# ---------------------------------------------------------------------------

def test_style_inherited_superscript():
    """A run with w:rStyle referencing a superscript character style returns
    is_superscript=True when that style is present in the style_map.

    Uses a programmatically constructed document so no real Word file is needed.
    """
    doc = Document()
    para = doc.add_paragraph("")
    p_elem = para._p

    STYLE_ID = "MySuperscriptStyle"

    def _make_run_with_rstyle_no_inline() -> etree._Element:
        """Run with rStyle reference but NO inline vertAlign."""
        r = etree.Element(f'{W}r')
        rPr = etree.SubElement(r, f'{W}rPr')
        rStyle = etree.SubElement(rPr, f'{W}rStyle')
        rStyle.set(f'{W}val', STYLE_ID)
        return r

    # Build a complete REF field using style-inherited superscript (no inline vertAlign)
    begin_r = _make_run_with_rstyle_no_inline()
    fc_begin = etree.SubElement(begin_r, f'{W}fldChar')
    fc_begin.set(f'{W}fldCharType', 'begin')
    p_elem.append(begin_r)

    instr_r = _make_run_with_rstyle_no_inline()
    it = etree.SubElement(instr_r, f'{W}instrText')
    it.text = ' REF _RefStyleTest \\r \\h '
    p_elem.append(instr_r)

    sep_r = _make_run_with_rstyle_no_inline()
    fc_sep = etree.SubElement(sep_r, f'{W}fldChar')
    fc_sep.set(f'{W}fldCharType', 'separate')
    p_elem.append(sep_r)

    result_r = _make_run_with_rstyle_no_inline()
    t_e = etree.SubElement(result_r, f'{W}t')
    t_e.text = '[7]'
    p_elem.append(result_r)

    end_r = _make_run_with_rstyle_no_inline()
    fc_end = etree.SubElement(end_r, f'{W}fldChar')
    fc_end.set(f'{W}fldCharType', 'end')
    p_elem.append(end_r)

    # style_map contains our style as superscript
    style_map = {STYLE_ID: True}
    extractor = FieldExtractor(style_map)
    fields = extractor.extract(doc)

    assert len(fields) == 1
    assert fields[0].is_superscript is True, (
        "is_superscript must be True when resolved via style_map lookup"
    )
    assert fields[0].bookmark_name == "_RefStyleTest"


# ---------------------------------------------------------------------------
# Integration test: requires real Word-generated fixture
# ---------------------------------------------------------------------------

@pytest.mark.skipif(
    not Path("tests/fixtures/style_based_refs.docx").exists(),
    reason="Requires manually created Word fixture — see tests/fixtures/README.md"
)
def test_detects_style_inherited_superscript_from_word_file():
    """CORE-01: fields inserted via Word's Insert > Cross-reference use FootnoteReference style."""
    doc = Document("tests/fixtures/style_based_refs.docx")
    style_map = build_style_map(doc)
    extractor = FieldExtractor(style_map)
    fields = extractor.extract(doc)
    assert len(fields) >= 2, "Expected at least 2 REF fields in style_based_refs.docx"
    assert all(f.is_superscript for f in fields), (
        "All REF fields should be superscript via FootnoteReference style"
    )
