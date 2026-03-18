"""Tests for src/processor/mutator.py — Mutator class.

Covers CORE-06, CORE-07, CORE-08 requirements.

RED phase: all tests will fail until mutator.py and __init__.py are implemented.
"""
import hashlib
from pathlib import Path
from docx import Document
from processor import analyze, apply_merges
from processor.extractor import FieldExtractor, build_style_map
from processor.grouper import Grouper

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NSMAP = {'w': WNS}
W = f'{{{WNS}}}'


def test_merged_output_field_structure(doc_consecutive_refs, tmp_path):
    """CORE-06: merged output opens and re-extracts as single valid field.

    After apply_merges(), opening the output with python-docx and running
    FieldExtractor returns 0 MergeGroups — the merged field is a single valid
    REF field (not a merge candidate).
    """
    output = tmp_path / "merged.docx"
    doc, groups = analyze(doc_consecutive_refs)
    assert len(groups) == 1, f"Expected 1 merge group, got {len(groups)}"
    apply_merges(doc, groups, output)
    assert output.exists()

    # Round-trip: reload output and verify no more merge candidates
    doc2, groups2 = analyze(output)
    assert len(groups2) == 0, (
        f"Expected 0 merge groups after merging, got {len(groups2)}: "
        f"{[g.before + '->' + g.after for g in groups2]}"
    )


def test_superscript_preserved_on_merged_run(doc_consecutive_refs, tmp_path):
    """CORE-07: merged result run retains w:vertAlign w:val='superscript'.

    Inspect via lxml XPath on the output file — inline, not style-dependent.
    """
    output = tmp_path / "merged.docx"
    doc, groups = analyze(doc_consecutive_refs)
    apply_merges(doc, groups, output)

    # Reload and inspect paragraph XML
    doc2 = Document(str(output))
    # Find paragraphs that contain a fldChar
    found_superscript_on_result = False
    for para in doc2.paragraphs:
        p_elem = para._p
        runs = p_elem.xpath('.//w:r', namespaces=NSMAP)
        for run in runs:
            # Check if this run contains w:t (result run)
            t_elems = run.findall(f'{W}t')
            if not t_elems:
                continue
            text = ''.join(t.text or '' for t in t_elems)
            if '[1-3]' in text:
                # This is the merged result run — check for vertAlign=superscript
                rPr = run.find(f'{W}rPr')
                assert rPr is not None, "Merged result run has no w:rPr"
                vert_align = rPr.find(f'{W}vertAlign')
                assert vert_align is not None, (
                    "Merged result run w:rPr has no w:vertAlign element"
                )
                val = vert_align.get(f'{W}val')
                assert val == 'superscript', (
                    f"w:vertAlign val is '{val}', expected 'superscript'"
                )
                found_superscript_on_result = True

    assert found_superscript_on_result, (
        "No merged result run with '[1-3]' text found in output paragraphs"
    )


def test_result_text_is_formatted_string(doc_consecutive_refs, tmp_path):
    """CORE-07: merged result run text is '[1-3]', no stale '[2]' or '[3]' runs.

    After apply_merges(), the single result run contains exactly '[1-3]' and
    no other result runs with '[2]' or '[3]' text remain.
    """
    output = tmp_path / "merged.docx"
    doc, groups = analyze(doc_consecutive_refs)
    apply_merges(doc, groups, output)

    doc2 = Document(str(output))
    all_texts = []
    for para in doc2.paragraphs:
        p_elem = para._p
        for t in p_elem.xpath('.//w:t', namespaces=NSMAP):
            if t.text:
                all_texts.append(t.text)

    assert '[1-3]' in all_texts, f"Expected '[1-3]' in texts, got: {all_texts}"
    assert '[2]' not in all_texts, f"Stale '[2]' run found in output: {all_texts}"
    assert '[3]' not in all_texts, f"Stale '[3]' run found in output: {all_texts}"


def test_original_file_unchanged(doc_consecutive_refs, tmp_path):
    """CORE-08: input file MD5 is unchanged after apply_merges completes.

    apply_merges() must write only to output_path — never touch the source file.
    """
    original_hash = hashlib.md5(doc_consecutive_refs.read_bytes()).hexdigest()
    doc, groups = analyze(doc_consecutive_refs)
    apply_merges(doc, groups, tmp_path / "out.docx")
    assert hashlib.md5(doc_consecutive_refs.read_bytes()).hexdigest() == original_hash, (
        "Input file was modified by apply_merges()!"
    )


def test_fldchar_triad_balance_after_merge(doc_consecutive_refs, tmp_path):
    """After mutation, begin count == end count in the mutated paragraph.

    The fldChar triad must remain balanced after merging [1][2][3] -> [1-3].
    The merged paragraph should have exactly 1 begin and 1 end.
    """
    output = tmp_path / "merged.docx"
    doc, groups = analyze(doc_consecutive_refs)
    apply_merges(doc, groups, output)

    doc2 = Document(str(output))
    for para in doc2.paragraphs:
        p_elem = para._p
        fld_chars = p_elem.xpath('.//w:fldChar', namespaces=NSMAP)
        begins = sum(
            1 for fc in fld_chars
            if fc.get(f'{W}fldCharType') == 'begin'
        )
        ends = sum(
            1 for fc in fld_chars
            if fc.get(f'{W}fldCharType') == 'end'
        )
        assert begins == ends, (
            f"fldChar triad imbalance in paragraph: {begins} begins, {ends} ends"
        )


def test_mixed_group_merge(doc_mixed_refs, tmp_path):
    """apply_merges on [1][2][3][5][6] produces result text '[1-3,5,6]'."""
    output = tmp_path / "mixed_merged.docx"
    doc, groups = analyze(doc_mixed_refs)
    assert len(groups) == 1, f"Expected 1 merge group for mixed refs, got {len(groups)}"
    assert groups[0].after == "[1-3,5,6]", f"Expected '[1-3,5,6]', got '{groups[0].after}'"
    apply_merges(doc, groups, output)

    doc2 = Document(str(output))
    all_texts = []
    for para in doc2.paragraphs:
        p_elem = para._p
        for t in p_elem.xpath('.//w:t', namespaces=NSMAP):
            if t.text:
                all_texts.append(t.text)

    assert '[1-3,5,6]' in all_texts, (
        f"Expected '[1-3,5,6]' in output texts, got: {all_texts}"
    )


def test_deselected_group_skipped(doc_consecutive_refs, tmp_path):
    """MergeGroup.selected=False: no mutation, output has 3 original separate fields.

    When selected=False, apply_merges() must skip the group entirely.
    The output file should still have 3 separate REF fields, not merged.
    """
    output = tmp_path / "deselected.docx"
    doc, groups = analyze(doc_consecutive_refs)
    assert len(groups) == 1

    # Deselect the group
    groups[0].selected = False
    apply_merges(doc, groups, output)

    # Reload and verify: should still have 3 separate fields detectable as merge group
    doc2, groups2 = analyze(output)
    assert len(groups2) == 1, (
        f"Expected 1 merge group (fields not merged), got {len(groups2)}"
    )
    # The texts should be original — [1], [2], [3] still separate
    doc3 = Document(str(output))
    all_texts = []
    for para in doc3.paragraphs:
        p_elem = para._p
        for t in p_elem.xpath('.//w:t', namespaces=NSMAP):
            if t.text:
                all_texts.append(t.text)
    assert '[1]' in all_texts, f"Expected '[1]' text, got: {all_texts}"
    assert '[2]' in all_texts, f"Expected '[2]' text, got: {all_texts}"
    assert '[3]' in all_texts, f"Expected '[3]' text, got: {all_texts}"
    assert '[1-3]' not in all_texts, f"Did not expect '[1-3]', but found in: {all_texts}"
