pragma ComponentBehavior: Unbound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: root
    visible: true
    width: 520
    height: 720
    title: "HyprAI Assistant"
    background: Rectangle {
        color: "#121212"
    }

    header: ToolBar {
        background: Rectangle {
            color: "#121212"
        }
        Label {
            text: root.title
            color: "white"
            font.bold: true
            anchors.verticalCenter: parent.verticalCenter
            padding: 12
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        ListView {
            id: chatView
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: chatModel
            delegate: ItemDelegate {
                background: Rectangle {
                    color: "transparent"
                }
                width: chatView.width
                property bool isUser: sender === "user"
                // anchors.right: isUser ? parent.right : undefined
                // anchors.left: isUser ? undefined : parent.left
                contentItem: Column {
                    // anchors.right: isUser ? parent.right : undefined
                    // anchors.left: isUser ? undefined : parent.left
                    spacing: 4

                    Item {
                        id: bubble
                        anchors.right: isUser ? parent.right : undefined
                        anchors.left: isUser ? undefined : parent.left
                        width: Math.min(chatView.width * 0.85, msgText.implicitWidth + 24)
                        height: msgText.implicitHeight + 16

                        Rectangle {
                            anchors.fill: parent
                            radius: 8
                            color: isUser ? "#2d86ff" : "#2e2e2e"
                            border.color: "#444"
                        }
                        Text {
                            id: msgText
                            anchors.fill: parent
                            anchors.margins: 8
                            text: content
                            wrapMode: Text.Wrap
                            color: isUser ? "white" : "#f0f0f0"
                        }
                    }
                    // Text {
                    //     id: ts
                    //     text: new Date(timestamp * 1000).toLocaleString()
                    //     horizontalAlignment: isUser ? Text.AlignRight : Text.AlignLeft
                    //     font.pixelSize: 8
                    //     color: "#444"
                    // }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            color: "#1f1f1f"
            border.color: "#333"
            height: inputRow.implicitHeight + 16
            RowLayout {
                id: inputRow
                anchors.fill: parent
                anchors.margins: 8
                spacing: 8

                TextField {
                    id: inputField
                    Layout.fillWidth: true
                    placeholderText: "Ask me to manage windows, launch apps, or control Spotify…"
                    onAccepted: sendButton.clicked()
                    focus: true
                }
                Button {
                    id: sendButton
                    text: "Send"
                    enabled: inputField.text.trim().length > 0
                    background: Rectangle {
                        color: enabled ? "#2d86ff" : "#555"
                        radius: 4
                    }
                    onClicked: {
                        const message = inputField.text.trim();
                        if (message.length === 0)
                            return;
                        chatModel.append("user", message);
                        agentBridge.ask(message);
                        inputField.text = "";
                        chatView.positionViewAtEnd();
                    }
                }
            }
        }
    }

    Connections {
        target: agentBridge
        function onReplyArrived(text) {
            chatModel.append("assistant", text);
            chatView.positionViewAtEnd();
        }
        function onErrorArrived(text) {
            chatModel.append("assistant", "Error: " + text);
            chatView.positionViewAtEnd();
        }
    }

    // Auto-scroll when the model changes externally
    Connections {
        target: chatModel
        function onDataChangedExternally() {
            chatView.positionViewAtEnd();
        }
    }

    Component.onCompleted: {
        chatView.positionViewAtEnd();
    }
}
