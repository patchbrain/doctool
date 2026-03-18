"""Field extractor for Word REF cross-reference fields.

Implements a state machine that walks paragraph XML and identifies all REF
cross-reference fields, resolving both inline and style-inherited superscript
status.

Public API:
    build_style_map(doc) -> dict[str, bool]
    FieldExtractor(style_map).extract(doc) -> list[FieldInfo]
"""
import re
from enum import Enum
from .models import FieldInfo

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NSMAP = {'w': WNS}
W = f'{{{WNS}}}'


class FieldState(Enum):
    """States for the REF field run-sequence state machine."""
    OUTSIDE = "outside"
    IN_INSTRUCTION = "in_instruction"
    IN_RESULT = "in_result"


def build_style_map(doc) -> dict[str, bool]:
    """Scan styles.xml and return {characterStyleId: is_superscript} for all
    character styles.

    Call once per document load and pass the result to FieldExtractor.__init__.
    If the document has no character styles with vertAlign, returns {}.

    Args:
        doc: A python-docx Document instance.

    Returns:
        A dict mapping styleId (str) to is_superscript (bool).
    """
    style_map: dict[str, bool] = {}
    styles_elem = doc.styles.element
    # python-docx CT_Styles overrides xpath() to inject namespaces automatically;
    # do NOT pass namespaces kwarg — it raises TypeError on CT elements.
    for style in styles_elem.xpath('.//w:style[@w:type="character"]'):
        style_id = style.get(f'{W}styleId')
        if style_id is None:
            continue
        vert_align = style.find(f'.//{W}rPr/{W}vertAlign')
        if vert_align is not None:
            val = vert_align.get(f'{W}val')
            style_map[style_id] = (val == 'superscript')
        else:
            style_map[style_id] = False
    return style_map


def _is_run_superscript(run_elem, style_map: dict) -> bool:
    """Return True if a run is superscript (inline or via character style).

    Priority:
      1. Inline w:vertAlign w:val="superscript" in w:rPr
      2. w:rStyle reference resolved through style_map
      3. False if rPr is absent or neither check matches.

    Args:
        run_elem: lxml _Element for a w:r run.
        style_map: dict from build_style_map().
    """
    rPr = run_elem.find(f'{W}rPr')
    if rPr is None:
        return False

    # 1. Inline vertAlign check
    vert_align = rPr.find(f'{W}vertAlign')
    if vert_align is not None:
        return vert_align.get(f'{W}val') == 'superscript'

    # 2. Character style fallback
    rStyle = rPr.find(f'{W}rStyle')
    if rStyle is not None:
        style_id = rStyle.get(f'{W}val')
        return style_map.get(style_id, False)

    return False


def _parse_display_number(result_runs: list) -> 'int | None':
    """Parse the display number from the result-zone runs of a REF field.

    Concatenates all w:t text from result_runs, then matches "[N]" pattern.

    Args:
        result_runs: list of lxml _Element in the result zone.

    Returns:
        The integer display number, or None if not parseable.
    """
    texts = []
    for run in result_runs:
        for t_elem in run.findall(f'{W}t'):
            if t_elem.text:
                texts.append(t_elem.text)
    full_text = ''.join(texts).strip()
    m = re.search(r'\[(\d+)\]', full_text)
    if m:
        return int(m.group(1))
    return None


def _parse_bookmark_from_instr(instr_text: str) -> 'str | None':
    """Extract the bookmark name from a REF field instruction string.

    Expects a string like ' REF _Ref123456789 \\r \\h '.

    Args:
        instr_text: Concatenated instrText content for the field.

    Returns:
        The bookmark name (e.g., '_Ref123456789'), or None if not a REF field.
    """
    m = re.search(r'REF\s+(\S+)', instr_text)
    if m:
        return m.group(1)
    return None


class FieldExtractor:
    """Extracts all REF cross-reference fields from a python-docx Document.

    Uses a depth-counting state machine over all w:r elements in each
    paragraph to locate field begin/instr/sep/result/end run sequences.
    Handles:
      - Split instrText across multiple consecutive runs
      - Inline w:vertAlign superscript detection
      - Style-inherited superscript via style_map
      - Non-REF fields (PAGE, NUMPAGES, etc.) silently skipped

    Usage:
        doc = Document("paper.docx")
        style_map = build_style_map(doc)
        extractor = FieldExtractor(style_map)
        fields = extractor.extract(doc)
    """

    def __init__(self, style_map: dict):
        """
        Args:
            style_map: Output of build_style_map(). Maps characterStyleId to
                       is_superscript bool.
        """
        self._style_map = style_map

    def extract(self, doc) -> list:
        """Iterate all paragraphs and extract FieldInfo objects in document order.

        Args:
            doc: A python-docx Document instance.

        Returns:
            list[FieldInfo] in document order (by paragraph_index, then field
            order within each paragraph).
        """
        result = []
        for para_idx, para in enumerate(doc.paragraphs):
            fields = self._extract_from_paragraph(para._p, para_idx)
            result.extend(fields)
        return result

    def _extract_from_paragraph(self, p_elem, para_idx: int) -> list:
        """Run the state machine over a single paragraph element.

        Uses .//w:r (descendant XPath) to catch runs nested inside w:ins and
        w:del wrappers.

        Args:
            p_elem: lxml _Element for the paragraph (w:p).
            para_idx: Zero-based index of this paragraph in doc.paragraphs.

        Returns:
            list[FieldInfo] for this paragraph in field order.
        """
        # python-docx CT_P overrides xpath() to inject namespaces automatically;
        # do NOT pass namespaces kwarg — it raises TypeError on CT elements.
        all_runs = p_elem.xpath('.//w:r')

        state = FieldState.OUTSIDE
        depth = 0
        current_runs: list = []
        paragraph_fields: list = []

        for run in all_runs:
            fld_char = run.find(f'{W}fldChar')
            if fld_char is not None:
                ftype = fld_char.get(f'{W}fldCharType')
                if ftype == 'begin':
                    depth += 1
                    if depth == 1:
                        state = FieldState.IN_INSTRUCTION
                        current_runs = [run]
                    else:
                        # Nested field — collect but do not reset state
                        current_runs.append(run)
                elif ftype == 'separate':
                    if depth == 1:
                        state = FieldState.IN_RESULT
                    current_runs.append(run)
                elif ftype == 'end':
                    current_runs.append(run)
                    depth -= 1
                    if depth == 0:
                        # Complete top-level field: process it
                        field_info = self._process_field_runs(current_runs, para_idx)
                        if field_info is not None:
                            paragraph_fields.append(field_info)
                        state = FieldState.OUTSIDE
                        current_runs = []
            elif state != FieldState.OUTSIDE:
                current_runs.append(run)
            # else: run outside any field — ignored at extraction level

        return paragraph_fields

    def _process_field_runs(self, runs: list, para_idx: int) -> 'FieldInfo | None':
        """Convert a collected run sequence into a FieldInfo, or return None.

        Filters out non-REF fields (PAGE, NUMPAGES, etc.) and fields whose
        result text does not match the [N] display pattern.

        Args:
            runs: All lxml _Element runs from begin through end (inclusive).
            para_idx: Zero-based paragraph index.

        Returns:
            FieldInfo if this is a valid REF field with a parseable display
            number; None otherwise.
        """
        # Locate the separator run index to split instruction vs result zones
        sep_idx = None
        begin_idx = 0  # begin is always first
        for i, run in enumerate(runs):
            fld_char = run.find(f'{W}fldChar')
            if fld_char is not None:
                if fld_char.get(f'{W}fldCharType') == 'separate':
                    sep_idx = i
                    break

        if sep_idx is None:
            # Field has no separate marker — skip (malformed or field with no
            # result, e.g. some PAGE fields only have begin+instr+end)
            return None

        # Instruction zone: runs[1 .. sep_idx-1] (exclusive of begin and sep)
        instr_runs = runs[1:sep_idx]
        # Result zone: runs[sep_idx+1 .. -1] (exclusive of sep and end)
        result_runs = runs[sep_idx + 1:-1]

        # Concatenate all instrText to form the full instruction string
        instr_parts = []
        for run in instr_runs:
            for it in run.findall(f'{W}instrText'):
                if it.text:
                    instr_parts.append(it.text)
        full_instr = ''.join(instr_parts)

        # Must match REF _Ref... pattern — reject non-REF fields
        if not re.search(r'^\s*REF\s+_Ref\w+', full_instr):
            return None

        bookmark_name = _parse_bookmark_from_instr(full_instr)
        if bookmark_name is None:
            return None

        display_number = _parse_display_number(result_runs)
        if display_number is None:
            return None

        # Determine superscript: check begin run first, then any result run
        is_superscript = _is_run_superscript(runs[begin_idx], self._style_map)
        if not is_superscript:
            for run in result_runs:
                if _is_run_superscript(run, self._style_map):
                    is_superscript = True
                    break

        return FieldInfo(
            bookmark_name=bookmark_name,
            display_number=display_number,
            is_superscript=is_superscript,
            runs=runs,
            paragraph_index=para_idx,
        )
