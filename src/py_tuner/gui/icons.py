"""Los íconos de los botones: el tono (un altavoz), el diapasón y la configuración (una rueda dentada).

Son dibujos propios en SVG, de 24 por 24, que se pintan con el color del texto de la paleta: siguen el tema
claro u oscuro del escritorio. La versión para Android tiene los mismos trazos.
"""

from __future__ import annotations

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

# Los trazos, con {color} en lugar del color
SVG = {
    # un altavoz y dos ondas
    "tone": ('<path d="M3 9h4l5-4v14l-5-4H3z" fill="{color}"/>'
             '<path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9.5 9.5 0 0 1 0 13" fill="none" stroke="{color}" '
             'stroke-width="2" stroke-linecap="round"/>'),
    # el diapasón: dos ramas que se juntan en una curva, y el mango
    "fork": ('<path d="M8 2v8.5a4 4 0 0 0 8 0V2M12 14.5V22" fill="none" stroke="{color}" stroke-width="2.4" '
             'stroke-linecap="round"/>'),
    # una rueda dentada de ocho dientes, con su agujero
    "settings": ('<path fill-rule="evenodd" fill="{color}" d="M19.21 9.02 L19.70 10.78 L22.44 10.85 L22.44 13.15 L19.70 13.22 L19.21 14.98 L18.31 16.58 L20.19 18.57 L18.57 20.19 L16.58 18.31 L14.98 19.21 L13.22 19.70 L13.15 22.44 L10.85 22.44 L10.78 19.70 L9.02 19.21 L7.42 18.31 L5.43 20.19 L3.81 18.57 L5.69 16.58 L4.79 14.98 L4.30 13.22 L1.56 13.15 L1.56 10.85 L4.30 10.78 L4.79 9.02 L5.69 7.42 L3.81 5.43 L5.43 3.81 L7.42 5.69 L9.02 4.79 L10.78 4.30 L10.85 1.56 L13.15 1.56 L13.22 4.30 L14.98 4.79 L16.58 5.69 L18.57 3.81 L20.19 5.43 L18.31 7.42 Z '
                 'M15 12a3 3 0 1 0 -6 0a3 3 0 1 0 6 0Z"/>'),
}


def svg(name: str, color: str) -> str:
    """The whole SVG of the icon NAME, drawn in COLOR (#rrggbb)."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
            + SVG[name].format(color=color) + "</svg>")


def icon(name: str, color: QColor, size: int = 48) -> QIcon:
    """The icon NAME in COLOR, as a QIcon (drawn at SIZE pixels, sharp on a dense screen too)."""
    renderer = QSvgRenderer(QByteArray(svg(name, color.name()).encode()))
    pix = QPixmap(QSize(size, size))
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    renderer.render(painter)
    painter.end()
    return QIcon(pix)
