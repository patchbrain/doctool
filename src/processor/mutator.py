"""XML Mutator for safe REF field merge via fldChar triad preservation.

Implements the safe mutation strategy from RESEARCH.md Pattern 7:
  - Merges N adjacent REF fields into one by updating the result-zone text
    of field 1 and deleting all runs of fields 2 through N entirely.
  - Validates fldChar triad balance after each mutation before save.
  - Always adds explicit w:vertAlign w:val="superscript" to the new result
    run's w:rPr (CORE-07 guaranteed inline, not style-dependent).
"""
from __future__ import annotations

import copy
from lxml import etree

from .models import MergeGroup

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W = f'{{{WNS}}}'
NSMAP = {'w': WNS}


class Mutator:
    """Applies XML mutations to merge adjacent REF fields."""

    def apply_merge(self, group: MergeGroup, doc) -> None:
        """Merge all fields in group into a single REF field.

        Mutates the lxml tree in-place. After mutation, validates that the
        fldChar triad remains balanced (begin count == end count). Raises
        RuntimeError if the triad is unbalanced — caller should NOT save.

        Args:
            group: MergeGroup with fields to merge; group.after is the
                   formatted result string e.g. "[1-3]".
            doc: python-docx Document whose lxml tree will be mutated.
        """
        group_runs = [field.runs for field in group.fields]
        _apply_single_merge(group_runs, group.after)

        p_elem = doc.paragraphs[group.paragraph_index]._p
        balance = _validate_triad_balance(p_elem)
        if not balance:
            raise RuntimeError(
                f"fldChar triad imbalance after merging paragraph "
                f"{group.paragraph_index}. "
                "begin count != end count. Mutation aborted but document is "
                "in-memory — do not save."
            )


def _apply_single_merge(group_runs: list[list], formatted_text: str) -> None:
    """Mutate the lxml tree in-place to merge a group of REF fields.

    Implements RESEARCH.md Pattern 7 apply_merge() exactly.

    Args:
        group_runs: list of run-lists, one per field.
                    group_runs[0] = 5 runs of the first field (kept).
                    group_runs[1..N] = runs of fields to delete entirely.
        formatted_text: formatted merged string, e.g. "[1-3]".
    """
    first_field_runs = group_runs[0]

    # Step 1: Find separate_idx and end_idx in first_field_runs
    separate_idx = None
    end_idx = None
    for i, run in enumerate(first_field_runs):
        fld = run.find(f'{W}fldChar')
        if fld is not None:
            ftype = fld.get(f'{W}fldCharType')
            if ftype == 'separate':
                separate_idx = i
            elif ftype == 'end':
                end_idx = i

    if separate_idx is None or end_idx is None:
        raise RuntimeError(
            "Could not find separate or end fldChar in first field runs. "
            f"separate_idx={separate_idx}, end_idx={end_idx}"
        )

    # Step 2: Delete all existing result runs between separate and end
    result_runs = first_field_runs[separate_idx + 1:end_idx]
    original_rPr = None
    if result_runs:
        # Preserve rPr from the FIRST original result run (deepcopy before removal)
        original_rPr = result_runs[0].find(f'{W}rPr')
        if original_rPr is not None:
            original_rPr = copy.deepcopy(original_rPr)
        for run in result_runs:
            parent = run.getparent()
            if parent is not None:
                parent.remove(run)

    # Step 3: Insert one new result run with formatted text before end_run
    separate_run = first_field_runs[separate_idx]
    end_run = first_field_runs[end_idx]
    parent = separate_run.getparent()
    insert_pos = list(parent).index(end_run)

    new_run = etree.SubElement(parent, f'{W}r')
    parent.remove(new_run)       # detach from end (SubElement appends)
    parent.insert(insert_pos, new_run)  # re-insert before end_run

    # Step 3a: Attach deepcopy'd rPr from original result run
    if original_rPr is not None:
        new_run.append(original_rPr)

    # Step 3b: Ensure explicit w:vertAlign w:val="superscript" in rPr (CORE-07)
    # This guarantees superscript formatting is inline, not style-dependent.
    rPr_elem = new_run.find(f'{W}rPr')
    if rPr_elem is None:
        # Original result run had no rPr — create one
        rPr_elem = etree.SubElement(new_run, f'{W}rPr')
        # Move rPr to be the FIRST child of the run (before w:t)
        new_run.remove(rPr_elem)
        new_run.insert(0, rPr_elem)

    existing_vert = rPr_elem.find(f'{W}vertAlign')
    if existing_vert is None:
        # Add explicit superscript vertAlign to ensure CORE-07
        va = etree.SubElement(rPr_elem, f'{W}vertAlign')
        va.set(f'{W}val', 'superscript')

    # Step 4: Create the new w:t element with the formatted text
    new_t = etree.SubElement(new_run, f'{W}t')
    new_t.text = formatted_text

    # Step 5: Delete ALL runs of fields 2 through N entirely
    for field_runs in group_runs[1:]:
        for run in field_runs:
            run_parent = run.getparent()
            if run_parent is not None:
                run_parent.remove(run)


def _validate_triad_balance(p_elem) -> bool:
    """Return True if fldChar begin count == end count in the paragraph.

    A valid Word paragraph must have balanced begin/end fldChar elements.
    An unbalanced paragraph causes Word to render raw field codes.

    Args:
        p_elem: lxml _Element of the paragraph (w:p).

    Returns:
        True if balanced (begins == ends), False otherwise.
    """
    # p_elem is a CT_P which overrides xpath() to auto-inject OPC namespaces.
    # Do NOT pass the namespaces kwarg — it raises TypeError on CT elements.
    fld_chars = p_elem.xpath('.//w:fldChar')
    begins = sum(
        1 for fc in fld_chars
        if fc.get(f'{W}fldCharType') == 'begin'
    )
    ends = sum(
        1 for fc in fld_chars
        if fc.get(f'{W}fldCharType') == 'end'
    )
    return begins == ends
