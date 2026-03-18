"""Document load/save layer wrapping python-docx.

Uses python-docx for ZIP/namespace management and provides a thin wrapper
so the rest of the processor never opens files directly.

Callers access the lxml tree via paragraph._p after load().
"""
from pathlib import Path
from docx import Document


class DocxLoader:
    """Opens and saves docx files via python-docx.

    Uses python-docx for ZIP/namespace management.
    Callers access the lxml tree via paragraph._p after load().

    The save() method must NEVER be called with the original input path.
    It always writes to a distinct output path (CORE-08).
    """

    def load(self, docx_path: Path) -> Document:
        """Open a docx file and return the live Document object.

        Args:
            docx_path: Path to an existing .docx file.

        Returns:
            A python-docx Document with lxml access via paragraph._p.
        """
        return Document(str(docx_path))

    def save(self, doc: Document, output_path: Path) -> None:
        """Save document to a new path. Never call with the original input path.

        Creates parent directories if they don't exist.

        Args:
            doc:         The Document object to serialize.
            output_path: Destination path. Must differ from the original input.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(output_path))
