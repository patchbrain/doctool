"""Entry point for the doc-tools GUI application.

Usage:
    python main.py
    uv run python main.py
"""
import sys
from pathlib import Path

# Add src/ to Python path so 'gui' and 'processor' packages are importable
# when running from the project root without installing the package.
sys.path.insert(0, str(Path(__file__).parent / "src"))

from PySide6.QtWidgets import QApplication
from gui.app import MainWindow


def main() -> None:
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())   # app.exec() not app.exec_() — Qt6 naming


if __name__ == "__main__":
    main()
