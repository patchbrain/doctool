"""Entry point for the doc-tools GUI application.

Usage:
    python main.py
    uv run python main.py
    python main.py --smoke-test   # headless CI validation: verify imports, exit 0
"""
import sys
from pathlib import Path

# Add src/ to Python path so 'gui' and 'processor' packages are importable
# when running from the project root without installing the package.
sys.path.insert(0, str(Path(__file__).parent / "src"))


def main() -> None:
    # Headless smoke test for CI: exercises all critical imports, exits 0 without
    # opening a window. Used by GitHub Actions after building the binary to confirm
    # the bundle resolved all dependencies correctly.
    if "--smoke-test" in sys.argv:
        from processor import analyze, apply_merges  # noqa: F401
        from gui.app import MainWindow  # noqa: F401
        print("smoke-test: imports OK")
        sys.exit(0)

    from PySide6.QtWidgets import QApplication
    from gui.app import MainWindow

    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())   # app.exec() not app.exec_() — Qt6 naming


if __name__ == "__main__":
    main()
