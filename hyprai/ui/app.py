from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from hyprai.ui.agent_bridge import AgentBridge
from hyprai.ui.chat_model import ChatModel


def run() -> int:
    app = QGuiApplication(sys.argv)

    # Instantiate backend objects
    chat_model = ChatModel()
    agent_bridge = AgentBridge()
    # Ensure background thread shuts down on app exit
    app.aboutToQuit.connect(agent_bridge.shutdown)

    # Preload a greeting
    chat_model.append(
        "assistant", "Hi! I can help manage Hyprland, launch apps, and control Spotify."
    )

    # Setup QML engine
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("chatModel", chat_model)
    engine.rootContext().setContextProperty("agentBridge", agent_bridge)

    qml_path = Path(__file__).with_name("qml") / "Main.qml"
    try:
        engine.load(QUrl.fromLocalFile(str(qml_path)))

        if not engine.rootObjects():
            return 1

        exit_code = app.exec()
        return exit_code
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully
        return 130
    finally:
        agent_bridge.shutdown()


if __name__ == "__main__":
    raise SystemExit(run())
