"""End-to-end integration tests for the public analyze() / apply_merges() API.

These tests map directly to the ROADMAP Phase 1 Success Criteria (SC1-SC5),
verifying that the complete processor pipeline works end-to-end.

All tests import only from the public API (processor module), never from
internal modules directly.
"""
from pathlib import Path
import hashlib

from docx import Document

from processor import analyze, apply_merges

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


def test_sc1_consecutive_three(doc_consecutive_refs, tmp_path):
    """SC1: analyze on [1][2][3] returns 1 group with after='[1-3]'.

    ROADMAP Phase 1 Success Criteria 1.
    """
    doc, groups = analyze(doc_consecutive_refs)
    assert len(groups) == 1, f"Expected 1 group, got {len(groups)}"
    assert groups[0].after == "[1-3]", f"Expected '[1-3]', got '{groups[0].after}'"
    assert groups[0].before == "[1][2][3]", (
        f"Expected '[1][2][3]', got '{groups[0].before}'"
    )


def test_sc2_nonconsecutive(doc_nonconsecutive_refs, tmp_path):
    """SC2: analyze on [1][3][5] returns 1 group with after='[1,3,5]'.

    ROADMAP Phase 1 Success Criteria 2.
    """
    doc, groups = analyze(doc_nonconsecutive_refs)
    assert len(groups) == 1, f"Expected 1 group, got {len(groups)}"
    assert groups[0].after == "[1,3,5]", f"Expected '[1,3,5]', got '{groups[0].after}'"


def test_sc3_mixed(doc_mixed_refs, tmp_path):
    """SC3: analyze on [1][2][3][5][6] returns 1 group with after='[1-3,5,6]'.

    ROADMAP Phase 1 Success Criteria 3.
    """
    doc, groups = analyze(doc_mixed_refs)
    assert len(groups) == 1, f"Expected 1 group, got {len(groups)}"
    assert groups[0].after == "[1-3,5,6]", (
        f"Expected '[1-3,5,6]', got '{groups[0].after}'"
    )


def test_sc4_output_opens_and_reanalyzes(doc_consecutive_refs, tmp_path):
    """SC4: apply_merges output opens in python-docx and re-analyzes cleanly.

    ROADMAP Phase 1 Success Criteria 4:
    - Output file is a valid docx openable by python-docx.
    - Re-running analyze() on output returns [] (merged field is a single
      valid REF field, not a merge candidate).
    - The merged text '[1-3]' is present in the output.
    """
    output = tmp_path / "merged.docx"
    doc, groups = analyze(doc_consecutive_refs)
    apply_merges(doc, groups, output)
    assert output.exists(), "Output file was not created"

    # Round-trip: output must be openable and re-analyzable
    doc2, groups2 = analyze(output)
    # Merged field is now a single field, no further merge candidates
    assert len(groups2) == 0, (
        f"Expected 0 merge groups after merging, got {len(groups2)}: "
        f"{[g.before + '->' + g.after for g in groups2]}"
    )

    # Verify merged text is present in output
    d3 = Document(str(output))
    all_texts = [
        t.text
        for p in d3.paragraphs
        # CT_P auto-injects OPC namespaces — no namespaces kwarg
        for t in p._p.xpath('.//w:t')
        if t.text
    ]
    assert "[1-3]" in all_texts, (
        f"Expected '[1-3]' in output texts, got: {all_texts}"
    )


def test_sc5_original_unchanged(doc_consecutive_refs, tmp_path):
    """SC5: original input file is unchanged after apply_merges.

    ROADMAP Phase 1 Success Criteria 5:
    - apply_merges() writes only to output_path.
    - The original file at doc_consecutive_refs is never modified.
    """
    original_hash = hashlib.md5(doc_consecutive_refs.read_bytes()).hexdigest()
    doc, groups = analyze(doc_consecutive_refs)
    apply_merges(doc, groups, tmp_path / "out.docx")
    assert hashlib.md5(doc_consecutive_refs.read_bytes()).hexdigest() == original_hash, (
        "Input file was modified by apply_merges()!"
    )


def test_no_refs(doc_no_refs, tmp_path):
    """analyze on a doc with no REF fields returns (doc, []).

    Additional coverage: verifies no false positives on plain text docs.
    """
    doc, groups = analyze(doc_no_refs)
    assert groups == [], f"Expected empty group list, got: {groups}"


def test_separated_refs_two_groups(doc_separated_refs, tmp_path):
    """analyze on [1][2] text [3][4] returns 2 MergeGroups with correct values.

    Additional coverage: verifies structural adjacency correctly splits groups
    when a non-whitespace plain-text run separates the fields.
    """
    doc, groups = analyze(doc_separated_refs)
    assert len(groups) == 2, f"Expected 2 groups, got {len(groups)}"
    assert groups[0].before == "[1][2]", (
        f"Group 0 before: expected '[1][2]', got '{groups[0].before}'"
    )
    assert groups[0].after == "[1,2]", (
        f"Group 0 after: expected '[1,2]', got '{groups[0].after}'"
    )
    assert groups[1].before == "[3][4]", (
        f"Group 1 before: expected '[3][4]', got '{groups[1].before}'"
    )
    assert groups[1].after == "[3,4]", (
        f"Group 1 after: expected '[3,4]', got '{groups[1].after}'"
    )
