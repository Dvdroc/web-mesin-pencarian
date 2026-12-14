"""Pyside6 windows ui."""

import win32mica
from constant import DatasetItem
from cosine_similarity import CosineSimilarity
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class WindowsUI(QMainWindow):
    """Windows UI module."""

    def __init__(self):
        super().__init__()

        # UI initialization
        self.geometry = QGuiApplication.primaryScreen().availableGeometry()
        self.setGeometry(self.geometry.right() - 480, self.geometry.top(), 480, 36)
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        # self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        win32mica.ApplyMica(
            HWND=int(self.winId()),
            Theme=win32mica.MicaTheme.AUTO,
            Style=win32mica.MicaStyle.DEFAULT,
        )

        self.create_ui()

    def create_ui(self) -> None:
        """Add widget to window."""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.central_widget.setLayout(layout)

        search_icon = QIcon().fromTheme("\ue721")
        input = QLineEdit()
        input.setFixedHeight(32)
        input.addAction(search_icon, QLineEdit.ActionPosition.LeadingPosition)
        input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(input)

        results_widget = QWidget()
        layout.addWidget(results_widget)

        results_layout = QVBoxLayout()
        results_layout.setContentsMargins(8, 0, 8, 8)
        results_layout.setSpacing(8)
        results_widget.setLayout(results_layout)

        search_results_list: list[DatasetItem] = []

        def input_change_event():
            """Get search results based on input text."""
            nonlocal search_results_list

            search_results_list = []
            search_results_list = CosineSimilarity().search(input.text())

            for search_result in search_results_list:
                print(search_result)
                results_layout.addWidget(
                    self.search_result_card(
                        title=search_result.title,
                        published_date=search_result.year,
                    )
                )

        input.editingFinished.connect(input_change_event)

    def search_result_card(self, title: str, published_date: str) -> QPushButton:
        """Prefab for search result card."""
        button = QPushButton()
        button.setFixedHeight(80)
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)
        button.setLayout(layout)

        icon_glyph = QIcon().fromTheme("\ue7c3")
        icon = QLabel()
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setFixedSize(64, 64)
        icon.setStyleSheet(
            """border-width: 1px;
            border-color: rgba(255, 255, 255, 40);
            border-style: solid; border-radius: 8px"""
        )
        icon.setPixmap(icon_glyph.pixmap(32, 32))
        layout.addWidget(icon, alignment=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignCenter)

        detail_widget = QWidget()
        detail_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(detail_widget)

        detail_layout = QVBoxLayout()
        detail_layout.setContentsMargins(0, 0, 0, 0)
        detail_widget.setLayout(detail_layout)

        title_label = QLabel()
        title_label.setWordWrap(True)
        title_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        title_label.setText(title)
        title_font = title_label.font()
        title_font.setPointSize(12)
        title_label.setFont(title_font)
        detail_layout.addWidget(title_label)

        published_date_label = QLabel()
        published_date_font = published_date_label.font()
        published_date_font.setPointSize(7)
        published_date_label.setFont(published_date_font)
        published_date_label.setText(f"{published_date}")
        published_date_label.setStyleSheet("color: rgba(255, 255, 255, 200)")
        detail_layout.addWidget(
            published_date_label,
            alignment=Qt.AlignmentFlag.AlignRight,
        )

        return button
