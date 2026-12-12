import os

from constant import processed_data_path
from preprocessing import PrePorcessing


def main():
    # Desktop version
    # app = QApplication(sys.argv)

    # main_window = WindowsUI()
    # main_window.show()

    # sys.exit(app.exec())

    # Get and process dataset
    if not os.path.exists(processed_data_path):
        PrePorcessing().process_dataset()


if __name__ == "__main__":
    main()
