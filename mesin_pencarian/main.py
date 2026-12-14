"""Main module code starting point."""

import os
import sys

from constant import merged_dataset_path, processed_data_path
from preprocessing import PrePorcessing
from PySide6.QtWidgets import QApplication
from windows_ui import WindowsUI


def main():
    """Main module."""
    # Get and process dataset
    pre_processing = PrePorcessing()
    if not os.path.exists(processed_data_path) or not os.path.exists(merged_dataset_path):
        pre_processing.process_dataset()

    # Desktop version
    app = QApplication(sys.argv)

    main_window = WindowsUI()
    main_window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
