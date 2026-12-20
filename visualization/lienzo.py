"""Primitivas vectoriales para compartir las láminas entre Tk y ReportLab."""
from copy import copy
from functools import lru_cache

from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth


@lru_cache(maxsize=256)
def _color(hexadecimal):
    return HexColor(hexadecimal)


class Lienzo:
    """Coordenadas desde arriba a la izquierda. Mantiene las proporciones al escalar."""

    def __init__(self, c, x, y, w, h, pdf=True, alto=540):
        self.c = c
        self.pdf = pdf
        self.escala = min(w / 1000, h / alto)
        self.x = x + (w - 1000 * self.escala) / 2
        self.y = y + (h + (1 if pdf else -1) * alto * self.escala) / 2

    def _xy(self, x, y):
        return self.x + x * self.escala, self.y + (-y if self.pdf else y) * self.escala

    def sub(self, x, y, factor):
        """Lienzo para un detalle contenido en el actual, con escala relativa."""
        detalle = copy(self)
        detalle.x, detalle.y = self._xy(x, y)
        detalle.escala *= factor
        return detalle

    def _estilo(self, fill, stroke, width):
        if not self.pdf:
            return dict(fill=fill or "", outline=stroke or "", width=max(1, width * self.escala))
        if fill:
            self.c.setFillColor(_color(fill))
        if stroke:
            self.c.setStrokeColor(_color(stroke))
            self.c.setLineWidth(width * self.escala)
        return dict(fill=int(bool(fill)), stroke=int(bool(stroke)))

    def rect(self, x, y, w, h, fill, stroke=None, width=1):
        estilo = self._estilo(fill, stroke, width)
        if self.pdf:
            self.c.rect(*self._xy(x, y + h), w * self.escala, h * self.escala, **estilo)
        else:
            self.c.create_rectangle(*self._xy(x, y), *self._xy(x + w, y + h), **estilo)

    def oval(self, cx, cy, rx, ry, fill, stroke=None, width=1):
        estilo = self._estilo(fill, stroke, width)
        x, y = self._xy(cx, cy)
        dx, dy = rx * self.escala, ry * self.escala
        dibujar = self.c.ellipse if self.pdf else self.c.create_oval
        dibujar(x - dx, y - dy, x + dx, y + dy, **estilo)

    def _trazo(self, puntos, fill, stroke, width, cerrar):
        if len(puntos) < 2:
            return
        coords = [self._xy(x, y) for x, y in puntos]
        estilo = self._estilo(fill, stroke, width)
        if self.pdf:
            path = self.c.beginPath()
            path.moveTo(*coords[0])
            for punto in coords[1:]:
                path.lineTo(*punto)
            if cerrar:
                path.close()
            self.c.drawPath(path, **estilo)
        elif cerrar:
            self.c.create_polygon(coords, **estilo)
        else:
            self.c.create_line(coords, fill=stroke, width=estilo["width"], joinstyle="round")

    def poly(self, puntos, fill, stroke=None, width=1):
        self._trazo(puntos, fill, stroke, width, True)

    def line(self, puntos, color, width=1):
        self._trazo(puntos, None, color, width, False)

    def text(self, x, y, text, size=12, color="#17344D", bold=False, anchor="center", max_width=None):
        text = str(text)
        if not text:
            return
        font = "Helvetica-Bold" if bold else "Helvetica"
        if max_width is not None:
            ancho = stringWidth(text, font, size)
            if ancho > max_width:
                size = max(size * 0.78, size * max_width / ancho)
                if stringWidth(text, font, size) > max_width:
                    while text and stringWidth(text + "…", font, size) > max_width:
                        text = text[:-1]
                    text += "…"
        tx, ty = self._xy(x, y)
        px = size * self.escala
        if self.pdf:
            self.c.setFillColor(_color(color))
            self.c.setFont(font, px)
            escribir = {"center": self.c.drawCentredString, "w": self.c.drawString,
                        "e": self.c.drawRightString}[anchor]
            escribir(tx, ty - px * 0.34, text)
        else:
            # Tamaño negativo = píxeles. Evita depender de los DPI de cada monitor.
            fuente = ("Arial", -max(1, round(px)), "bold" if bold else "normal")
            self.c.create_text(tx, ty, text=text, fill=color, font=fuente, anchor=anchor)
