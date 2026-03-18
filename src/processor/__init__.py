"""Public API for the doc-tools processor.

The GUI and downstream consumers import only from this module.
Implementations are provided by Plans 02-04.
"""
from pathlib import Path
from docx import Document
from .models import MergeGroup  # noqa: F401 — re-exported for callers
from .extractor import FieldExtractor, build_style_map  # noqa: F401 — used by loader in Plan 04
from .formatter import Formatter, MIN_RUN_FOR_HYPHEN  # noqa: F401 — re-exported for callers
from .grouper import Grouper  # noqa: F401 — re-exported for callers


def analyze(docx_path: Path) -> tuple:
    """Read docx, identify REF field superscript merge candidates. No mutation.

    Returns:
        (Document, list[MergeGroup]) — the loaded document and all merge groups
        found in document order.

    Raises:
        NotImplementedError: until implemented in Plans 02-04.
    """
    raise NotImplementedError("Implemented in Plan 02-04")


def apply_merges(doc: Document, groups: list, output_path: Path) -> None:
    """Mutate XML for selected MergeGroups and save to output_path.

    Never modifies the original source file. Writes to output_path only.

    Raises:
        NotImplementedError: until implemented in Plan 04.
    """
    raise NotImplementedError("Implemented in Plan 04")
