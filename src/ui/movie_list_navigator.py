
from PyQt6.QtCore import QObject, QEvent, Qt


class MovieListNavigator(QObject):
    """Provides keyboard navigation between movie cards."""

    def __init__(self, scroll_area, orientation="vertical"):
        """Navigate cards vertically or horizontally with arrows."""
        super().__init__(scroll_area)

        if orientation not in ("vertical", "horizontal"):
            raise ValueError("orientation must be 'vertical' or 'horizontal'")

        self.scroll_area = scroll_area
        self.orientation = orientation
        self.cards = []

    def add_card(self, card):
        """Register a movie card for keyboard navigation."""
        self.cards.append(card)
        card.installEventFilter(self)

    def clear(self):
        """Remove registered cards before refreshing results."""
        for card in self.cards:
            card.removeEventFilter(self)

        self.cards.clear()

    def focus_card(self, index):
        """Focus a movie card within the valid index range."""
        if not self.cards:
            return

        index = max(0, min(index, len(self.cards) - 1))

        self.cards[index].setFocus()

    def eventFilter(self, watched, event):
        if watched not in self.cards:
            return super().eventFilter(watched, event)

        if event.type() == QEvent.Type.FocusIn:
            self.scroll_area.ensureWidgetVisible(watched)

        elif event.type() == QEvent.Type.KeyPress:
            index = self.cards.index(watched)
            key = event.key()

            if self.orientation == "horizontal" and key in (
                Qt.Key.Key_Right, Qt.Key.Key_Left
            ):
                self.focus_card(index + (1 if key == Qt.Key.Key_Right else -1))
            elif self.orientation == "vertical" and key in (
                Qt.Key.Key_Down, Qt.Key.Key_Up
            ):
                self.focus_card(index + (1 if key == Qt.Key.Key_Down else -1))
            elif key == Qt.Key.Key_Home:
                self.focus_card(0)
            elif key == Qt.Key.Key_End:
                self.focus_card(len(self.cards) - 1)
            else:
                return super().eventFilter(watched, event)

            event.accept()
            return True

        return super().eventFilter(watched, event)
