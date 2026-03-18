"""Data contract types for the doc-tools processor.

These dataclasses are the central data transfer objects between all
processor layers (extractor, grouper, formatter, mutator) and the GUI.
"""
from dataclasses import dataclass, field as dc_field
from lxml import etree  # noqa: F401 — available for callers who need etree types


@dataclass
class FieldInfo:
    """Represents a single Word REF cross-reference field superscript.

    Captures everything needed to identify, display, and mutate a single
    REF field triad (begin/instr/sep/result/end runs) in a paragraph.
    """

    bookmark_name: str       # e.g. "_Ref123456789"
    display_number: int      # e.g. 1 (parsed from "[1]")
    is_superscript: bool     # True if run is superscript (direct or via style)
    runs: list               # list of lxml _Element for the 5 field runs
    paragraph_index: int     # index of paragraph in doc.paragraphs


@dataclass
class MergeGroup:
    """Represents a set of adjacent REF fields that are candidates for merging.

    Produced by the grouper and consumed by the formatter and mutator.
    The GUI uses paragraph_snippet and before/after for the preview panel.
    """

    paragraph_index: int
    paragraph_snippet: str       # ~40-char context snippet for GUI display
    fields: list                 # list[FieldInfo] in document order
    before: str                  # e.g. "[1][2][3]"
    after: str                   # e.g. "[1-3]" formatted per GB/T 7714
    selected: bool = True        # user can deselect in Phase 2 preview panel
