"""Shared pytest fixtures providing programmatic docx builders.

All fixtures build documents programmatically using python-docx + lxml,
avoiding dependency on real Word-generated .docx files for unit tests.

WNS constant is exported so test files can use it directly.
"""
import pytest
from pathlib import Path
from docx import Document
from lxml import etree

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W = f'{{{WNS}}}'


def make_ref_field_runs(bookmark: str, display: str) -> list:
    """Create the 5 lxml run elements representing a single REF field.

    Returns [begin_run, instr_run, sep_run, result_run, end_run].
    Each run has w:rPr with w:vertAlign w:val="superscript".

    Args:
        bookmark: The REF bookmark name, e.g. "_Ref123456789"
        display:  The display text, e.g. "[1]"
    """
    def _make_run_with_superscript() -> etree._Element:
        run = etree.Element(f'{W}r')
        rPr = etree.SubElement(run, f'{W}rPr')
        vertAlign = etree.SubElement(rPr, f'{W}vertAlign')
        vertAlign.set(f'{W}val', 'superscript')
        return run

    # Run 1: field BEGIN
    begin_run = _make_run_with_superscript()
    fld_begin = etree.SubElement(begin_run, f'{W}fldChar')
    fld_begin.set(f'{W}fldCharType', 'begin')

    # Run 2: field INSTRUCTION
    instr_run = _make_run_with_superscript()
    instr_text = etree.SubElement(instr_run, f'{W}instrText')
    instr_text.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    instr_text.text = f' REF {bookmark} \\r \\h '

    # Run 3: field SEPARATOR
    sep_run = _make_run_with_superscript()
    fld_sep = etree.SubElement(sep_run, f'{W}fldChar')
    fld_sep.set(f'{W}fldCharType', 'separate')

    # Run 4: field RESULT (display text)
    result_run = _make_run_with_superscript()
    t_elem = etree.SubElement(result_run, f'{W}t')
    t_elem.text = display

    # Run 5: field END
    end_run = _make_run_with_superscript()
    fld_end = etree.SubElement(end_run, f'{W}fldChar')
    fld_end.set(f'{W}fldCharType', 'end')

    return [begin_run, instr_run, sep_run, result_run, end_run]


def _append_ref_runs(p_elem: etree._Element, bookmark: str, display: str) -> None:
    """Append all 5 runs of a REF field to a paragraph lxml element."""
    for run in make_ref_field_runs(bookmark, display):
        p_elem.append(run)


def _make_plain_text_run(text: str) -> etree._Element:
    """Create a plain (non-superscript) run with text content."""
    run = etree.Element(f'{W}r')
    t_elem = etree.SubElement(run, f'{W}t')
    t_elem.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    t_elem.text = text
    return run


@pytest.fixture
def doc_consecutive_refs(tmp_path: Path) -> Path:
    """Document with one paragraph containing [1][2][3] consecutive REF superscripts.

    Saves to tmp_path/consecutive.docx and returns the path.
    """
    doc = Document()
    para = doc.add_paragraph("Some text ")
    p_elem = para._p

    _append_ref_runs(p_elem, '_Ref111', '[1]')
    _append_ref_runs(p_elem, '_Ref222', '[2]')
    _append_ref_runs(p_elem, '_Ref333', '[3]')

    out = tmp_path / "consecutive.docx"
    doc.save(str(out))
    return out


@pytest.fixture
def doc_nonconsecutive_refs(tmp_path: Path) -> Path:
    """Document with [1][3][5] non-consecutive REF superscripts.

    Saves to tmp_path/nonconsecutive.docx and returns the path.
    """
    doc = Document()
    para = doc.add_paragraph("Some text ")
    p_elem = para._p

    _append_ref_runs(p_elem, '_Ref111', '[1]')
    _append_ref_runs(p_elem, '_Ref333', '[3]')
    _append_ref_runs(p_elem, '_Ref555', '[5]')

    out = tmp_path / "nonconsecutive.docx"
    doc.save(str(out))
    return out


@pytest.fixture
def doc_mixed_refs(tmp_path: Path) -> Path:
    """Document with [1][2][3][5][6] mixed REF superscripts.

    Saves to tmp_path/mixed.docx and returns the path.
    """
    doc = Document()
    para = doc.add_paragraph("Some text ")
    p_elem = para._p

    _append_ref_runs(p_elem, '_Ref111', '[1]')
    _append_ref_runs(p_elem, '_Ref222', '[2]')
    _append_ref_runs(p_elem, '_Ref333', '[3]')
    _append_ref_runs(p_elem, '_Ref555', '[5]')
    _append_ref_runs(p_elem, '_Ref666', '[6]')

    out = tmp_path / "mixed.docx"
    doc.save(str(out))
    return out


@pytest.fixture
def doc_separated_refs(tmp_path: Path) -> Path:
    """Document with [1][2] then ", text here, " then [3][4] — two separate groups.

    The non-whitespace, non-superscript text run between the two pairs breaks
    structural adjacency so they form two distinct merge groups.

    Saves to tmp_path/separated.docx and returns the path.
    """
    doc = Document()
    para = doc.add_paragraph("")
    p_elem = para._p

    _append_ref_runs(p_elem, '_Ref111', '[1]')
    _append_ref_runs(p_elem, '_Ref222', '[2]')

    # Plain text separator — breaks adjacency
    sep_run = _make_plain_text_run(", text here, ")
    p_elem.append(sep_run)

    _append_ref_runs(p_elem, '_Ref333', '[3]')
    _append_ref_runs(p_elem, '_Ref444', '[4]')

    out = tmp_path / "separated.docx"
    doc.save(str(out))
    return out


@pytest.fixture
def doc_no_refs(tmp_path: Path) -> Path:
    """Document with a single plain text paragraph and no REF fields.

    Saves to tmp_path/no_refs.docx and returns the path.
    """
    doc = Document()
    doc.add_paragraph("No references here.")

    out = tmp_path / "no_refs.docx"
    doc.save(str(out))
    return out
