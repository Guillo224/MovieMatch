
import pytest
from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import QApplication

from src.ui.keyboard_button import KeyboardButton


@pytest.fixture
def button(qtbot):
    widget = KeyboardButton("Test Button")

    qtbot.addWidget(widget)
    widget.show()

    return widget


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_keyboard_activation(button, qtbot, key):
    with qtbot.waitSignal(
        button.clicked,
        timeout=1000,
    ):
        qtbot.keyClick(button, key)


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_A,
        Qt.Key.Key_Escape,
        Qt.Key.Key_Left,
        Qt.Key.Key_Right,
    ],
)
def test_unrelated_keys_do_not_activate(
    button,
    qtbot,
    key,
):
    with qtbot.assertNotEmitted(button.clicked):
        qtbot.keyClick(button, key)


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
    ],
)
def test_auto_repeat_does_not_activate(
    button,
    qtbot,
    key,
):
    event = QKeyEvent(
        QEvent.Type.KeyPress,
        key,
        Qt.KeyboardModifier.NoModifier,
        "",
        True,
        1,
    )

    with qtbot.assertNotEmitted(button.clicked):
        QApplication.sendEvent(button, event)


def test_mouse_activation(button, qtbot):
    with qtbot.waitSignal(
        button.clicked,
        timeout=1000,
    ):
        qtbot.mouseClick(
            button,
            Qt.MouseButton.LeftButton,
        )


def test_disabled_button_does_not_activate(button, qtbot):
    button.setEnabled(False)

    with qtbot.assertNotEmitted(button.clicked):
        qtbot.keyClick(button, Qt.Key.Key_Return)


@pytest.mark.parametrize(
    "key",
    [
        Qt.Key.Key_Return,
        Qt.Key.Key_Enter,
        Qt.Key.Key_Space,
    ],
)
def test_checkable_button_toggles(button, qtbot, key):
    button.setCheckable(True)

    qtbot.keyClick(button, key)
    assert button.isChecked()

    qtbot.keyClick(button, key)
    assert not button.isChecked()
