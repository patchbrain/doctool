"""pytest-qt GUI tests for GUI-01 through GUI-03.

This file uses pytest.importorskip("gui.app") so that collection succeeds
even before src/gui/app.py exists — the entire module will be marked as
skipped until app.py is created (Task 3).
"""
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
from PySide6.QtCore import Qt, QUrl

gui_app = pytest.importorskip("gui.app")
MainWindow = gui_app.MainWindow
AnalyzeWorker = gui_app.AnalyzeWorker

from processor import MergeGroup  # noqa: E402 — after importorskip guard


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@pytest.fixture
def win(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    return window


def make_groups(n=2, snippet="snippet"):
    return [
        MergeGroup(
            paragraph_index=i,
            paragraph_snippet=snippet,
            fields=[],
            before="[1][2]",
            after="[1,2]",
            selected=True,
        )
        for i in range(n)
    ]


# ---------------------------------------------------------------------------
# Test cases
# ---------------------------------------------------------------------------

def test_initial_state(win, qtbot):
    """Merge button disabled and list empty on startup."""
    assert win._merge_btn.isEnabled() is False
    assert win._preview_list.count() == 0


def test_on_analyze_done_populates_list(win, qtbot):
    """_on_analyze_done with 3 groups populates the list with 3 items."""
    groups = make_groups(3)
    win._on_analyze_done(MagicMock(), groups)
    assert win._preview_list.count() == 3


def test_populate_list_item_text(win, qtbot):
    """Each list item text contains before, arrow, after, and snippet."""
    groups = make_groups(1, snippet="snippet")
    win._on_analyze_done(MagicMock(), groups)
    item = win._preview_list.item(0)
    text = item.text()
    assert "[1][2]" in text
    assert "→" in text
    assert "[1,2]" in text
    assert "snippet" in text


def test_populate_list_checked_by_default(win, qtbot):
    """Items are checked by default (Qt.CheckState.Checked scoped enum)."""
    groups = make_groups(1)
    win._on_analyze_done(MagicMock(), groups)
    item = win._preview_list.item(0)
    assert item.checkState() == Qt.CheckState.Checked


def test_uncheck_sets_selected_false(win, qtbot):
    """Unchecking an item sets group.selected = False."""
    groups = make_groups(1)
    win._on_analyze_done(MagicMock(), groups)
    item = win._preview_list.item(0)
    item.setCheckState(Qt.CheckState.Unchecked)
    assert groups[0].selected is False


def test_recheck_sets_selected_true(win, qtbot):
    """Unchecking then re-checking restores group.selected = True."""
    groups = make_groups(1)
    win._on_analyze_done(MagicMock(), groups)
    item = win._preview_list.item(0)
    item.setCheckState(Qt.CheckState.Unchecked)
    assert groups[0].selected is False
    item.setCheckState(Qt.CheckState.Checked)
    assert groups[0].selected is True


def test_load_file_triggers_worker(win, qtbot):
    """_load_file creates an AnalyzeWorker with the path and starts it."""
    with patch("gui.app.AnalyzeWorker") as MockWorker:
        mock_instance = MagicMock()
        MockWorker.return_value = mock_instance
        win._load_file(Path("/fake/test.docx"))
        MockWorker.assert_called_once_with(Path("/fake/test.docx"))
        mock_instance.start.assert_called_once()


def test_drag_enter_accepts_docx(win, qtbot):
    """dragEnterEvent accepts single .docx URL; ignores non-docx and multi-URL drops."""
    # Accept: single .docx URL
    mock_event = MagicMock()
    mock_url = MagicMock()
    mock_url.toLocalFile.return_value = "/some/file.docx"
    mock_event.mimeData.return_value.hasUrls.return_value = True
    mock_event.mimeData.return_value.urls.return_value = [mock_url]
    win.dragEnterEvent(mock_event)
    mock_event.acceptProposedAction.assert_called_once()

    # Reject: non-docx URL
    mock_event2 = MagicMock()
    mock_url2 = MagicMock()
    mock_url2.toLocalFile.return_value = "/some/file.txt"
    mock_event2.mimeData.return_value.hasUrls.return_value = True
    mock_event2.mimeData.return_value.urls.return_value = [mock_url2]
    win.dragEnterEvent(mock_event2)
    mock_event2.ignore.assert_called_once()


def test_run_merge_calls_apply_merges(win, qtbot):
    """_run_merge calls apply_merges with (doc, groups, Path(out_path))."""
    with patch("gui.app.apply_merges") as mock_apply, \
         patch("gui.app.QFileDialog.getSaveFileName", return_value=("/tmp/out.docx", "")):
        win._current_path = Path("/tmp/test.docx")
        win._on_analyze_done(MagicMock(), make_groups(1))
        win._run_merge()
        mock_apply.assert_called_once_with(win._doc, win._groups, Path("/tmp/out.docx"))


def test_status_shows_output_path(win, qtbot):
    """After _run_merge(), status label contains the output path."""
    with patch("gui.app.apply_merges"), \
         patch("gui.app.QFileDialog.getSaveFileName", return_value=("/tmp/out.docx", "")):
        win._current_path = Path("/tmp/test.docx")
        win._on_analyze_done(MagicMock(), make_groups(1))
        win._run_merge()
        assert "/tmp/out.docx" in win._status_label.text()


def test_merge_button_disabled_after_save(win, qtbot):
    """After a successful _run_merge(), the merge button is disabled."""
    with patch("gui.app.apply_merges"), \
         patch("gui.app.QFileDialog.getSaveFileName", return_value=("/tmp/out.docx", "")):
        win._current_path = Path("/tmp/test.docx")
        win._on_analyze_done(MagicMock(), make_groups(1))
        win._run_merge()
        assert win._merge_btn.isEnabled() is False


def test_merge_cancelled_when_dialog_returns_empty(win, qtbot):
    """If the save dialog returns empty string, apply_merges is NOT called and button stays enabled."""
    with patch("gui.app.apply_merges") as mock_apply, \
         patch("gui.app.QFileDialog.getSaveFileName", return_value=("", "")):
        win._current_path = Path("/tmp/test.docx")
        win._on_analyze_done(MagicMock(), make_groups(1))
        win._run_merge()
        mock_apply.assert_not_called()
        assert win._merge_btn.isEnabled() is True
