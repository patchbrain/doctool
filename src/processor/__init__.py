"""Public API for the doc-tools processor.

The GUI and downstream consumers import only from this module.
"""
from pathlib import Path
from docx import Document
from .models import MergeGroup  # noqa: F401 — re-exported for callers
from .loader import DocxLoader
from .extractor import FieldExtractor, build_style_map  # noqa: F401 — re-exported
from .formatter import Formatter, MIN_RUN_FOR_HYPHEN  # noqa: F401 — re-exported
from .grouper import Grouper  # noqa: F401 — re-exported
from .mutator import Mutator


def analyze(docx_path: Path) -> tuple:
    """Read docx, identify REF field superscript merge candidates. No mutation.

    Wires all processor layers in sequence:
        DocxLoader.load → build_style_map → FieldExtractor.extract
        → Grouper.group → return (doc, groups)

    Args:
        docx_path: Path to the .docx file to analyze.

    Returns:
        (Document, list[MergeGroup]) — the loaded document (live lxml tree)
        and all detected merge groups in document order.
    """
    loader = DocxLoader()
    doc = loader.load(docx_path)
    style_map = build_style_map(doc)
    extractor = FieldExtractor(style_map)
    fields = extractor.extract(doc)
    grouper = Grouper()
    groups = grouper.group(fields, doc)
    return doc, groups


def apply_merges(doc: Document, groups: list, output_path: Path) -> None:
    """Mutate XML for selected MergeGroups and save to output_path.

    For each group where group.selected is True, calls Mutator.apply_merge()
    to mutate the lxml tree in-place. Saves to output_path via DocxLoader.
    Never modifies the original source file — doc is already the in-memory tree
    loaded by analyze().

    Args:
        doc: python-docx Document returned by analyze().
        groups: list[MergeGroup] from analyze(); only selected groups are merged.
        output_path: Path to write the modified .docx file.
    """
    mutator = Mutator()
    for group in groups:
        if group.selected:
            mutator.apply_merge(group, doc)
    DocxLoader().save(doc, output_path)
