from __future__ import annotations

from dataclasses import dataclass
from time import time
from typing import List

from PySide6.QtCore import QAbstractListModel, QModelIndex, QObject, Signal, Slot


@dataclass
class ChatMessage:
    role: str  # 'user' or 'assistant'
    text: str
    timestamp: float


class ChatModel(QAbstractListModel):
    # Base for user roles is typically 0x0100 (Qt.UserRole).
    _BASE = 0x0100
    RoleRole = _BASE + 1
    TextRole = _BASE + 2
    TimestampRole = _BASE + 3

    dataChangedExternally = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._messages: List[ChatMessage] = []

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # type: ignore[override]
        if parent.isValid():
            return 0
        return len(self._messages)

    def data(self, index: QModelIndex, role: int = 0):  # type: ignore[override]
        if not index.isValid() or not (0 <= index.row() < len(self._messages)):
            return None
        msg = self._messages[index.row()]
        if role == self.RoleRole:
            return msg.role
        if role == self.TextRole or role == 0:
            return msg.text
        if role == self.TimestampRole:
            return msg.timestamp
        return None

    def roleNames(self):  # type: ignore[override]
        return {
            int(self.RoleRole): b"sender",
            int(self.TextRole): b"content",
            int(self.TimestampRole): b"timestamp",
        }

    @Slot(str, str)
    def append(self, role: str, text: str) -> None:
        ts = time()
        self.beginInsertRows(QModelIndex(), len(self._messages), len(self._messages))
        self._messages.append(ChatMessage(role=role, text=text, timestamp=ts))
        self.endInsertRows()
        self.dataChangedExternally.emit()

    @Slot()
    def clear(self) -> None:
        if not self._messages:
            return
        self.beginResetModel()
        self._messages.clear()
        self.endResetModel()
        self.dataChangedExternally.emit()
