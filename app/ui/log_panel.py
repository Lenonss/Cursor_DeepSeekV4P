from PySide6.QtWidgets import QPlainTextEdit, QMenu
from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtGui import QTextCursor, QColor, QFont, QTextCharFormat


LOG_COLORS = {
    "DEBUG": QColor("#6c7086"),
    "INFO": QColor("#cdd6f4"),
    "WARNING": QColor("#fab387"),
    "ERROR": QColor("#f38ba8"),
}

MAX_LOG_LINES = 5000


class LogPanel(QPlainTextEdit):
    log_received = Signal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumBlockCount(MAX_LOG_LINES)
        self.setUndoRedoEnabled(False)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        font = QFont("Consolas", 10)
        font.setStyleHint(QFont.Monospace)
        self.setFont(font)

        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)

        self.log_received.connect(self._on_log_message)

    def append_log(self, level, message):
        self.log_received.emit(level, message)

    def _on_log_message(self, level, message):
        color = LOG_COLORS.get(level, QColor("#cdd6f4"))

        fmt = QTextCharFormat()
        fmt.setForeground(color)

        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.insertText(message + "\n", fmt)

        scrollbar = self.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def clear_log(self):
        self.clear()

    def _show_context_menu(self, pos):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #1e1e2e;
                color: #cdd6f4;
                border: 1px solid #313244;
                border-radius: 6px;
                padding: 4px 0;
            }
            QMenu::item {
                padding: 6px 28px 6px 16px;
            }
            QMenu::item:selected {
                background-color: #45475a;
                border-radius: 4px;
            }
        """)
        clear_action = menu.addAction("清空日志")
        clear_action.triggered.connect(self.clear_log)
        menu.exec(self.mapToGlobal(pos))
