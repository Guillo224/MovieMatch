
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMessageBox

from src.ui.onboarding_window import OnboardingWindow


def test_genres_are_displayed(qtbot):
    window = OnboardingWindow(
        ["Action", "Comedy", "Drama"]
    )
    qtbot.addWidget(window)

    assert len(window.genre_checkboxes) == 3
    assert "Action" in window.genre_checkboxes
    assert "Comedy" in window.genre_checkboxes
    assert "Drama" in window.genre_checkboxes


def test_selected_genres(qtbot):
    window = OnboardingWindow(
        ["Action", "Comedy", "Drama"]
    )
    qtbot.addWidget(window)

    window.genre_checkboxes["Action"].setChecked(True)
    window.genre_checkboxes["Drama"].setChecked(True)

    assert window.get_selected_genres() == [
        "Action",
        "Drama",
    ]


def test_continue_emits_selected_genres(qtbot):
    window = OnboardingWindow(["Action", "Comedy"])
    qtbot.addWidget(window)

    window.genre_checkboxes["Action"].setChecked(True)

    with qtbot.waitSignal(
        window.genres_selected, timeout=1000
    ) as signal:
        window.continue_button.click()

    assert signal.args == [["Action"]]


def test_continue_requires_genre(qtbot, monkeypatch):
    window = OnboardingWindow(["Action"])
    qtbot.addWidget(window)

    warnings = []

    monkeypatch.setattr(
        QMessageBox,
        "warning",
        lambda *args: warnings.append(args),
    )

    emitted = []
    window.genres_selected.connect(emitted.append)

    window.continue_button.click()

    assert len(warnings) == 1
    assert emitted == []


def test_browse_catalog_signal(qtbot):
    window = OnboardingWindow(["Action"])
    qtbot.addWidget(window)

    with qtbot.waitSignal(
        window.browse_requested, timeout=1000
    ):
        window.browse_button.click()

def test_reset_selection(qtbot):
    window = OnboardingWindow(["Action", "Drama"])
    qtbot.addWidget(window)

    window.genre_checkboxes["Action"].setChecked(True)
    window.genre_checkboxes["Drama"].setChecked(True)

    window.reset_selection()

    assert window.get_selected_genres() == []

def test_restore_selected_genres(qtbot):
    window = OnboardingWindow(
        ["Action", "Comedy", "Drama"]
    )
    qtbot.addWidget(window)

    window.genre_checkboxes["Comedy"].setChecked(True)

    window.set_selected_genres(["Action", "Drama"])

    assert window.get_selected_genres() == [
        "Action",
        "Drama",
    ]


def test_keyboard_activate_browse(qtbot):
    window = OnboardingWindow(["Action"])
    qtbot.addWidget(window)
    window.show()
    window.browse_button.setFocus()
    with qtbot.waitSignal(window.browse_requested):
        qtbot.keyClick(window.browse_button, Qt.Key.Key_Return)


def test_genre_tab_traversal_and_escape(qtbot):
    window = OnboardingWindow(["Action", "Comedy"])
    qtbot.addWidget(window)
    window.show()
    qtbot.waitUntil(window.genre_checkboxes["Action"].hasFocus)
    qtbot.keyClick(window.genre_checkboxes["Action"], Qt.Key.Key_Tab)
    assert window.genre_checkboxes["Comedy"].hasFocus()
    qtbot.keyClick(window.genre_checkboxes["Comedy"], Qt.Key.Key_Backtab)
    assert window.genre_checkboxes["Action"].hasFocus()
    browse = []
    window.browse_requested.connect(lambda: browse.append(True))
    qtbot.keyClick(window, Qt.Key.Key_Escape)
    assert browse == [True]
