# Phase 2: PySide6 GUI - Research

**Researched:** 2026-03-18
**Domain:** PySide6 desktop GUI wrapping an existing Python processor API
**Confidence:** HIGH — PySide6 widget patterns are stable and thoroughly documented; version numbers verified against live PyPI

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| GUI-01 | User can select a docx file via file dialog or drag-and-drop | QFileDialog.getOpenFileName (primary), dragEnterEvent + dropEvent (secondary). Both patterns covered in Standard Stack and Code Examples. |
| GUI-02 | After loading, display a list of detected merge groups showing before and after for each group | QListWidget with QListWidgetItem + Qt.ItemFlag.ItemIsUserCheckable. Each item shows `group.before → group.after` and `group.paragraph_snippet`. Covered in Architecture Patterns. |
| GUI-03 | User can check or uncheck individual merge groups | QListWidgetItem.setCheckState / checkState(). itemChanged signal syncs back to group.selected. Covered in Code Examples. |
| GUI-04 | After clicking merge action, new file saved and output path shown | apply_merges() called with filtered groups, QFileDialog.getSaveFileName for output path, QLabel status update. Covered in Architecture Patterns and Code Examples. |
</phase_requirements>

---

## Summary

Phase 2 builds a minimal PySide6 desktop application that wraps the Phase 1 public API (`analyze()` / `apply_merges()`). The GUI has three responsibilities: file selection, merge group preview with per-group checkboxes, and save action with output path feedback. This is a simple, single-window application — the right answer is the minimal widget hierarchy that satisfies all four requirements with no over-engineering.

The critical implementation choices are: (1) run `analyze()` in a `QThread` worker to avoid freezing the UI on large documents; (2) use `QListWidget` with `QListWidgetItem` and `Qt.ItemFlag.ItemIsUserCheckable` for the preview list — it is simpler and sufficient for a flat list compared to `QTreeWidget` or a custom `QStandardItemModel`; (3) auto-suggest the output path as `{stem}_merged.docx` and let the user change it via `QFileDialog.getSaveFileName`.

The GUI **never imports from lxml or any processor submodule** — it only imports `analyze`, `apply_merges`, and `MergeGroup` from `processor` (the public `__init__.py`). This boundary was established in Phase 1 and must be maintained.

**Primary recommendation:** One `gui.py` module in `src/gui/`, one `main.py` entry point at the project root (or `src/__main__.py`). Total new Python files: 2–3. Keep it flat — this is a single-purpose tool.

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| PySide6 | 6.10.2 | Qt6 Python bindings — all widgets, signals, threading | Official Qt binding (The Qt Company), LGPL license, native look on macOS 12+ and Windows 10+. Preferred over PyQt6 (GPL) for distribution. |
| PySide6.QtWidgets | (included) | QApplication, QMainWindow, QFileDialog, QListWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout | Core widget set for this application |
| PySide6.QtCore | (included) | QThread, QObject, Signal, Qt.ItemFlag, Qt.CheckState | Threading and item model constants |
| PySide6.QtGui | (included) | QDragEnterEvent, QDropEvent, QIcon | Drag-and-drop event types |

### Supporting (Dev/Test only)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest-qt | 4.5.0 | QApplication lifecycle management in pytest; `qtbot` fixture for widget interaction | Required for any test that instantiates a Qt widget. Handles QApplication singleton and event-loop teardown correctly. |
| pytest | 8.3.5 | Test runner (already installed) | Existing infrastructure — no change needed |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| QListWidget + QListWidgetItem | QTreeWidget | QTreeWidget has parent/child rows; useful only if groups need hierarchy. Flat list = QListWidget wins on simplicity. |
| QListWidget + QListWidgetItem | QListView + QStandardItemModel | More flexible MVC approach; correct for large or dynamic datasets. For a list that is fully rebuilt on each file load, QListWidget's direct item API is simpler. Use QStandardItemModel only if the list needs filtering or sorting beyond what QListWidget provides natively. |
| QThread subclass | QRunnable + QThreadPool | QRunnable is lighter weight but has no built-in signal/slot; requires a QObject helper for result delivery. QThread subclass is cleaner when you need a finished signal with return data. |
| QThread subclass | concurrent.futures.ThreadPoolExecutor | Works but bypasses Qt's event loop — cross-thread GUI updates require `QMetaObject.invokeMethod` or posting custom events rather than direct signal emission. QThread stays within Qt's threading model. |

**Installation:**
```bash
uv add "PySide6==6.10.2"
uv add --dev "pytest-qt==4.5.0"
```

**Version verification (confirmed 2026-03-18 against PyPI):**
- `PySide6`: 6.10.2 is current latest
- `pytest-qt`: 4.5.0 is current latest
- `pytest`: 8.3.5 already installed

---

## Architecture Patterns

### Recommended Project Structure

The processor already lives at `src/processor/`. The GUI adds one subdirectory and one entry point:

```
doc-tools/
├── main.py                  # Entry point: python main.py to launch
├── src/
│   ├── processor/           # Phase 1 — unchanged
│   │   ├── __init__.py      # analyze(), apply_merges(), MergeGroup (public API)
│   │   ├── models.py
│   │   └── ...
│   └── gui/
│       ├── __init__.py      # empty or re-exports MainWindow
│       └── app.py           # MainWindow class + AnalyzeWorker class
├── tests/
│   ├── conftest.py          # existing processor fixtures (add qt_app fixture here)
│   ├── test_gui.py          # new: pytest-qt tests for GUI logic
│   └── ...existing tests...
└── pyproject.toml
```

**Why `src/gui/app.py` not `src/gui.py`:** Keeps the door open for splitting into multiple files (e.g., a separate `worker.py`) without changing imports. For a tool this simple, both are acceptable — a single `app.py` is preferred.

**Entry point:** `main.py` at the project root:
```python
# main.py
import sys
from PySide6.QtWidgets import QApplication
from gui.app import MainWindow

def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
```

Run with: `python main.py` or `uv run python main.py`

**`pythonpath` in `pyproject.toml`:** Already set to `["src"]` for pytest. `main.py` at root needs the same — either run from the root with `PYTHONPATH=src python main.py`, or add a `[project.scripts]` entry, or set `sys.path` in `main.py`. The simplest approach: `main.py` does `sys.path.insert(0, str(Path(__file__).parent / "src"))` before importing `gui`.

### Pattern 1: MainWindow Widget Hierarchy

The minimum viable hierarchy for this tool:

```
QMainWindow
└── central_widget (QWidget)
    └── QVBoxLayout (main_layout)
        ├── file_row (QWidget + QHBoxLayout)
        │   ├── QPushButton("Open File...")
        │   ├── QLabel(current file path)
        │   └── (drag-and-drop target — set on central_widget)
        ├── QListWidget (preview_list) — grows to fill space
        └── action_row (QWidget + QHBoxLayout)
            ├── QLabel(status_label) — stretches left
            └── QPushButton("Merge & Save")
```

This is 3 rows in a vertical layout: file selection at top, list in middle (stretch factor 1), action bar at bottom. No need for QDockWidget, QSplitter, QTabWidget, QToolBar, or QMenuBar — all would be over-engineering for a single-purpose tool.

### Pattern 2: QListWidget Checkbox Items

Build the preview list by clearing and repopulating on each file load:

```python
# Source: Qt6 documentation — QListWidgetItem flags
from PySide6.QtWidgets import QListWidget, QListWidgetItem
from PySide6.QtCore import Qt

def populate_list(self, groups: list) -> None:
    self.preview_list.clear()
    for group in groups:
        label = f"{group.paragraph_snippet}  |  {group.before} → {group.after}"
        item = QListWidgetItem(label)
        item.setFlags(
            Qt.ItemFlag.ItemIsEnabled
            | Qt.ItemFlag.ItemIsUserCheckable
        )
        item.setCheckState(
            Qt.CheckState.Checked if group.selected else Qt.CheckState.Unchecked
        )
        # Store reference to MergeGroup for sync-back
        item.setData(Qt.ItemDataRole.UserRole, group)
        self.preview_list.addItem(item)

    # Connect itemChanged to sync checkbox state back to group.selected
    self.preview_list.itemChanged.connect(self._on_item_changed)
```

Sync checkbox state back to `group.selected`:
```python
def _on_item_changed(self, item: QListWidgetItem) -> None:
    group = item.data(Qt.ItemDataRole.UserRole)
    if group is not None:
        group.selected = (item.checkState() == Qt.CheckState.Checked)
```

**Key detail:** `itemChanged` fires during `populate_list` (while setting check states). Disconnect the signal before populating and reconnect after, or guard with a flag, to avoid spurious sync calls:
```python
try:
    self.preview_list.itemChanged.disconnect()
except RuntimeError:
    pass  # not connected yet
# ... populate ...
self.preview_list.itemChanged.connect(self._on_item_changed)
```

### Pattern 3: QThread Background Worker for analyze()

Run `analyze()` in a worker thread to keep the UI responsive. The pattern: subclass `QThread`, emit a signal with results, connect to a slot on the main window.

```python
# Source: Qt6 threading documentation — QThread subclass pattern
from PySide6.QtCore import QThread, Signal
from pathlib import Path
from processor import analyze

class AnalyzeWorker(QThread):
    finished = Signal(object, list)   # (doc, groups)
    error = Signal(str)               # error message string

    def __init__(self, docx_path: Path):
        super().__init__()
        self._path = docx_path

    def run(self) -> None:
        try:
            doc, groups = analyze(self._path)
            self.finished.emit(doc, groups)
        except Exception as exc:
            self.error.emit(str(exc))
```

Wire in MainWindow:
```python
def _load_file(self, path: Path) -> None:
    self._status("Analyzing...")
    self._merge_button.setEnabled(False)
    self._worker = AnalyzeWorker(path)
    self._worker.finished.connect(self._on_analyze_done)
    self._worker.error.connect(self._on_analyze_error)
    self._worker.start()

def _on_analyze_done(self, doc, groups: list) -> None:
    self._doc = doc
    self._groups = groups
    self.populate_list(groups)
    count = len(groups)
    self._status(f"Found {count} merge group{'s' if count != 1 else ''}.")
    self._merge_button.setEnabled(count > 0)

def _on_analyze_error(self, msg: str) -> None:
    self._status(f"Error: {msg}")
    self._merge_button.setEnabled(False)
```

**Hold a reference to the worker** (`self._worker = ...`) — if the local variable goes out of scope, Python may garbage-collect the QThread before it finishes, causing a segfault.

### Pattern 4: File Selection — QFileDialog vs Drag-and-Drop

**Requirement GUI-01 mandates both.** Implement dialog first; drag-and-drop is additive.

```python
# File dialog (primary — always implement)
from PySide6.QtWidgets import QFileDialog

def _open_file_dialog(self) -> None:
    path, _ = QFileDialog.getOpenFileName(
        self,
        "Select Word Document",
        "",                    # start in last dir or empty for OS default
        "Word Documents (*.docx);;All Files (*)"
    )
    if path:
        self._load_file(Path(path))
```

```python
# Drag-and-drop (secondary — enable on central widget)
def dragEnterEvent(self, event) -> None:
    if event.mimeData().hasUrls():
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].toLocalFile().endswith(".docx"):
            event.acceptProposedAction()
        else:
            event.ignore()
    else:
        event.ignore()

def dropEvent(self, event) -> None:
    path = event.mimeData().urls()[0].toLocalFile()
    self._load_file(Path(path))
```

Enable drop on the window: `self.setAcceptDrops(True)` in `__init__`.

### Pattern 5: Output Path and Save

Auto-suggest `_merged` suffix; let user confirm or change via getSaveFileName:

```python
from PySide6.QtWidgets import QFileDialog
from pathlib import Path

def _run_merge(self) -> None:
    if not self._doc or not self._groups:
        return
    # Auto-suggest output path
    src = self._current_path
    suggested = src.parent / f"{src.stem}_merged{src.suffix}"

    out_path, _ = QFileDialog.getSaveFileName(
        self,
        "Save Merged Document",
        str(suggested),
        "Word Documents (*.docx)"
    )
    if not out_path:
        return  # user cancelled

    try:
        apply_merges(self._doc, self._groups, Path(out_path))
        self._status(f"Saved: {out_path}")
    except Exception as exc:
        self._status(f"Save failed: {exc}")
```

**Note:** `apply_merges()` mutates `self._doc` in place. After saving, the in-memory document is already in its mutated state. If the user loads a new file, replace `self._doc` entirely — do not reuse the mutated document.

### Anti-Patterns to Avoid

- **Running analyze() on the main thread:** Large docx files (even 5–10 MB) can take 1–3 seconds. On the main thread this freezes the window. Always use a QThread worker.
- **Storing lxml elements in QListWidgetItem data:** `MergeGroup.fields` contains lxml `_Element` objects. These are C-level objects that do not play well with Qt's ownership model. Store the `MergeGroup` Python dataclass (not individual fields) in `UserRole`. The GUI never needs field internals.
- **Importing from processor submodules in gui.py:** Only `from processor import analyze, apply_merges, MergeGroup`. Never `from processor.mutator import ...` or `from processor.extractor import ...`. The boundary must stay clean.
- **Re-analyzing after merge:** After `apply_merges()` runs, the in-memory doc has already been mutated. Calling `analyze()` on the mutated doc returns 0 groups (correct behavior — SC4 from Phase 1). Do not attempt to re-display groups from a post-merge doc.
- **Using QDialog for the whole application:** QMainWindow provides the correct resize-to-content behavior and platform-native window chrome. QDialog is for transient secondary windows.
- **Not holding a reference to QThread:** Worker assigned to a local variable gets garbage-collected mid-execution, causing crashes.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| File filter for docx in picker | Custom filename validation | QFileDialog filter string `"Word Documents (*.docx)"` | OS-native dialog handles filtering, recent directories, and bookmarks |
| Checkbox list | Manual paint delegate or QCheckBox inside each row | QListWidgetItem with `ItemIsUserCheckable` | Built-in; handles keyboard navigation, screen readers, theme |
| Background thread result delivery | Thread-safe queue polled by a QTimer | QThread + Signal | Qt's signal/slot mechanism is thread-safe across thread boundaries by default |
| Output filename suggestion | File picker pre-population from scratch | `QFileDialog.getSaveFileName` with `dir=str(suggested_path)` | Standard OS save dialog with pre-filled name |
| Error display | Custom error overlay widget | `QLabel` status line or `QMessageBox.warning()` | `QLabel` is sufficient for inline status; `QMessageBox` for modal errors |

**Key insight:** This is a 4-requirement single-window tool. Every standard Qt widget pattern applies directly — there is no need for a custom model, custom delegate, or custom painter for any of the four requirements.

---

## Common Pitfalls

### Pitfall 1: QThread Garbage Collection Crash

**What goes wrong:** Worker thread crashes mid-execution with a C++ segfault (no Python traceback).
**Why it happens:** `self._worker = AnalyzeWorker(path)` looks correct, but if the slot holding the reference is triggered again (new file load) before the old thread finishes, and the old reference is replaced, Python GC destroys the running thread.
**How to avoid:** Before starting a new worker, check `self._worker.isRunning()` and either wait (`self._worker.wait()`) or disable the open button while analysis is in progress. Only replace `self._worker` reference after the old one finishes.
**Warning signs:** Intermittent crash on rapid successive file loads; no Python traceback.

### Pitfall 2: itemChanged Fires During Populate

**What goes wrong:** `_on_item_changed` is called for every item during `populate_list`, potentially causing a recursive signal loop or corrupting `group.selected` back to `False`.
**Why it happens:** `setCheckState()` emits `itemChanged`. If the signal is already connected, the slot fires immediately.
**How to avoid:** Disconnect `itemChanged` before populating, reconnect after. Pattern shown in Code Examples section above.

### Pitfall 3: Mutated Document State After apply_merges()

**What goes wrong:** User merges, then tries to "re-merge" or select a different set of groups — the second call to `apply_merges()` operates on an already-mutated document, producing incorrect XML.
**Why it happens:** `apply_merges()` mutates `self._doc` in place. The doc object is shared state.
**How to avoid:** After a successful merge+save, either (a) disable the Merge button, (b) reload the output file and re-analyze to refresh state, or (c) reload the original file. Option (a) is simplest for a single-shot tool: set a `self._merged = True` flag and disable the Merge button with status "Saved — open a new file to continue."

### Pitfall 4: apply_merges() Runs on Main Thread

**What goes wrong:** For large documents (20+ pages with many citations), `apply_merges()` can take > 1 second and freeze the UI.
**Why it happens:** Mutation + save is on the main thread.
**How to avoid:** For the MVP this is acceptable (most academic papers process in < 500 ms). If it becomes a problem, wrap `apply_merges()` in a second `QThread` worker using the same pattern as `AnalyzeWorker`.

### Pitfall 5: macOS Drop Target Requires NSDocument Entitlement (for bundled app)

**What goes wrong:** Drag-and-drop from Finder works in development but silently fails in a PyInstaller `.app` bundle on macOS 13+.
**Why it happens:** macOS sandbox entitlements restrict file access from drop events in bundled apps.
**How to avoid:** In the PyInstaller `.spec` / Info.plist, ensure `NSDocumentClass` or open-file event handling is configured. In the `--windowed` build, `QFileDialog` access is sandboxed too — use `com.apple.security.files.user-selected.read-write` entitlement. This is a Phase 3 concern, not Phase 2.

### Pitfall 6: No Groups Found — Merge Button State

**What goes wrong:** User opens a document with no REF field superscripts; the Merge button remains enabled; clicking it calls `apply_merges()` with empty groups and saves an identical copy without warning.
**Why it happens:** Merge button state not tied to group count.
**How to avoid:** In `_on_analyze_done`, check `len(groups) == 0`. If zero: disable Merge button, set status label to "No mergeable groups found." If all groups are unchecked: disable Merge button too (connect to a count-checked helper on `itemChanged`).

---

## Code Examples

### Minimal MainWindow Skeleton

```python
# src/gui/app.py
import sys
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QListWidgetItem, QLabel, QPushButton, QFileDialog
)
from PySide6.QtCore import Qt, QThread, Signal
from processor import analyze, apply_merges, MergeGroup


class AnalyzeWorker(QThread):
    finished = Signal(object, list)  # (doc, list[MergeGroup])
    error = Signal(str)

    def __init__(self, path: Path):
        super().__init__()
        self._path = path

    def run(self) -> None:
        try:
            doc, groups = analyze(self._path)
            self.finished.emit(doc, groups)
        except Exception as exc:
            self.error.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Doc Tools — Superscript Merger")
        self.setMinimumSize(600, 400)
        self.setAcceptDrops(True)

        self._doc = None
        self._groups: list[MergeGroup] = []
        self._current_path: Path | None = None
        self._worker: AnalyzeWorker | None = None
        self._merged = False

        # --- Widgets ---
        self._file_label = QLabel("No file selected")
        self._open_btn = QPushButton("Open File...")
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

    # File selection
    def _open_file_dialog(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Word Document", "",
            "Word Documents (*.docx);;All Files (*)"
        )
        if path:
            self._load_file(Path(path))

    # Drag-and-drop
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if len(urls) == 1 and urls[0].toLocalFile().lower().endswith(".docx"):
                event.acceptProposedAction()
                return
        event.ignore()

    def dropEvent(self, event):
        self._load_file(Path(event.mimeData().urls()[0].toLocalFile()))

    # Analysis
    def _load_file(self, path: Path):
        self._current_path = path
        self._merged = False
        self._file_label.setText(path.name)
        self._status("Analyzing...")
        self._merge_btn.setEnabled(False)
        self._preview_list.clear()
        self._worker = AnalyzeWorker(path)
        self._worker.finished.connect(self._on_analyze_done)
        self._worker.error.connect(self._on_analyze_error)
        self._worker.start()

    def _on_analyze_done(self, doc, groups: list):
        self._doc = doc
        self._groups = groups
        self._populate_list(groups)
        n = len(groups)
        self._status(f"Found {n} merge group{'s' if n != 1 else ''}.")
        self._merge_btn.setEnabled(n > 0)

    def _on_analyze_error(self, msg: str):
        self._status(f"Error: {msg}")
        self._merge_btn.setEnabled(False)

    # List population
    def _populate_list(self, groups: list):
        try:
            self._preview_list.itemChanged.disconnect()
        except RuntimeError:
            pass
        self._preview_list.clear()
        for group in groups:
            text = f"{group.before} → {group.after}   ({group.paragraph_snippet})"
            item = QListWidgetItem(text)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if group.selected else Qt.CheckState.Unchecked
            )
            item.setData(Qt.ItemDataRole.UserRole, group)
            self._preview_list.addItem(item)
        self._preview_list.itemChanged.connect(self._on_item_changed)

    def _on_item_changed(self, item: QListWidgetItem):
        group = item.data(Qt.ItemDataRole.UserRole)
        if group is not None:
            group.selected = (item.checkState() == Qt.CheckState.Checked)

    # Merge & Save
    def _run_merge(self):
        if not self._doc or not self._groups or self._merged:
            return
        suggested = self._current_path.parent / f"{self._current_path.stem}_merged{self._current_path.suffix}"
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Save Merged Document", str(suggested),
            "Word Documents (*.docx)"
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

    def _status(self, msg: str):
        self._status_label.setText(msg)
```

### Entry Point (main.py)

```python
# main.py  (project root)
import sys
from pathlib import Path

# Ensure src/ is on the path when running from the project root
sys.path.insert(0, str(Path(__file__).parent / "src"))

from PySide6.QtWidgets import QApplication
from gui.app import MainWindow


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `Qt.ItemIsUserCheckable` (Qt5 enum) | `Qt.ItemFlag.ItemIsUserCheckable` (Qt6 scoped enum) | Qt6 / PySide6 6.x | Old flat enum names raise `AttributeError` in PySide6; must use scoped `Qt.ItemFlag.X` and `Qt.CheckState.X` |
| `Qt.Checked` / `Qt.Unchecked` | `Qt.CheckState.Checked` / `Qt.CheckState.Unchecked` | Qt6 scoped enums | Same — use scoped form in PySide6 6.x |
| `app.exec_()` | `app.exec()` | PySide6 2.x+ | `exec_()` is deprecated; `exec()` is the current name |
| `QThread.terminate()` | Never call terminate(); use a stop flag | Always true | `terminate()` kills the thread without cleanup — use `self._stop = True` flag polled in `run()` |
| `pyqtSignal` | `Signal` from `PySide6.QtCore` | PySide6 | PyQt6 uses `pyqtSignal`; PySide6 uses `Signal` — not interchangeable |

**Deprecated/outdated:**
- `Qt.ItemIsUserCheckable` (flat enum): raises `AttributeError` in PySide6 6.x — use `Qt.ItemFlag.ItemIsUserCheckable`
- `app.exec_()`: deprecated — use `app.exec()`
- `QThread.terminate()`: never use for analysis workers — no cleanup, potential data corruption

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8.3.5 + pytest-qt 4.5.0 |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| Quick run command | `python -m pytest tests/test_gui.py -x -q` |
| Full suite command | `python -m pytest tests/ -q` |

### What pytest-qt Provides

pytest-qt's `qtbot` fixture:
- Manages `QApplication` lifecycle (creates one if none exists, reuses across tests)
- `qtbot.addWidget(widget)` — registers widget for cleanup after the test
- `qtbot.mouseClick(widget, Qt.MouseButton.LeftButton)` — simulate user clicks
- `qtbot.keyClicks(widget, "text")` — simulate keyboard input
- `qtbot.waitSignal(signal, timeout=1000)` — block until signal is emitted (essential for QThread tests)
- `qtbot.waitCallback()` — block until a callback is called

**QApplication in conftest.py:** pytest-qt handles this automatically — no manual `QApplication` singleton management needed in conftest.

### Phase Requirements to Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| GUI-01 | `_load_file(path)` calls `AnalyzeWorker(path).start()` and updates file label | unit (qtbot) | `pytest tests/test_gui.py::test_load_file_triggers_worker -x` | Wave 0 |
| GUI-01 | `dragEnterEvent` accepts single `.docx` URL, rejects non-docx | unit (qtbot) | `pytest tests/test_gui.py::test_drag_enter_accepts_docx -x` | Wave 0 |
| GUI-02 | After `_on_analyze_done(doc, groups)`, list has correct item count and text | unit (qtbot) | `pytest tests/test_gui.py::test_populate_list_item_count -x` | Wave 0 |
| GUI-02 | Each item shows `before → after` text and paragraph snippet | unit (qtbot) | `pytest tests/test_gui.py::test_populate_list_item_text -x` | Wave 0 |
| GUI-03 | Unchecking an item sets `group.selected = False` | unit (qtbot) | `pytest tests/test_gui.py::test_uncheck_sets_selected_false -x` | Wave 0 |
| GUI-03 | Re-checking an item sets `group.selected = True` | unit (qtbot) | `pytest tests/test_gui.py::test_recheck_sets_selected_true -x` | Wave 0 |
| GUI-04 | `_run_merge()` calls `apply_merges(doc, groups, path)` with correct args | unit (qtbot, mock) | `pytest tests/test_gui.py::test_run_merge_calls_apply_merges -x` | Wave 0 |
| GUI-04 | Status label updates to include output path after successful save | unit (qtbot, mock) | `pytest tests/test_gui.py::test_status_shows_output_path -x` | Wave 0 |

**Testing strategy for QThread workers:** Use `qtbot.waitSignal(worker.finished, timeout=5000)` to block the test until the worker completes. For unit tests that do not need real file I/O, mock `analyze` with `unittest.mock.patch("gui.app.analyze", return_value=(mock_doc, mock_groups))`.

**Example test pattern:**
```python
# tests/test_gui.py
from unittest.mock import patch, MagicMock
from pathlib import Path
import pytest
from PySide6.QtCore import Qt
from gui.app import MainWindow, AnalyzeWorker
from processor import MergeGroup


@pytest.fixture
def win(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    return window


def make_groups(n=2):
    return [
        MergeGroup(
            paragraph_index=0,
            paragraph_snippet="Some text",
            fields=[],
            before="[1][2]",
            after="[1,2]",
            selected=True,
        )
        for _ in range(n)
    ]


def test_populate_list_item_count(win, qtbot):
    groups = make_groups(3)
    win._on_analyze_done(MagicMock(), groups)
    assert win._preview_list.count() == 3


def test_uncheck_sets_selected_false(win, qtbot):
    groups = make_groups(1)
    win._on_analyze_done(MagicMock(), groups)
    item = win._preview_list.item(0)
    item.setCheckState(Qt.CheckState.Unchecked)
    assert groups[0].selected is False
```

### Sampling Rate

- **Per task commit:** `python -m pytest tests/test_gui.py -x -q`
- **Per wave merge:** `python -m pytest tests/ -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_gui.py` — all 8 GUI test cases listed above (covers GUI-01 through GUI-04)
- [ ] `uv add --dev "pytest-qt==4.5.0"` — not yet in `pyproject.toml`; must be added before Wave 1
- [ ] `src/gui/__init__.py` — empty init file for the `gui` package
- [ ] `src/gui/app.py` — MainWindow + AnalyzeWorker (Wave 1 creates this; Wave 0 creates the test file with `pytest.importorskip("gui.app")` guard)
- [ ] `main.py` at project root — entry point (Wave 1 creates this)

**pyproject.toml addition required for Wave 0:**
```toml
[project.optional-dependencies]
dev = ["pytest==9.0.2", "pytest-qt==4.5.0"]
```

---

## Open Questions

1. **Real QFileDialog in CI / headless environments**
   - What we know: `QFileDialog.getOpenFileName` and `getSaveFileName` are modal — they block and return a path. They require a display server.
   - What's unclear: Whether the GitHub Actions runners (macOS, Windows) for Phase 3 have display access for any GUI tests.
   - Recommendation: Keep all QFileDialog calls in the production path only; mock them in tests with `unittest.mock.patch("gui.app.QFileDialog.getOpenFileName", return_value=("/path/to/file.docx", ""))`. Tests never call real dialogs.

2. **apply_merges() call site: main thread vs worker thread**
   - What we know: `apply_merges()` is synchronous and mutates the document, then calls `DocxLoader().save()`. For typical academic papers it is fast (< 500 ms).
   - What's unclear: Whether any real-world documents would take long enough to freeze the UI noticeably.
   - Recommendation: Run on the main thread for the MVP (simpler code). If Phase 3 testing reveals slowness, wrap in a second `QThread` worker using the same `AnalyzeWorker` pattern.

3. **PySide6 6.10.x vs pyproject.toml current spec (no PySide6 entry yet)**
   - What we know: PySide6 is not yet in `pyproject.toml` (Phase 1 did not need it). The project uses `python-docx==1.2.0` and `lxml==6.0.2` with Python 3.12.
   - What's unclear: Whether PySide6 6.10.2 has any incompatibilities with Python 3.12 (unlikely but unverified).
   - Recommendation: Add `"PySide6==6.10.2"` to `[project.dependencies]` in `pyproject.toml` in Wave 0. Verify with `uv sync` before any code is written.

---

## Sources

### Primary (HIGH confidence)
- PyPI registry (queried 2026-03-18 via `pip index versions`) — PySide6 6.10.2 current, pytest-qt 4.5.0 current
- Qt6 scoped enum change (Qt 5 → Qt 6) — well-documented breaking change in Qt6 migration guide; affects `Qt.ItemFlag`, `Qt.CheckState`
- Phase 1 implementation (`src/processor/__init__.py`, `src/processor/models.py`) — actual public API signatures confirmed by reading source

### Secondary (MEDIUM confidence)
- PySide6 QThread subclass pattern — training knowledge; pattern is stable and consistent with Qt C++ documentation
- QListWidget + ItemIsUserCheckable pattern — training knowledge; confirmed consistent with Qt6 widget documentation structure
- pytest-qt `qtbot` fixture capabilities — training knowledge; pytest-qt 4.5.0 changelog confirms `waitSignal`, `addWidget`, `mouseClick` API is stable

### Tertiary (LOW confidence)
- macOS sandbox entitlement requirement for drag-and-drop in bundled apps — training knowledge only; requires verification during Phase 3 packaging
- apply_merges() performance envelope (< 500 ms claim) — estimate based on processor architecture; not benchmarked against real documents

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — PySide6 6.10.2 and pytest-qt 4.5.0 versions verified from live PyPI
- Architecture: HIGH — widget hierarchy is minimal and directly maps to the 4 requirements; patterns are stable Qt idioms
- Pitfalls: MEDIUM-HIGH — QThread GC crash, itemChanged firing during populate, and mutated doc state are well-known PySide6/Qt gotchas; macOS sandbox pitfall is LOW confidence (Phase 3 concern)
- Test strategy: HIGH — pytest-qt approach is the standard for PySide6 GUI testing; mock-based approach avoids display server dependency

**Research date:** 2026-03-18
**Valid until:** 2026-09-18 (PySide6 minor releases every ~3 months; scoped enum API is stable)
