"""Regla de color 60/30/10: cómo reparte Imán los colores de la marca en cada reel.

- 60 % dominante: la base (el propio vídeo y los fondos y textos neutros de la marca).
- 30 % secundario: acompaña (la palabra que se está diciendo en los subtítulos).
- 10 % acento: solo para lo importante (las palabras clave y lo que tiene que saltar a la vista).

Si el acento sale en todas partes deja de destacar, así que las palabras clave se limitan a una de cada diez.
"""

from __future__ import annotations

import colorsys
from dataclasses import dataclass

INK = "#141518"
WHITE = "#FFFFFF"
IMAN_RED = "#FF5547"


@dataclass(frozen=True)
class Reparto:
    dominante: str  # '#RRGGBB'
    secundario: str
    acento: str

    def as_list(self) -> list[str]:
        return [self.dominante, self.secundario, self.acento]


def _rgb(hex6: str) -> tuple[float, float, float]:
    h = hex6.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def _hex(r: float, g: float, b: float) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(v * 255))) for v in (r, g, b))


def luminance(hex6: str) -> float:
    r, g, b = _rgb(hex6)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _hls(hex6: str) -> tuple[float, float, float]:
    return colorsys.rgb_to_hls(*_rgb(hex6))


def vivid(hex6: str) -> float:
    """Cuánto «salta» un color: saturado y ni casi negro ni casi blanco."""
    _, l, s = _hls(hex6)
    return s * (1 - abs(l - 0.55) * 1.6) if 0.12 < l < 0.92 else 0.0


def distance(a: str, b: str) -> float:
    return sum((x - y) ** 2 for x, y in zip(_rgb(a), _rgb(b))) ** 0.5 * 255


def mix(a: str, b: str, k: float) -> str:
    """a mezclado con b (k = cuánto de b)."""
    return _hex(*(x + (y - x) * k for x, y in zip(_rgb(a), _rgb(b))))


def reparto(colors: list[str]) -> Reparto:
    """Reparte los colores de la marca (los primeros mandan) en dominante, secundario y acento."""
    from .brand import is_hex

    seen: list[str] = []
    for c in colors:
        if c and is_hex(c) and all(distance(c, s) > 40 for s in seen):
            seen.append(c.upper())
    if not seen:
        return Reparto(INK, mix(IMAN_RED, WHITE, 0.35), IMAN_RED)
    # Acento: el color de marca que más salta (el principal si salta lo bastante).
    acento = seen[0] if vivid(seen[0]) >= 0.35 else max(seen, key=vivid)
    if vivid(acento) < 0.2:
        acento = IMAN_RED  # marca en blanco y negro: el acento lo pone Imán
    rest = [c for c in seen if c != acento]
    # Dominante: el más neutro (oscuro, claro o poco saturado), que sirve de base.
    neutros = [c for c in rest if vivid(c) < 0.25]
    dominante = min(neutros, key=lambda c: (vivid(c), -abs(luminance(c) - 0.5))) if neutros else INK
    rest = [c for c in rest if c != dominante]
    # Secundario: el que mejor se distingue de los otros dos; si no hay, un tono suave del acento.
    rest = [c for c in rest if distance(c, acento) > 60 and distance(c, dominante) > 60]
    if rest:
        secundario = max(rest, key=lambda c: min(distance(c, acento), distance(c, dominante)))
    else:
        secundario = mix(acento, WHITE if luminance(dominante) < 0.5 else INK, 0.35)
    return Reparto(dominante, secundario, acento)


def legible_sobre_video(hex6: str, acento: str) -> str:
    """Color para la palabra activa de los subtítulos (letra con borde negro sobre el vídeo).

    Si el secundario es muy oscuro no se leería, y si es casi blanco no se distingue del resto del texto:
    entonces se usa un tono claro del acento.
    """
    return hex6 if luminance(hex6) >= 0.45 and distance(hex6, WHITE) > 60 else mix(acento, WHITE, 0.35)


def limit_keywords(emphasis: list[int], n_words: int) -> list[int]:
    """Como mucho una palabra clave de cada diez (al menos una), en el orden en que las eligió la IA."""
    keep = max(1, round(n_words / 10))
    out: list[int] = []
    for i in emphasis:
        if i not in out:
            out.append(i)
        if len(out) == keep:
            break
    return out
