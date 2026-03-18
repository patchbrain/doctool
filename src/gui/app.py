"""PySide6 GUI for doc-tools — Superscript Merger.

Provides MainWindow (single-window application) and AnalyzeWorker (QThread
background worker for analyze()). The GUI imports ONLY from the public
processor API — never from processor submodules.
"""
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QListWidgetItem, QLabel, QPushButton, QFileDialog,
)
from PySide6.QtCore import Qt, QThread, Signal

from processor import analyze, apply_merges, MergeGroup  # noqa: F401 — MergeGroup re-exported


class AnalyzeWorker(QThread):
    """Background worker that runs analyze() on a QThread to keep UI responsive.

    Holds a path to the .docx file and emits either finished(doc, groups)
    or error(message) when complete.
    """

    finished = Signal(object, list)   # (Document, list[MergeGroup])
    error = Signal(str)

    def __init__(self, path: Path) -> None:
        super().__init__()
        self._path = path

    def run(self) -> None:
        try:
            doc, groups = analyze(self._path)
            self.finished.emit(doc, groups)
        except Exception as exc:
            self.error.emit(str(exc))


class MainWindow(QMainWindow):
    """Single-window application for selecting, previewing, and merging .docx files.

    Widget hierarchy:
        QMainWindow
        └── central_widget (QWidget)
            └── QVBoxLayout
                ├── file_row: QPushButton("Open File...") + QLabel(filename)
                ├── self._preview_list: QListWidget (stretch=1)
                └── action_row: QLabel(status) + QPushButton("Merge & Save")
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Doc Tools — Superscript Merger")
        self.setMinimumSize(600, 400)
        self.setAcceptDrops(True)

        # State
        self._doc = None
        self._groups: list = []
        self._current_path: Path | None = None
        self._worker: AnalyzeWorker | None = None
        self._merged: bool = False

        # --- Widgets ---
        self._open_btn = QPushButton("Open File...")
        self._file_label = QLabel("No file selected")
        self._preview_list = QListWidget()
        self._status_label = QLabel("Open a .docx file to begin.")
        self._merge_btn = QPushButton("Merge & Save")
        self._merge_btn.setEnabled(False)

        # --- Layout ---
        file_row = QWidget()
        file_row_layout = QHBoxLayout(file_row)
        file_row_layout.setContentsMargins(0, 0, 0, 0)
        file_row_layout.addWidget(self._open_btn)
        file_row_layout.addWidget(self._file_label, stretch=1)

        action_row = QWidget()
        action_layout = QHBoxLayout(action_row)
        action_layout.setContentsMargins(0, 0, 0, 0)
        action_layout.addWidget(self._status_label, stretch=1)
        action_layout.addWidget(self._merge_btn)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(file_row)
        layout.addWidget(self._preview_list, stretch=1)
        layout.addWidget(action_row)
        self.setCentralWidget(central)

        # --- Signals ---
        self._open_btn.clicked.connect(self._open_file_dialog)
        self._merge_btn.clicked.connect(self._run_merge)

    # ------------------------------------------------------------------
    # File selection
    # ------------------------------------------------------------------

    def _open_file_dialog(self) -> None:
        """Open a native file picker for .docx files."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Word Document",
            "",
            "Word Documents (*.docx);;All Files (*)",
        )
        if path:
            self._load_file(Path(path))

    # ------------------------------------------------------------------
    # Drag-and-drop
    # ------------------------------------------------------------------

    def dragEnterEvent(self, event) -> None:
        """Accept only a single .docx URL drop; ignore everything else."""
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if len(urls) == 1 and urls[0].toLocalFile().lower().endswith(".docx"):
                event.acceptProposedAction()
                return
        event.ignore()

    def dropEvent(self, event) -> None:
        """Handle a confirmed .docx drop: load the file."""
        self._load_file(Path(event.mimeData().urls()[0].toLocalFile()))

    # ------------------------------------------------------------------
    # Analysis
    # ------------------------------------------------------------------

    def _load_file(self, path: Path) -> None:
        """Start background analysis of the given .docx file.

        Holds self._worker reference to prevent GC crash mid-execution.
        """
        self._current_path = path
        self._merged = False
        self._file_label.setText(path.name)
        self._status("Analyzing...")
        self._merge_btn.setEnabled(False)
        self._preview_list.clear()
        self._worker = AnalyzeWorker(path)            # self._worker holds reference
        self._worker.finished.connect(self._on_analyze_done)
        self._worker.error.connect(self._on_analyze_error)
        self._worker.start()

    def _on_analyze_done(self, doc, groups: list) -> None:
        """Receive analysis results; populate preview list; enable merge if groups found."""
        self._doc = doc
        self._groups = groups
        self._populate_list(groups)
        n = len(groups)
        self._status(f"Found {n} merge group{'s' if n != 1 else ''}.")
        self._merge_btn.setEnabled(n > 0)

    def _on_analyze_error(self, msg: str) -> None:
        """Handle analysis failure: show error in status bar."""
        self._status(f"Error: {msg}")
        self._merge_btn.setEnabled(False)

    # ------------------------------------------------------------------
    # List population
    # ------------------------------------------------------------------

    def _populate_list(self, groups: list) -> None:
        """Clear and repopulate the preview list from groups.

        Disconnects itemChanged before populating to prevent spurious
        _on_item_changed calls during setCheckState().
        """
        try:
            self._preview_list.itemChanged.disconnect()
        except RuntimeError:
            pass  # not connected yet on first call
        self._preview_list.clear()
        for group in groups:
            text = f"{group.before} → {group.after}   ({group.paragraph_snippet})"
            item = QListWidgetItem(text)
            item.setFlags(
                Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable
            )
            item.setCheckState(
                Qt.CheckState.Checked if group.selected else Qt.CheckState.Unchecked
            )
            item.setData(Qt.ItemDataRole.UserRole, group)
            self._preview_list.addItem(item)
        self._preview_list.itemChanged.connect(self._on_item_changed)

    def _on_item_changed(self, item: QListWidgetItem) -> None:
        """Sync checkbox state back to group.selected."""
        group = item.data(Qt.ItemDataRole.UserRole)
        if group is not None:
            group.selected = (item.checkState() == Qt.CheckState.Checked)

    # ------------------------------------------------------------------
    # Merge & Save
    # ------------------------------------------------------------------

    def _run_merge(self) -> None:
        """Apply merges for selected groups and save to user-chosen output path."""
        if not self._doc or not self._groups or self._merged:
            return
        suggested = (
            self._current_path.parent
            / f"{self._current_path.stem}_merged{self._current_path.suffix}"
        )
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Merged Document",
            str(suggested),
            "Word Documents (*.docx)",
        )
        if not out_path:
            return
        try:
            apply_merges(self._doc, self._groups, Path(out_path))
            self._merged = True
            self._merge_btn.setEnabled(False)
            self._status(f"Saved: {out_path}")
        except Exception as exc:
            self._status(f"Save failed: {exc}")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _status(self, msg: str) -> None:
        """Update the status label text."""
        self._status_label.setText(msg)
