from PyQt6.QtWidgets import QWidget, QStyle, QStyleOption
from PyQt6.QtGui import QPainter


class StyledWidget(QWidget):
    """Base widget supporting custom stylesheet rendering."""

    def paintEvent(self, event):
        option = QStyleOption()
        option.initFrom(self)

        painter = QPainter(self)

        self.style().drawPrimitive(
            QStyle.PrimitiveElement.PE_Widget,
            option,
            painter,
            self,
        )