"""Structural adjacency grouper for Word REF cross-reference fields.

Walks FieldInfo objects in document order, detects structural adjacency
(same paragraph, no visible text between field boundary runs), and produces
MergeGroup objects for the GUI preview and Mutator.

Public API:
    Grouper  -- class with group(fields, doc) -> list[MergeGroup]

Internal helper:
    _runs_between_are_empty(end_run, begin_run, p_elem) -> bool
"""
from __future__ import annotations
from .models import FieldInfo, MergeGroup
from .formatter import Formatter

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W = f'{{{WNS}}}'
# Note: do NOT use NSMAP with python-docx CT elements (CT_P).
# CT_P.xpath() auto-injects namespaces; passing namespaces kwarg raises TypeError.


def _runs_between_are_empty(end_run, begin_run, p_elem) -> bool:
    """Return True if no non-whitespace text exists between two field boundary runs.

    Used to determine structural adjacency: two fields are adjacent if they
    share the same paragraph AND there is no visible text between the end run
    of the first field and the begin run of the second field.

    Uses .//w:r (descendant XPath) to catch runs nested in w:ins/w:del wrappers.
    Uses CT_P-compatible xpath() call WITHOUT namespaces kwarg.

    Args:
        end_run:   The last run (end fldChar) of the first field.
        begin_run: The first run (begin fldChar) of the second field.
        p_elem:    The paragraph lxml element (python-docx CT_P) containing both.

    Returns:
        True if the slice between end_run and begin_run contains no run with
        non-whitespace w:t text; False otherwise (visible text found) or if
        either run is not found in the paragraph.
    """
    # CT_P overrides xpath() to inject OPC namespaces — no namespaces kwarg needed
    all_runs = p_elem.xpath('.//w:r')

    try:
        end_idx = all_runs.index(end_run)
        begin_idx = all_runs.index(begin_run)
    except ValueError:
        # One or both runs not found in this paragraph — not adjacent
        return False

    between = all_runs[end_idx + 1:begin_idx]
    for run in between:
        t_elem = run.find(f'{W}t')
        if t_elem is not None and (t_elem.text or '').strip():
            return False  # visible non-whitespace text found — not adjacent
    return True


class Grouper:
    """Detects structurally adjacent REF fields and forms MergeGroup objects.

    Two FieldInfo objects are "adjacent" if:
      1. They share the same paragraph_index
      2. No non-whitespace, non-field-delimiter run exists between the end run
         of the first field and the begin run of the second field

    Only groups of 2+ fields become MergeGroup instances. Single isolated
    fields are not merge candidates.

    Usage:
        doc = Document("paper.docx")
        style_map = build_style_map(doc)
        fields = FieldExtractor(style_map).extract(doc)
        groups = Grouper().group(fields, doc)
    """

    def __init__(self):
        self._formatter = Formatter()

    def group(self, fields: list, doc) -> list:
        """Walk fields in document order and produce MergeGroup list.

        Args:
            fields: list[FieldInfo] in document order (from FieldExtractor.extract).
            doc:    The python-docx Document instance.

        Returns:
            list[MergeGroup] — only groups of 2+ adjacent fields.
        """
        if not fields:
            return []

        groups: list = []
        accumulated: list = [fields[0]]

        for i in range(1, len(fields)):
            prev = accumulated[-1]
            curr = fields[i]
            if self._are_adjacent(prev, curr, doc):
                accumulated.append(curr)
            else:
                self._flush(accumulated, doc, groups)
                accumulated = [curr]

        # Flush the final accumulated group
        self._flush(accumulated, doc, groups)
        return groups

    def _flush(self, accumulated: list, doc, groups: list) -> None:
        """Flush an accumulated group as a MergeGroup if it has 2+ fields.

        Args:
            accumulated: List of adjacent FieldInfo objects.
            doc:         The python-docx Document instance (for snippet).
            groups:      Output list to append MergeGroup to (mutated in place).
        """
        if len(accumulated) < 2:
            return  # Single-field groups are not merge candidates

        para_idx = accumulated[0].paragraph_index
        before = "".join(f"[{f.display_number}]" for f in accumulated)
        numbers = sorted(f.display_number for f in accumulated)
        after = self._formatter.format_group(numbers)
        snippet = self._get_snippet(doc, para_idx)

        groups.append(MergeGroup(
            paragraph_index=para_idx,
            paragraph_snippet=snippet,
            fields=list(accumulated),
            before=before,
            after=after,
            selected=True,
        ))

    def _get_snippet(self, doc, para_idx: int) -> str:
        """Return up to 40 characters of paragraph text for GUI preview.

        Args:
            doc:      The python-docx Document instance.
            para_idx: Zero-based paragraph index.

        Returns:
            Up to 40 characters of paragraph text (may be empty string).
        """
        try:
            return doc.paragraphs[para_idx].text[:40]
        except (IndexError, AttributeError):
            return ""

    def _are_adjacent(self, field_a: FieldInfo, field_b: FieldInfo, doc) -> bool:
        """Return True if field_a and field_b are structurally adjacent.

        Two fields are adjacent if they share the same paragraph_index AND
        there is no visible text between field_a's end run and field_b's begin run.

        Args:
            field_a: The earlier FieldInfo.
            field_b: The later FieldInfo.
            doc:     The python-docx Document instance.

        Returns:
            True if adjacent, False otherwise.
        """
        if field_a.paragraph_index != field_b.paragraph_index:
            return False
        p_elem = doc.paragraphs[field_a.paragraph_index]._p
        return _runs_between_are_empty(field_a.runs[-1], field_b.runs[0], p_elem)
