from __future__ import annotations

import traceback
from typing import Optional

from PySide6.QtCore import QObject, Signal, Slot, QThread

from hyprai.agent import build_agent_executor


class _Worker(QObject):
    replyArrived = Signal(str)
    errorArrived = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._executor: Optional[object] = None

    @Slot(str)
    def process(self, text: str) -> None:
        try:
            if self._executor is None:
                self._executor = build_agent_executor(prompt_google=False)
            resp = self._executor.invoke(  # type: ignore[union-attr]
                {"input": text},
                config={"configurable": {"session_id": "qt-ui"}},
            )
            self.replyArrived.emit(str(resp.get("output", "")))
        except Exception:
            self.errorArrived.emit(traceback.format_exc())


class AgentBridge(QObject):
    replyArrived = Signal(str)
    errorArrived = Signal(str)
    _request = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._thread = QThread()
        self._worker = _Worker()
        self._worker.moveToThread(self._thread)

        # Pipe worker signals out through the bridge for QML
        self._worker.replyArrived.connect(self.replyArrived)
        self._worker.errorArrived.connect(self.errorArrived)

        # Route requests to the worker in its thread
        self._request.connect(self._worker.process)

        self._thread.start()

    @Slot(str)
    def ask(self, text: str) -> None:
        # Emit signal so the slot runs in the worker thread (queued connection)
        self._request.emit(text)

    @Slot()
    def shutdown(self) -> None:
        self._thread.quit()
        self._thread.wait()
