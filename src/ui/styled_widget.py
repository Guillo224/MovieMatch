from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QStyle, QStyleOption, QWidget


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