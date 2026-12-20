"""Láminas de la estación de medición de ductos y del tablero eléctrico."""

from math import cos, radians, sin


TINTA = "#102E46"
ACERO = "#234863"
GRIS = "#52758A"
BORDE = "#B1C6D0"
CLARO = "#DBE8EE"
PAPEL = "#F1F6F9"
BLANCO = "#FFFFFF"
VERDE = "#008476"
NARANJA = "#DC603C"
LCD = "#9EF2D5"


def _leer(app, etapa, punto, campo):
    """Consultar la lectura guardada sin crear variables al redibujar la guía."""
    if etapa and punto:
        var = app.vars.get(f"{etapa}_{punto}_{campo}")
        if var is not None:
            return var.get().strip()
    return ""


def _tornillo(p, x, y, r=3):
    p.oval(x, y, r, r, CLARO, GRIS, 0.9)
    p.line([(x - 0.62*r, y + 0.62*r), (x + 0.62*r, y - 0.62*r)], GRIS, 0.9)


def _placa(p, x, y, w, h, fondo):
    p.rect(x+4, y+5, w, h, "#A1B5BE")
    p.rect(x, y, w, h, fondo, ACERO, 1.5)
    p.line([(x+2, y+h-2), (x+2, y+2), (x+w-2, y+2)], BLANCO, 1.5)
    p.line([(x+w-2, y+3), (x+w-2, y+h-2), (x+3, y+h-2)], BORDE, 2)
    for cx in (x+9, x+w-9):
        for cy in (y+9, y+h-9):
            _tornillo(p, cx, cy)


def _registro(p, app, etapa, nombres, titulo, columnas):
    """Una ficha amplia para un punto o tabla comparativa para varios."""
    p.rect(20, 357, 5, 17, VERDE)
    p.text(36, 366, titulo if etapa else "Puntos de medición", 15, TINTA, True, "w")
    n = len(nombres)
    if not etapa or not n:
        # La guía de edición puede no tener nombres todavía.
        p.line([(20, 386), (980, 386)], BORDE)
        for i, nombre in enumerate(nombres[:16]):
            x, y = 26 + (i % 4)*240, 406 + (i // 4)*32
            p.text(x, y, nombre, 14, ACERO, True, "w", 222)
        if n > 16:
            p.text(980, 366, f"Primeros 16 de {n}", 13, GRIS, False, "e")
        return
    if n == 1:
        for i, (rotulo, campo) in enumerate(columnas):
            x, y = 20 + (i % 4)*240, 387 + (i // 4)*66
            p.rect(x, y, 238, 64, PAPEL if i < 4 else "#E7F0F4")
            p.text(x+14, y+17, rotulo, 13, GRIS, False, "w", 210)
            dato = _leer(app, etapa, nombres[0], campo) or "—"
            p.text(x+14, y+43, dato, 20, TINTA, True, "w", 210)
        return

    # Ocho columnas más el nombre, con unidades en la cabecera.
    max_filas = 5
    if n > max_filas:
        p.text(980, 366, f"Primeros {max_filas} de {n} puntos", 13, GRIS, False, "e")
    alto = min(40, 104 / min(n, max_filas))
    p.rect(20, 386, 960, 27, ACERO)
    p.text(30, 399, "Punto", 13, BLANCO, True, "w")
    for i, (rotulo, _) in enumerate(columnas):
        p.text(245+i*104, 399, rotulo, 12, BLANCO, True, "e", 96)
    for j, nombre in enumerate(nombres[:max_filas]):
        y = 413 + j*alto
        p.rect(20, y, 960, alto, PAPEL if j % 2 == 0 else BLANCO)
        p.text(30, y+alto/2, nombre, 13, TINTA, True, "w", 110)
        for i, (_, campo) in enumerate(columnas):
            dato = _leer(app, etapa, nombre, campo) or "—"
            p.text(245+i*104, y+alto/2, dato, 13, ACERO, False, "e", 97)
    p.line([(20, y+alto), (980, y+alto)], BORDE)


def _tubo(p, x, y, ancho, radio):
    # Capas de luz de una superficie cilíndrica de acero satinado.
    tonos = [(0, GRIS), (0.09, "#91ADBC"), (0.22, "#CADBE3"), (0.30, "#F4FAFD"),
             (0.39, "#DDEAF0"), (0.56, "#A5BFCB"), (0.77, "#7693A5"), (0.91, GRIS)]
    for t, color in tonos:
        p.rect(x, y-radio+2*radio*t, ancho, 2*radio*(1-t), color)
    p.rect(x, y-radio, ancho, 2*radio, None, ACERO, 1.3)


def _brida(p, x):
    for dy in (-40, -31, 31, 40):
        p.rect(x-17, 229+dy, 34, 6, ACERO)
        for dx in (-18, 12):
            p.rect(x+dx, 228+dy, 6, 8, GRIS, TINTA)
    for dx in (-11, 2):
        _tubo(p, x+dx, 232, 9, 45)
    p.rect(x-2, 193, 4, 78, TINTA)


def _instrumento(p, x, etiqueta, unidad, lectura):
    p.rect(x-5, 165, 10, 42, GRIS, ACERO)
    p.rect(x-1, 165, 4, 42, CLARO)
    for y in (185, 193):
        p.rect(x-10, y, 20, 6, BORDE, ACERO)
    p.oval(x+2, 144, 44, 44, BORDE)
    p.oval(x, 140, 44, 44, ACERO, TINTA, 1.5)
    p.oval(x, 140, 40, 40, CLARO, BLANCO)
    p.oval(x, 140, 36.5, 36.5, BLANCO, GRIS)
    for a in range(210, 331, 10):
        ca, sa = cos(radians(a)), sin(radians(a))
        r = 27 if a % 30 == 0 else 30
        p.line([(x+r*ca, 140+r*sa), (x+33*ca, 140+33*sa)], GRIS, 1.3)
    p.text(x, 138, lectura or "—", 17, TINTA, True, "center", 61)
    p.text(x, 157, unidad, 12, VERDE, True)
    p.text(x, 77, etiqueta, 13, ACERO, True)


def _valvula(p, x):
    p.rect(x-6, 140, 12, 70, GRIS, TINTA)
    p.rect(x-4, 140, 4, 70, CLARO)
    for y in range(149, 180, 5):
        p.line([(x-6, y+3), (x+6, y)], ACERO)
    p.poly([(x-31, 204), (x-23, 181), (x+23, 181), (x+31, 204)], VERDE, ACERO)
    p.rect(x-27, 177, 54, 9, "#4AAEA2", ACERO)
    p.oval(x, 232, 47, 44, "#005951", TINTA, 1.6)
    p.oval(x-3, 226, 41, 35, VERDE)
    p.oval(x, 232, 31, 31, "#4AAEA2", ACERO)
    p.oval(x, 232, 24, 24, "#006E63", ACERO)
    for i in range(8):
        a = radians(i*45)
        _tornillo(p, x+28*cos(a), 232+28*sin(a), 2.5)
    # Volante de maniobra, en perspectiva.
    p.oval(x, 135, 48, 12, None, "#8B352B", 6)
    p.oval(x, 132, 48, 12, None, NARANJA, 5)
    for dx, dy in ((44, 0), (22, 10), (-22, 10)):
        p.line([(x-dx, 132-dy), (x+dx, 132+dy)], NARANJA, 3)
    p.oval(x, 132, 9, 5, GRIS, TINTA)
    p.text(x, 77, "Válvula de corte", 13, ACERO, True)


def dibujar_ducto(p, app, etapa, nombres):
    """Ducto en corte, con instrumentación del primer tramo y registro por tramo."""
    nombres = list(nombres or ())
    tramo = nombres[0] if nombres else ""

    def dato(campo):
        return _leer(app, etapa, tramo, campo)

    producto = dato("prod_name")
    color = app.get_prod_color(tramo, etapa)[0] if producto else PAPEL
    p.rect(20, 58, 960, 263, PAPEL)
    p.rect(20, 321, 960, 10, CLARO)
    p.line([(20, 321), (980, 321)], BORDE)
    p.oval(520, 319, 432, 7, "#C7D9E2")
    # Soportes con cartelas y pernos de anclaje.
    for x in (289, 687):
        p.poly([(x-24, 261), (x-40, 312), (x+40, 312), (x+24, 261)], BORDE, GRIS)
        p.rect(x-9, 262, 18, 51, GRIS, ACERO)
        p.rect(x-4, 262, 8, 51, CLARO)
        p.rect(x-45, 310, 90, 10, GRIS, ACERO)
        p.rect(x-44, 311, 88, 3, CLARO)
        for dx in (-33, 33):
            p.rect(x+dx-4, 305, 8, 5, GRIS, ACERO)
    _tubo(p, 58, 232, 886, 34)
    p.oval(944, 232, 11, 34, BORDE, ACERO)
    p.oval(944, 232, 8, 28, GRIS, ACERO)
    # Corte longitudinal. El color del producto sigue la ficha.
    p.poly([(71, 213), (261, 213), (236, 251), (71, 251)], color, ACERO, 1.4)
    caudal = app.parse_float(dato("caudal_mh"))
    if caudal:
        # El sentido de las flechas sigue el signo del caudal registrado.
        sentido = 1 if caudal > 0 else -1
        trazo = BLANCO if app.contrast_text(color) == BLANCO else TINTA
        for cx in (161, 186, 211):
            p.line([(cx-5*sentido, 224), (cx+5*sentido, 232),
                    (cx-5*sentido, 240)], trazo, 2.6)
    p.oval(58, 232, 16, 34, "#AEC6D2", ACERO, 1.5)
    p.oval(58, 232, 12, 29, ACERO, BLANCO)
    p.oval(58, 232, 9, 25, color, TINTA)
    p.line([(117, 221), (117, 155), (44, 155)], GRIS, 1.2)
    p.oval(117, 221, 3, 3, TINTA, BLANCO)
    p.text(44, 107, "Producto", 13, GRIS, True, "w")
    p.text(44, 134, producto or "—", 16, TINTA, True, "w", 170)
    if dato("pig_diam"):
        p.text(45, 293, "Diámetro nominal   " + dato("pig_diam") + " pulg", 13, ACERO, True, "w", 215)

    for x in (366, 569, 780, 905):
        _brida(p, x)
    _instrumento(p, 282, "Presión de línea", "kPa", dato("P_lin"))
    _instrumento(p, 660, "Temperatura de línea", "°C", dato("T_lin"))
    _valvula(p, 842)

    # Cuerpo del caudalímetro y transmisor.
    _tubo(p, 380, 232, 175, 39)
    p.rect(391, 210, 152, 44, ACERO, TINTA)
    p.text(467, 232, tramo, 15, BLANCO, True, "center", 131)
    p.rect(453, 165, 28, 28, BORDE, ACERO)
    p.rect(456, 165, 8, 28, BLANCO)
    _placa(p, 372, 88, 190, 85, "#CDDDE5")
    p.rect(384, 101, 166, 59, TINTA, GRIS, 2)
    p.text(467, 120, "CAUDAL    m³/h", 12, BLANCO, True)
    p.text(467, 143, dato("caudal_mh") or "—", 21, LCD, True, "center", 148)
    if dato("Z"):
        p.text(467, 296, "Factor Z    " + dato("Z"), 14, ACERO, True, "center", 236)
    _registro(p, app, etapa, nombres, "Lecturas por tramo", (
        ("Producto", "prod_name"), ("Inicio (m³)", "cont_ini"), ("Fin (m³)", "cont_fin"),
        ("Vol. línea (m³)", "vol_linea"), ("Caudal (m³/h)", "caudal_mh"),
        ("Vol. base (m³)", "vol_base"), ("Coriolis (kg/h)", "coriolis_kgh"), ("Masa (kg)", "masa_coriolis"),
    ))


def _protecciones(p):
    # Seccionador con mando común, bornes y conexiones a la canaleta.
    p.poly([(70, 140), (96, 94), (122, 140)], "#F8C745", TINTA, 2)
    p.poly([(96, 105), (86, 122), (95, 122), (91, 134),
            (106, 116), (97, 116), (103, 105)], TINTA)
    for y in range(104, 140, 7):
        p.rect(137, y, 72, 3, GRIS)
        p.rect(137, y+3, 72, 1, BLANCO)
    for i, color in enumerate((NARANJA, TINTA, GRIS)):
        x = 77 + i*44
        p.line([(x+20, 197), (x+20, 310)], ACERO, 8)
        p.line([(x+20, 197), (x+20, 310)], color, 5)
        p.rect(x+2, 154, 40, 129, GRIS)
        p.rect(x, 152, 40, 127, BLANCO, GRIS)
        for y in (169, 263):
            p.oval(x+20, y, 10, 10, ACERO)
            _tornillo(p, x+20, y, 7)
        p.rect(x+7, 187, 26, 4, color)
        p.rect(x+7, 201, 26, 41, ACERO)
    p.rect(92, 215, 108, 18, GRIS, TINTA)
    p.rect(88, 211, 108, 17, ACERO, TINTA)
    for y in (214, 218, 222):
        p.line([(94, y), (190, y)], GRIS, 1.2)


def _medidor(p, nombre, dato):
    _placa(p, 251, 86, 374, 209, "#FAFCFD")
    p.rect(269, 99, 338, 28, ACERO)
    p.text(438, 113, nombre, 15, BLANCO, True, "center", 318)
    p.rect(269, 136, 338, 108, TINTA, GRIS, 2)
    p.line([(285, 190), (591, 190)], "#36556A")
    for y, texto, campo, unidad in ((164, "Activa", "el_kwh_act", "kWh"),
                                     (215, "Reactiva", "el_kwh_rea", "")):
        p.text(285, y, texto, 14, BLANCO, True, "w")
        p.text(539, y, dato(campo) or "—", 24, LCD, True, "e", 180)
        p.text(591, y, unidad, 14, LCD, False, "e")
    for x in (292, 324, 356):
        p.oval(x, 267, 10, 10, ACERO, TINTA)
        p.oval(x, 265, 9, 9, GRIS, ACERO)
    p.poly([(287, 267), (292, 262), (297, 267)], BLANCO)
    p.poly([(319, 263), (324, 268), (329, 263)], BLANCO)
    p.line([(352, 265), (355, 268), (361, 262)], BLANCO, 1.5)
    p.text(592, 266, "Cte. del medidor    " + (dato("el_const") or "—"),
           14, ACERO, True, "e", 206)


def dibujar_electrica(p, app, etapa, nombres):
    """Esquema del primer medidor y lecturas de todos los puntos de medición."""
    nombres = list(nombres or ())
    punto = nombres[0] if nombres else ""

    def dato(campo):
        return _leer(app, etapa, punto, campo)

    p.rect(20, 58, 960, 281, PAPEL)
    p.poly([(42, 77), (956, 77), (969, 87), (969, 328), (53, 328), (42, 319)], BORDE)
    _placa(p, 39, 68, 915, 249, "#C7D8E1")
    for x in (60, 222, 641, 915):
        p.rect(x, 83, 10, 214, "#A3BCC9", GRIS)
        for y in range(90, 294, 8):
            p.line([(x+2, y), (x+8, y)], GRIS)
    _protecciones(p)
    for i, color in enumerate((VERDE, NARANJA, ACERO, GRIS)):
        x = 411 + 17*i
        p.line([(x, 268), (x, 310)], color, 7)
    _medidor(p, punto, dato)
    # Instrumentación auxiliar vinculada al mismo punto que el display central.
    _placa(p, 667, 86, 230, 209, "#F9FBFC")
    for i, (titulo, campo, unidad) in enumerate((
            ("Tensión", "el_V", "V"), ("Corriente", "el_A", "A"),
            ("Pot. aparente", "el_VA", "VA"), ("Dem. máxima", "el_dem", "kW"),
            ("FP medido", "el_fp_med", ""), ("FP calculado", "el_fp", ""))):
        y = 114 + i*30
        if i:
            p.line([(682, y-15), (882, y-15)], CLARO, 1)
        p.text(684, y, titulo, 13, ACERO, False, "w")
        valor = dato(campo)
        p.text(881, y, (valor+" "+unidad).strip() if valor else "—", 15, VERDE, True, "e", 110)
    p.rect(61, 303, 863, 8, GRIS, ACERO)
    p.line([(61, 304), (924, 304)], CLARO)
    _registro(p, app, etapa, nombres, "Lecturas por medidor", (
        ("Activa inicial", "el_ini_act"), ("Activa final", "el_fin_act"),
        ("Activa (kWh)", "el_kwh_act"),
        ("Tensión (V)", "el_V") if len(nombres) > 1 else ("Constante", "el_const"),
        ("Reactiva inicial", "el_ini_rea"), ("Reactiva final", "el_fin_rea"),
        ("Reactiva", "el_kwh_rea"),
        ("Corriente (A)", "el_A") if len(nombres) > 1 else ("Fases", "el_fases"),
    ))
