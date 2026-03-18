"""Tests for DocxLoader load/save functionality."""
from pathlib import Path

WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


def test_load_returns_document(doc_consecutive_refs):
    """DocxLoader.load() returns a Document with at least one paragraph."""
    from processor.loader import DocxLoader

    doc = DocxLoader().load(doc_consecutive_refs)
    assert len(doc.paragraphs) >= 1


def test_load_exposes_lxml(doc_consecutive_refs):
    """Loaded document exposes lxml elements; fldChar XPath works on paragraph._p.

    python-docx CT_P.xpath() has the 'w' namespace pre-registered, so no
    explicit namespaces kwarg is needed.
    """
    from processor.loader import DocxLoader

    doc = DocxLoader().load(doc_consecutive_refs)
    para = doc.paragraphs[0]
    # python-docx CT_P.xpath() pre-registers standard OPC namespaces including 'w'
    fld_chars = para._p.xpath('.//w:fldChar')
    assert len(fld_chars) > 0, "Expected fldChar elements from consecutive REF fields"


def test_save_creates_file(doc_consecutive_refs, tmp_path):
    """DocxLoader.save() writes the file at the given output path."""
    from processor.loader import DocxLoader

    loader = DocxLoader()
    doc = loader.load(doc_consecutive_refs)
    out = tmp_path / "output.docx"
    loader.save(doc, out)
    assert out.exists()


def test_round_trip_paragraph_count(doc_consecutive_refs, tmp_path):
    """Load → save → reload preserves paragraph count."""
    from processor.loader import DocxLoader
    from docx import Document

    loader = DocxLoader()
    doc = loader.load(doc_consecutive_refs)
    original_count = len(doc.paragraphs)

    out = tmp_path / "round_trip.docx"
    loader.save(doc, out)

    reloaded = Document(str(out))
    assert len(reloaded.paragraphs) == original_count


def test_save_does_not_overwrite_original(doc_consecutive_refs, tmp_path):
    """Saving to a new path does not modify the original input file."""
    from processor.loader import DocxLoader

    original_size = doc_consecutive_refs.stat().st_size

    loader = DocxLoader()
    doc = loader.load(doc_consecutive_refs)
    out = tmp_path / "different_output.docx"
    loader.save(doc, out)

    assert doc_consecutive_refs.stat().st_size == original_size
