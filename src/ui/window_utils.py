"""Utilities for consistent window transitions."""

from PyQt6.QtWidgets import QWidget


def switch_window(source: QWidget, target: QWidget) -> None:
    """Switch windows while preserving size and maximized state."""

    maximized = source.isMaximized()
    fullscreen = source.isFullScreen()

    geometry = (
        source.normalGeometry()
        if maximized or fullscreen
        else source.geometry()
    )

    target.setWindowState(
        target.windowState().__class__.WindowNoState
    )

    if geometry.isValid():
        target.setGeometry(geometry)

    source.hide()

    if fullscreen:
        target.showFullScreen()
    elif maximized:
        target.showMaximized()
    else:
        target.showNormal()

    target.raise_()
    target.activateWindow()
    target.update()