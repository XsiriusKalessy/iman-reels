"""Regla de color 60/30/10: reparto de los colores de la marca, subtítulos y efecto «paleta»."""

from iman import brand, colores, packfx
from iman.captions import STYLES, build_ass, rgb
from iman.effects import WordClock
from iman.models import Word


def test_reparto_of_a_gold_and_black_brand():
    # Oro y negro, con los tonos que salen del logo: el oro es el acento, el negro la base.
    r = colores.reparto(["#E5C24D", "#000000", "#000000", "#E5C24D", "#F6E3A1", "#6E5410", "#F5EFE0"])
    assert r.acento == "#E5C24D" and r.dominante == "#000000"
    assert r.secundario not in (r.acento, r.dominante)
    # Un principal apagado no hace de acento si hay otro color que salta más.
    assert colores.reparto(["#1A1A1A", "#E63946"]).acento == "#E63946"
    # Marca en blanco y negro: el acento lo pone Imán; sin colores, también.
    assert colores.reparto(["#000000", "#FFFFFF"]).acento == colores.IMAN_RED
    assert colores.reparto([]).acento == colores.IMAN_RED


def test_keywords_are_limited_to_one_in_ten():
    assert colores.limit_keywords([5, 9, 2, 5, 30, 41], 40) == [5, 9, 2, 30]
    assert colores.limit_keywords([3, 4, 5], 6) == [3]  # al menos una
    assert colores.limit_keywords([], 50) == []


def test_brand_rule_in_captions():
    b = brand.Brand(primary="#E5C24D", secondary="#000000", palette=["#3FA7D6"])
    s = brand.apply(STYLES["impacto"], b)
    assert s.accent == rgb("#E5C24D") and s.active == rgb("#3FA7D6") and len(s.reparto) == 3
    words = [Word(t, i * 0.4, i * 0.4 + 0.35) for i, t in enumerate("me voy a japón con treinta personas".split())]
    ass = build_ass(words, s, 4.0, "", {3})
    assert rgb("#3FA7D6") in ass  # la palabra que se dice, en el secundario
    keyword = [ln for ln in ass.splitlines() if "JAPÓN" in ln]
    assert keyword and all("\\c" + rgb("#E5C24D") + "&}JAPÓN" in ln for ln in keyword)  # la clave, siempre en acento
    # Secundario negro (no se lee con borde negro) o casi blanco (no se distingue): un tono claro del acento.
    s2 = brand.apply(STYLES["impacto"], brand.Brand(primary="#E5C24D", secondary="#000000"))
    assert s2.active == rgb(colores.mix("#E5C24D", "#FFFFFF", 0.35))
    s3 = brand.apply(STYLES["impacto"], brand.Brand(primary="#E5C24D", secondary="#F5EFE0"))
    assert s3.active not in (rgb("#F5EFE0"), rgb("#FFFFFF"), rgb("#E5C24D"))
    # Sin la regla, como antes: la palabra activa en el color principal.
    off = brand.apply(STYLES["impacto"], brand.Brand(primary="#E5C24D", secondary="#000000", regla_color=False))
    assert off.active == "" and off.accent == rgb("#E5C24D")


def _clock():
    words = [Word(f"w{i}", i * 0.5, i * 0.5 + 0.4) for i in range(30)]
    return WordClock(words, list(range(30)))


def test_paleta_effect():
    style = brand.apply(STYLES["impacto"], brand.Brand(primary="#E5C24D", secondary="#000000"))
    # Sin texto: la paleta de la marca con sus códigos, y al final la barra resumen.
    lines, win = packfx.paleta_events({"type": "paleta", "word": 2, "until_word": 14}, _clock(), style, 15.0)
    assert win and any("HEX #E5C24D" in ln for ln in lines) and sum("60%" in ln for ln in lines) == 1
    # Partes con cifras: la más pequeña se lleva el acento y entra la última con rebote.
    fx = {"type": "paleta", "word": 2, "text": "Vuelo: 60 %|Hotel: 30 %|Seguro: 10 %", "title": "Tu presupuesto"}
    lines, win = packfx.paleta_events(fx, _clock(), style, 15.0)
    seguro = [ln for ln in lines if "\\fscx72" in ln]
    assert win and len(seguro) == 1 and rgb("#E5C24D") in seguro[0]
    assert any("Tu presupuesto" in ln for ln in lines)
    rows = packfx._paleta_rows("Negro #000000|Oro #E5C24D|Crema #F5EFE0", list(style.reparto))
    assert [r[1] for r in rows] == ["#000000", "#E5C24D", "#F5EFE0"] and [round(r[2], 1) for r in rows] == [0.6, 0.3, 0.1]
    assert packfx.paleta_events({**fx, "text": "solo uno: 5"}, _clock(), style, 15.0) == ([], None)
    assert "paleta" in packfx.PACK_BUILDERS
