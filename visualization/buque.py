"""Perfil de carga y corte de popa. Coordenadas de la lámina en 1000 × 258."""
import math

AZUL = "#102E46"
ACERO = "#52758A"
CLARO = "#DBE8EE"
BLANCO = "#FFFFFF"
VERDE = "#00796E"
ROJO = "#BE4838"
MAR = "#CBE8ED"
AGUA = "#178EC2"


def _recortar(puntos, altura):
    """Parte de un polígono por debajo del plano de líquido."""
    salida = []
    x0, y0 = puntos[-1]
    for x, y in puntos:
        if (y0 < altura) != (y < altura):
            salida.append((x0 + (x - x0) * (altura - y0) / (y - y0), altura))
        if y >= altura:
            salida.append((x, y))
        x0, y0 = x, y
    return salida


def _mar(p, inicio, fin, nivel_a, nivel_b):
    p.poly([(inicio, nivel_a), (fin, nivel_b), (fin, 184), (inicio, 184)], MAR)
    p.line([(inicio, nivel_a), (fin, nivel_b)], "#429CAF", 1.2)
    for i in range(int((fin - inicio) / 32)):
        x = inicio + 32 * i
        for j in range(3):
            y = 181 - j * 8 - (i * 7 + j * 5) % 6
            if y > max(nivel_a, nivel_b):
                p.line([(x + j * 3, y), (x + 16 + j * 4, y)], BLANCO, 1.2)


def _casco(p, barcaza):
    if barcaza:
        borde = [(22, 101), (779, 101), (779, 126), (746, 168),
                 (724, 175), (75, 175), (55, 168), (22, 126)]
    else:
        # Espejo de popa, castillo, roda lanzada, bulbo y bovedilla.
        borde = [(23, 98), (135, 101), (677, 101), (704, 92), (778, 88),
                 (775, 99), (754, 136), (751, 146), (753, 153),
                 (764, 156), (767, 160), (765, 165), (755, 171),
                 (727, 175), (97, 175), (83, 172), (67, 160),
                 (58, 149), (32, 140), (25, 131)]
        p.rect(35, 138, 4, 30, AZUL)
        p.poly([(30, 146), (40, 147), (40, 169), (29, 173)], "#863A36", AZUL)
        p.line([(48, 160), (90, 160)], AZUL, 4)
        for signo in (1, -1):
            p.oval(50 + signo * 1.8, 160 - signo * 6, 3, 7, "#C8923C", "#896025")
        p.oval(50, 160, 4, 3, "#F5C65B", AZUL)
    p.poly(borde, AZUL)
    p.poly(_recortar(borde, 144), ROJO)
    p.poly(_recortar(borde, 167), "#913B37")
    p.poly(borde, None, "#0D293B", 1.4)
    p.line([(55, 144), (751 if not barcaza else 764, 144)], "#FFF3DA", 1.4)
    p.line([(27, 105), (697, 105)], "#496377", 1.2)
    if not barcaza:
        p.line([(693, 101), (705, 97), (775, 93)], "#8FB1BA", 1.3)
        p.oval(743, 108, 4.2, 3, "#061D2E", ACERO)
        p.line([(743, 110), (740, 122)], CLARO, 1.6)
        p.line([(735, 116), (736, 121), (740, 123), (745, 122), (748, 118)], CLARO, 1.6)
        p.line([(710, 91), (710, 53), (713, 91)], AZUL, 1.5)
        p.line([(709, 60), (749, 89)], ACERO, 0.8)
        p.line([(701, 64), (721, 64)], AZUL, 1.7)
        p.oval(710, 51, 2, 2, "#DC603C")
        for x in range(718, 776, 8):
            p.line([(x, 92 - (x - 718) / 16), (x, 85 - (x - 718) / 16)], ACERO)
        p.line([(718, 85), (774, 81.5)], ACERO)
    # Marcas de calado y disco de francobordo.
    for x in (94, 724):
        for i in range(9):
            p.line([(x, 128 + i * 5), (x + (6 if i % 2 == 0 else 3), 128 + i * 5)], "#F4F8FA")
    p.oval(114, 136, 5, 5, None, BLANCO)
    p.line([(105, 136), (123, 136)], BLANCO, 1.1)


def _puente(p, barcaza):
    if barcaza:
        p.rect(47, 79, 75, 21, CLARO, ACERO)
        p.rect(54, 65, 54, 14, "#F8FCFD", ACERO)
        for x in range(58, 107, 10):
            p.rect(x, 68, 7, 6, "#24647C")
        p.line([(49, 64), (113, 64)], AZUL, 3)
        p.line([(77, 64), (77, 47)], ACERO, 2)
        p.oval(77, 46, 2, 2, ROJO)
        return
    # Chimenea, acomodación, puente acristalado, antenas y bote de rescate.
    p.poly([(43, 93), (38, 49), (57, 49), (69, 93)], "#C74A34", AZUL, 1.3)
    p.poly([(39, 57), (38, 47), (57, 47), (60, 57)], AZUL)
    p.poly([(41, 71), (40, 65), (62, 65), (64, 71)], "#FFDEAF")
    for i in range(3):
        x = 57 + 8 * i
        y = 85 - i * 13
        p.rect(x, y, 84 - i * 8, 14, "#F5FAFC", ACERO)
        p.rect(x, y, 10, 13, "#C3D6DF")
        p.rect(x - 3, y - 1, 89 - i * 8, 2.3, "#567887")
        for wx in range(x + 15, 137, 10):
            p.rect(wx, y + 4, 5, 4, "#32627E")
    p.poly([(72, 59), (66, 46), (150, 46), (144, 59)], "#DCE8EF", ACERO)
    p.line([(63, 45), (152, 45)], AZUL, 2.6)
    for x in range(73, 141, 9):
        p.rect(x, 48, 7, 6, "#216081")
        p.line([(x, 49), (x + 7, 49)], "#85C7DB")
    p.line([(114, 44), (118, 19), (122, 44)], ACERO, 2)
    for x, y, ancho in ((118, 27, 10), (118, 36, 14), (142, 34, 7)):
        p.line([(x - ancho, y), (x + ancho, y)], AZUL, 1.8)
    p.line([(142, 45), (142, 28)], AZUL, 1.5)
    p.oval(118, 18, 2, 2, ROJO)
    p.oval(82, 40, 4.5, 5, BLANCO, ACERO)
    p.line([(118, 23), (60, 43), (60, 50)], ACERO, 0.7)
    p.poly([(36, 86), (40, 80), (59, 80), (66, 86), (61, 92), (42, 92)], "#E9692B", AZUL)
    p.line([(40, 86), (63, 86)], "#FFCF7E", 1.5)


def _cubierta(p, centros):
    # Tuberías, tapas, barandas y dos grúas de manguera.
    for x in centros:
        p.rect(x - 8, 94, 16, 7, "#B8CBD6", ACERO)
        p.line([(x - 10, 94), (x + 10, 94)], AZUL, 2)
    for y in (86, 90):
        p.line([(146, y + 9), (155, y), (677, y), (688, y + 8)], ACERO, 2.4)
        p.line([(158, y - 0.9), (678, y - 0.9)], "#AEC6D0", 0.9)
    for x in range(166, 690, 35):
        p.line([(x, 84), (x, 99)], ACERO, 1.5)
    for x in range(365, 437, 12):
        p.rect(x, 79, 5, 16, "#4C7D82", AZUL)
        p.line([(x - 2, 79), (x + 7, 79)], "#D16A35", 3)
    for x, signo in ((325, -1), (482, 1)):
        p.rect(x - 5, 67, 10, 33, "#E3A432", AZUL)
        p.poly([(x, 71), (x + signo * 82, 48), (x + signo * 79, 53), (x, 79)],
               "#F7C154", "#966A27")
        p.line([(x, 71), (x, 50), (x + signo * 81, 48), (x + signo * 81, 72)], ACERO)
        p.oval(x + signo * 81, 73, 1.7, 2.3, AZUL)
        p.rect(x - 7, 66, 14, 7, CLARO, ACERO)
    for x in range(152, 695, 18):
        p.line([(x, 92), (x, 101)], AZUL, 0.9)
    p.line([(151, 92), (692, 92)], AZUL)


def _popa(p, escora, babor, estribor, barcaza, nivel):
    """Corte transversal. La escora se exagera para que se vea sobre el agua."""
    cx = 905
    angulo = math.radians(max(-7, min(7, -(escora or 0) * 6)))
    cos, sen = math.cos(angulo), math.sin(angulo)

    def giro(x, y):
        return cx + x * cos - (y - 139) * sen, 139 + x * sen + (y - 139) * cos

    def forma(puntos, color, borde=None):
        p.poly([giro(x, y) for x, y in puntos], color, borde)

    _mar(p, 815, 995, nivel, nivel)
    p.line([(cx, 35), (cx, 180)], "#ADCAD3", 0.8)
    forma([(-68, 109), (-66, 143), (-62, 158), (-53, 168), (-38, 173),
           (38, 173), (53, 168), (62, 158), (66, 143), (68, 109), (0, 106)], AZUL)
    forma([(-65, 143), (-61, 158), (-52, 168), (-38, 173), (38, 173),
           (52, 168), (61, 158), (65, 143)], ROJO)
    p.line([giro(-64, 142), giro(64, 142)], "#FFDDC5", 1.8)
    p.line([giro(-65, 113), giro(0, 110), giro(65, 113)], ACERO, 1.3)
    for i in range(1 if barcaza else 3):
        y = 107 - i * 12
        dx = 45 - i * 4
        forma([(-dx, y), (-dx, y - 12), (dx, y - 12), (dx, y)], "#EBF3F6", ACERO)
        for x in range(-30, 33, 9):
            forma([(x, y - 8), (x + 5, y - 8), (x + 5, y - 4), (x, y - 4)], "#296783")
    y = 95 if barcaza else 71
    forma([(-40, y), (-53, y - 12), (53, y - 12), (40, y)], "#255776", AZUL)
    for x in range(-39, 45, 7):
        p.line([giro(x, y - 11), giro(x, y - 1)], CLARO, 1.4)
    p.line([giro(-55, y - 13), giro(55, y - 13)], AZUL, 2.6)
    for x, color in ((-52, "#D5493E"), (52, "#009173")):
        p.oval(*giro(x, y - 16), 2.3, 2.3, color)
    p.line([giro(0, y - 14), giro(0, y - 37)], AZUL, 2)
    p.line([giro(-12, y - 26), giro(12, y - 26)], ACERO, 2)
    p.line([(815, nivel), (995, nivel)], "#3B97A8", 1.6)
    for x, lado, dato in ((861, "BABOR", babor), (951, "ESTRIBOR", estribor)):
        p.text(x, 199, lado, 10, ACERO, True)
        p.text(x, 216, _metros(dato), 13, AZUL, True)
    p.line([(820, 228), (990, 228)], CLARO)
    p.text(cx, 242, "Escora   " + _metros(escora, signo=True), 12, VERDE, True)


def _metros(valor, signo=False):
    if valor is None:
        return "—"
    return (f"{valor:+.2f}" if signo else f"{valor:.2f}").replace(".", ",") + " m"


def _lectura(app, etapa, nombre, campo):
    var = app.vars.get(f"{etapa}_{nombre}_{campo}") if etapa else None
    return var.get().strip() if var is not None else ""


def _datos_tanque(app, etapa, nombre, gas):
    """Valores para la ilustración, sin modificar el estado de la medición."""
    def leer(campo):
        return _lectura(app, etapa, nombre, campo)

    nivel = None
    agua = 0
    producto = leer("prod_name")
    if gas:
        liq, vap = leer("vol_liq"), leer("vol_vap")
        vl, vv = app.parse_float(liq), app.parse_float(vap)
        if liq and vap and min(vl, vv) >= 0 and vl + vv > 0:
            nivel = vl / (vl + vv)
        volumen = f"{liq} m³" if liq else ""
    else:
        ref = app.parse_float(leer("alt_ref"))
        vacio = leer("s_corr")
        litros = leer("vol_nat_prod")
        if litros and app.parse_float(litros) == 0:
            nivel = 0
        elif ref > 0 and vacio and app.parse_float(litros) > 0:
            # UTI mide vacío desde la referencia, no altura de líquido.
            nivel = min(1, max(0, 1 - app.parse_float(vacio) / ref))
            agua = min(nivel, max(0, app.parse_float(leer("agua_s_real")) / ref))
        if litros.isdecimal():
            litros = f"{int(litros):,}".replace(",", ".")
        volumen = f"{litros} L" if litros else ""
    return producto, nivel, agua, volumen


def _tanque_gas(p, x, ancho, fraccion, esfera):
    r = min(ancho / 2 - 3, 49)
    if esfera:
        borde = [(x + r * math.cos(a * math.pi / 36), 99 + r * math.sin(a * math.pi / 36))
                 for a in range(72)]
        sup, base = 99 - r, 99 + r
    else:
        r = ancho / 2 - 3
        sup, base = 62, 163
        ch = min(16, r / 3)
        borde = [(x - r, sup + ch), (x - r + ch, sup), (x + r - ch, sup),
                 (x + r, sup + ch), (x + r, base - ch), (x + r - ch, base),
                 (x - r + ch, base), (x - r, base - ch)]
    p.poly(borde, "#ECF4F8", ACERO, 1.7)
    if fraccion:
        h = fraccion
        if esfera:
            # Fracción de volumen de un casquete esférico de altura relativa h.
            minimo, maximo = 0.0, 1.0
            for _ in range(18):
                h = (minimo + maximo) / 2
                if h * h * (3 - 2 * h) < fraccion:
                    minimo = h
                else:
                    maximo = h
        superficie = base - h * (base - sup)
        area = _recortar(borde, superficie)
        if len(area) > 2:
            p.poly(area, "#EE8B44" if esfera else "#94CFC5", ACERO)
    if esfera:
        p.oval(x, 99, r, 0.16 * r, None, ACERO)
        p.oval(x, 99, r * 0.47, r, None, ACERO, 0.8)
    else:
        for dx in (-r * .75, 0, r * .75):
            p.line([(x + dx, sup + 4), (x + dx, base - 4)], "#95B2BC", 1)
    p.rect(x - 4, sup - 5, 8, 5, ACERO, AZUL)
    p.line([(x - 7, sup - 6), (x + 7, sup - 6)], AZUL, 2)


def _tanques(p, app, etapa, tanques, carboneras):
    todos = carboneras + tanques
    if not todos:
        return False
    hay_fraccion = False
    paso = 561 / len(todos)
    centros = [141 + (i + .5) * paso for i in range(len(todos))]
    if not app.es_gasero():
        _cubierta(p, centros)
    for i, (nombre, x) in enumerate(zip(todos, centros)):
        combustible = i < len(carboneras)
        gas = app.es_gasero() and not combustible
        producto, nivel, agua, volumen = _datos_tanque(app, etapa, nombre, gas)
        ancho = paso * .92
        izq = x - ancho / 2
        if gas:
            hay_fraccion |= nivel is not None
            _tanque_gas(p, x, ancho, nivel, "GASERO" in app.get_tipo_medio())
        else:
            p.rect(izq, 109, ancho, 56, "#F2F7FA", AZUL)
            p.rect(izq, 109, ancho, 4, "#C8DAE2")
            p.rect(izq, 109, 2.5, 56, "#C8DAE2")
            if nivel:
                color, borde = app.get_prod_color(nombre, etapa) if producto else app.PROD_COLORS["default"]
                y = 165 - 56 * nivel
                p.rect(izq, y, ancho, 56 * nivel, color)
                p.line([(izq, y), (izq + ancho, y)], borde, 1.3)
                if agua:
                    p.rect(izq, 165 - 56 * agua, ancho, 56 * agua, AGUA)
            for j in range(1, 4):
                p.line([(izq, 109 + j * 14), (izq + 4, 109 + j * 14)], ACERO)
        corto = nombre.upper().replace("BABOR", "").replace("ESTRIBOR", "").strip()
        corto = corto.replace("CARBONERA", "CB").replace("TANQUE", "TK")
        if i:
            p.line([(x - paso / 2, 194), (x - paso / 2, 249)], CLARO)
        p.text(x, 198, corto, 11, AZUL, True, max_width=ancho)
        if etapa:
            lectura = f"{nivel:.0%}" if nivel is not None else "—"
            if gas and nivel is None:
                presion = _lectura(app, etapa, nombre, "presion")
                temperatura = _lectura(app, etapa, nombre, "temp_liq")
                if presion:
                    lectura = presion + " kPa"
                if temperatura and not volumen:
                    volumen = temperatura + " °C"
            p.text(x, 215, lectura, 15, VERDE if lectura != "—" else ACERO, True, max_width=ancho)
            p.text(x, 231, producto.upper(), 9.5, ACERO, True, max_width=ancho)
            p.text(x, 244, volumen, 10, AZUL, max_width=ancho)
    return hay_fraccion


def dibujar_buque(p, app, etapa, lado, tanques, carboneras):
    def medida(clave):
        var = app.vars.get(f"{etapa}_{clave}") if etapa else None
        return app.parse_float(var.get()) if var and var.get().strip() else None

    def visibles(lista):
        opuesto = "ESTRIBOR" if lado == "BABOR" else "BABOR"
        return [t for t in lista if opuesto not in t.upper()]

    popa, proa = medida("Calados Popa"), medida("Calados Proa")
    bab, est = medida("Calados Babor"), medida("Calados Estribor")
    media = asiento = escora = None
    if popa is not None and proa is not None:
        media, asiento = (popa + proa) / 2, popa - proa
    if bab is not None and est is not None:
        escora = bab - est
    barcaza = app.get_tipo_medio() == "BARCAZA"
    nombre = app.vars["car_buque"].get() if "car_buque" in app.vars else ""
    p.rect(6, 8, 5, 20, "#CC493F" if lado == "BABOR" else VERDE)
    p.text(20, 18, lado, 16, AZUL, True, "w")
    p.text(157, 18, nombre.upper(), 14, AZUL, True, "w", 266)
    p.text(441, 18, "Calado medio   " + _metros(media), 11.5, ACERO, False, "w")
    orientacion = ""
    if asiento is not None and abs(asiento) > 0.005:
        orientacion = " a popa" if asiento > 0 else " a proa"
    p.text(590, 18, "Asiento  " + _metros(asiento, True) + orientacion, 11.5, ACERO, False, "w", 138)
    p.text(798, 18, etapa.upper() if etapa else "ESQUEMA", 12, VERDE, True, "e")
    p.line([(806, 6), (806, 252)], CLARO, 1.2)
    p.text(905, 17, "VISTA DE POPA", 13, AZUL, True)

    # La inclinación es esquemática. Los valores impresos son los de la medición.
    diferencia = min(14, max(-14, 38 * (asiento or 0) / max(1, media or 0)))
    a, b = 137 - diferencia, 137 + diferencia
    _mar(p, 5, 798, a, b)
    _casco(p, barcaza)
    _puente(p, barcaza)
    p.line([(5, a), (798, b)], "#56B8C7", 1.2)
    if app.get_tipo_medio() == "DRAFT SURVEY":
        # Destacar la lectura desde la línea de flotación hasta la quilla.
        for x, lectura in ((13, popa), (789, proa)):
            if lectura is None:
                continue
            y = a + (b - a) * (x - 5) / 793
            p.line([(x, y), (x, 175)], AZUL, 1.5)
            for dy, signo in ((y, 1), (175, -1)):
                p.line([(x - 7, dy), (x + 7, dy)], AZUL)
                p.poly([(x, dy), (x - 3, dy + 6*signo), (x + 3, dy + 6*signo)], AZUL)
    hay_fraccion = _tanques(p, app, etapa, visibles(tanques), visibles(carboneras))
    for x, titulo, calado in ((71, "POPA", popa), (752, "PROA", proa)):
        p.text(x, 198, titulo, 11, ACERO, True)
        p.text(x, 215, _metros(calado), 14, AZUL, True)
    if etapa:
        leyenda = "% de volumen líquido" if hay_fraccion else "Presión y temperatura"
        p.text(71, 239, leyenda if app.es_gasero() else "% de altura", 10, VERDE, True)
        if app.es_gasero():
            if carboneras:
                p.text(752, 239, "CB   % de altura", 10, ACERO)
        else:
            p.rect(730, 235, 8, 8, AGUA)
            p.text(744, 239, "Agua", 10, ACERO, True, "w")
    _popa(p, escora, bab, est, barcaza, 137)
