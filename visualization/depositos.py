"""Tanques verticales y esferas de almacenamiento. Láminas comunes a Tk y PDF."""
from math import ceil, cos, pi, sin, sqrt


TINTA, ACERO, GRIS = "#102E46", "#234863", "#52758A"
CLARO, NIEBLA, BLANCO = "#DBE8EE", "#F1F6F9", "#FFFFFF"
VERDE, ROJO, AGUA = "#008476", "#DC603C", "#3498DB"
PLATA, SOMBRA = "#B2C8D2", "#7894A4"


def _tono(a, b, t):
    return "#" + "".join(f"{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}"
                         for i in (1, 3, 5))


def _rotulo(p, texto, x, y, puntos, lado="w"):
    p.text(x, y, texto, 13, ACERO, True, lado)
    p.line(puntos, GRIS, 1)
    p.oval(*puntos[-1], 3, 3, VERDE, BLANCO, 1)


def _escalera(p, x, arriba, abajo):
    # Escalera de servicio con jaula de protección.
    for dx in (-8, 8):
        p.line([(x+dx, arriba), (x+dx, abajo)], ACERO, 2.6)
    for j in range(int((abajo-arriba)/10)):
        y = arriba + j*10
        p.line([(x-8, y), (x+8, y)], ACERO, 1.4)
    for dx in (-15, 15):
        p.line([(x+dx, arriba), (x+dx, abajo-46)], SOMBRA, 1.5)
    for y in range(arriba, abajo-44, 34):
        p.oval(x, y, 16, 3, None, GRIS, 1.6)


def _baranda(p, a, b, y):
    p.rect(a-3, y-4, b-a+6, 7, ACERO)
    for x in range(a, b+1, 30):
        p.line([(x, y-24), (x, y-4)], GRIS, 1.8)
    p.line([(a, y-14), (b, y-14)], GRIS, 1.5)
    p.line([(a-1, y-24), (b+1, y-24)], ROJO, 2.5)


def _salida(p, x, y):
    # Tramo con bridas, válvula y volante.
    p.rect(x, y-5, 96, 10, PLATA, ACERO, 1.3)
    p.rect(x, y-3, 96, 3, NIEBLA)
    for dx in (9, 14, 40, 68, 93):
        p.rect(x+dx, y-10, 4, 20, SOMBRA, ACERO, 1)
    p.line([(x+56, y-24), (x+56, y-2)], ACERO, 3)
    p.oval(x+56, y-24, 11, 3, None, ROJO, 3)
    p.poly([(x+44, y-6), (x+68, y-6), (x+61, y+9), (x+51, y+9)], GRIS, TINTA)
    p.rect(x+48, y-12, 16, 6, PLATA, ACERO)


def _brida(p, x, y, r):
    for k, tono in ((1, GRIS), (.91, CLARO), (.7, SOMBRA), (.55, PLATA)):
        p.oval(x, y, r*k, r*k, tono, ACERO, .9)
    for i in range(12):
        p.oval(x+r*.8*cos(i*pi/6), y+r*.8*sin(i*pi/6), 1.25, 1.25, TINTA)
    p.line([(x-r*.32, y+3), (x-r*.32, y-3), (x+r*.32, y-3), (x+r*.32, y+3)], ACERO, 2)


def _nivel(app, datos, altura, diametro):
    """La referencia es de altura. No convertir litros en un porcentaje de capacidad."""
    s = datos("s_corr") or datos("s_tierra")
    lectura = app.parse_float(s)
    ref = app.parse_float(datos("alt_ref"))
    agua = app.parse_float(datos("agua_s_real") or datos("agua_mm"))
    if not s or lectura < 0:
        return 0, 0, None
    if datos("Modo_Sondaje").upper().startswith("ULLAGE"):
        if ref <= 0 or lectura > ref:
            return 0, 0, None
        lectura = ref - lectura
    if ref > 0 and lectura <= ref:
        proporcion = nivel = lectura / ref
    else:
        # En tierra suele informarse el radio pero no la altura total.
        # Proyectar el sondaje a la misma escala que el diámetro conocido.
        radio = app.parse_float(datos("car_radio_m"))
        if ref > 0 or radio <= 0:
            return 0, 0, None
        nivel = lectura * diametro / (2000 * radio * altura)
        if nivel > 1:
            return 0, 0, None
        proporcion = None
    return nivel, nivel * agua / lectura if 0 < agua <= lectura else 0, proporcion


def _tanque(p, app, datos, color, flotante, detalle):
    """Corte de la envolvente entre dos generatrices. Elipse frontal hacia abajo."""
    arriba, base, radio = (95 if flotante else 118), 349, 216
    cx, izq, der = 312, 96, 528
    altura = base - arriba
    nivel, agua, proporcion = _nivel(app, datos, altura, 2*radio)
    sup, fondo = base - altura*nivel, base - altura*agua

    def borde(y, x):
        return y + 21*sqrt(max(0, 1-((x-cx)/radio)**2))

    def arco(y, a, b):
        n = max(3, ceil(abs(b-a)/10))
        return [(x, borde(y, x)) for x in (a+(b-a)*i/n for i in range(n+1))]

    def chapa(a, b, y, z, tono):
        p.poly(arco(y, a, b) + arco(z, b, a), tono)

    p.oval(338, 387, 290, 14, "#E5EDF1")
    p.oval(319, 377, 253, 15, PLATA)
    p.rect(81, base, 462, 22, SOMBRA)
    p.oval(cx, base+22, 231, 21, SOMBRA, GRIS)
    p.oval(cx, base+7, 231, 21, CLARO, GRIS)
    for x in range(96, 538, 24):
        y = borde(base, x)
        p.line([(x, y+9), (x+5, y+18)], PLATA, 1.6)

    # Interior y capas de líquido. El agua queda dentro de la altura de sondaje.
    p.rect(izq, arriba, 432, altura, NIEBLA)
    p.oval(cx, arriba, radio, 21, CLARO if flotante else NIEBLA, ACERO, 2)
    p.oval(cx, base, radio, 21, PLATA, ACERO)
    for x in range(izq+4, der, 30):
        p.line([(x, arriba+4), (x, base)], CLARO, .8)
    for j in range(1, 6):
        y = arriba+altura*j/6
        p.line([(izq, y), (der, y)], CLARO)
    if nivel > 0:
        # Las franjas de cada fase comparten la curvatura del fondo.
        for y, z, tono in ((sup, fondo, color), (fondo, base, AGUA)):
            if z <= y:
                continue
            pasos = min(18, max(1, ceil((z-y)/6)))
            chapa(izq, der, y, z, tono)
            for j in range(pasos):
                chapa(izq, der, y+(z-y)*j/pasos, y+(z-y)*(j+1)/pasos+.3,
                      _tono(tono, TINTA, .22*j/pasos))
            if y == sup:
                p.oval(cx, y, radio, 21, _tono(tono, BLANCO, .38), _tono(tono, TINTA, .35), 1.2)
                p.line([(269, y+7), (358, y+7)], _tono(tono, BLANCO, .75), 2)
                p.line([(317, y+12), (383, y+12)], _tono(tono, BLANCO, .75), 1.4)
            else:
                p.line(arco(y, izq, der), AGUA, 2)

    if flotante:
        # Cubierta de pontón, sello y escalera rodante con articulación en la pasarela.
        piso = min(base-20, sup) if nivel or proporcion is not None else 229
        p.oval(cx, piso, radio-2, 21, TINTA)
        p.oval(cx, piso-5, radio-9, 19, SOMBRA, ACERO, 1.6)
        p.oval(cx, piso-7, radio-26, 14, CLARO, GRIS, 1.3)
        for x in (195, 260, 325, 390, 455):
            p.line([(x, piso-16), (x+12, piso+3)], PLATA, 1)
        p.line(arco(piso-3, izq+10, der-10), VERDE, 3)
        p.line([(455, 65), (455, piso-3)], ACERO, 7)
        p.line([(454, 65), (454, piso-4)], PLATA, 2.5)
        p.oval(455, piso-2, 11, 4, ACERO)
        for x in (188, 207):
            p.line([(x, arriba-6), (x+180, piso-10)], GRIS, 4)
        for j in range(1, 18):
            y = arriba-6+(piso-arriba-4)*j/18
            p.line([(188+10*j, y), (207+10*j, y)], ACERO, 1.8)
        p.oval(378, piso-9, 5, 5, TINTA, BLANCO)
        # El tramo de cañería se articula bajo el centro del pontón.
        if base-piso > 45:
            tramo = [(314, piso+19), (273, (piso+base)/2+12), (333, base-1), (473, base-1)]
            p.line(tramo, ACERO, 6)
            p.line(tramo, PLATA, 2.5)
            for x, y in tramo[:3]:
                p.oval(x, y, 4, 4, GRIS, ACERO)

    # Virolas de acero y anillos de rigidización, interrumpidos por el corte.
    for a, b in ((izq, 221), (480, der)):
        for j in range(18):
            x, w = a+(b-a)*j/18, (b-a)/18
            t = sin((x-izq)/432*pi)**.7
            chapa(x, min(b, x+w+.5), arriba, base, _tono(GRIS, BLANCO, t))
        for j in range(7):
            y = arriba+altura*j/6
            p.line(arco(y, a, b), GRIS, 1.3)
            if j in (1, 5):
                chapa(a, b, y-4, y, SOMBRA)
                p.line(arco(y-4, a, b), CLARO, 1.6)
            if j < 6:
                x = a+(b-a)*(.4 if j%2 else .72)
                p.line([(x, borde(y, x)), (x, borde(y+altura/6, x))], SOMBRA)
        for x in (a, b):
            p.line([(x, borde(arriba, x)), (x, borde(base, x))], ACERO, 2.2)
    p.line(arco(base, izq, der), ACERO, 2.4)
    p.line(arco(arriba, izq, der), ACERO, 3.5)

    if not flotante:
        # Cono de chapas radiales, venteo y boca de medición.
        for j in range(22):
            a, b = j*pi/22, (j+1)*pi/22
            labio = [(cx-223*cos(t), arriba+22*sin(t)) for t in (a, (a+b)/2, b)]
            tono = _tono(SOMBRA, NIEBLA, .95*sin(.45+a*.85))
            p.poly([(cx, 65)] + labio, tono, SOMBRA, .65)
        p.line([(89, arriba), (cx, 65), (535, arriba)], ACERO, 2.2)
        p.line(arco(arriba, izq, der), ACERO, 4)
        p.oval(cx, 67, 24, 4.5, GRIS, ACERO)
        p.rect(cx-8, 45, 16, 21, PLATA, ACERO, 1.5)
        p.rect(cx-15, 43, 30, 6, GRIS, ACERO)
        p.oval(cx, 41, 20, 6, CLARO, ACERO, 1.3)
        p.oval(202, 101, 18, 5, GRIS)
        p.rect(190, 86, 24, 14, PLATA, ACERO)
        p.oval(202, 85, 16, 4, ROJO, ACERO)
    _escalera(p, 62, arriba-5, 382)
    for y in range(arriba+18, 353, 55):
        p.line([(70, y), (96, y)], GRIS, 3)
    _baranda(p, 42, 192, arriba)
    _brida(p, 155, 321, 26)
    _salida(p, 528, 329)
    if detalle:
        if flotante:
            _rotulo(p, "Escalera móvil", 12, 18, [(12, 30), (157, 30), (213, 94)])
            _rotulo(p, "Guía vertical", 633, 18, [(633, 30), (488, 30), (455, 67)], "e")
            _rotulo(p, "Pontón", 633, 95, [(633, 107), (550, 107), (425, piso+11)], "e")
        else:
            _rotulo(p, "Boca de medición", 12, 18, [(12, 30), (155, 30), (202, 85)])
            _rotulo(p, "Venteo", 633, 15, [(633, 27), (370, 27), (327, 40)], "e")
            _rotulo(p, "Techo cónico", 633, 73, [(633, 85), (500, 85), (420, 106)], "e")
        _rotulo(p, "Boca de hombre", 12, 430, [(12, 417), (119, 417), (155, 343)])
        _rotulo(p, "Fundación anular", 322, 430, [(260, 417), (384, 417), (406, 379)], "center")
        _rotulo(p, "Salida de producto", 633, 430, [(633, 417), (559, 417), (584, 337)], "e")
        if proporcion is not None:
            p.text(587, 179, "ALTURA", 11, GRIS, True)
            p.text(587, 201, f"{proporcion*100:.1f} %", 19, VERDE, True)
            p.line([(539, 218), (633, 218)], PLATA, 1)
            p.text(587, 235, "Referencia", 12, GRIS)
            p.text(587, 252, datos("alt_ref")+" mm", 13, ACERO, True, max_width=96)
        elif datos("s_corr") or datos("s_tierra"):
            ullage = datos("Modo_Sondaje").upper().startswith("ULLAGE")
            p.text(587, 190, "VACÍO" if ullage else "SONDAJE", 11, GRIS, True)
            valor = datos("s_corr") or datos("s_tierra")
            p.text(587, 211, valor+" mm", 16, VERDE, True, max_width=100)
            if not nivel and (ullage or app.parse_float(valor) > 0):
                p.text(587, 239, "Sin escala", 12, GRIS)
                p.text(587, 255, "de nivel", 12, GRIS)


def _esfera(p, color, detalle):
    """Esfera sobre columnas arriostradas. La banda identifica el producto, no el nivel."""
    cx, cy, r = 323, 196, 144
    p.oval(329, 390, 248, 13, "#E5EDF1")
    p.oval(332, 386, 184, 9, PLATA)
    for x in (186, 252, 394, 460):
        p.rect(x-17, 372, 34, 15, PLATA, GRIS)
        p.rect(x-15, 367, 30, 6, GRIS, ACERO)
        p.rect(x-7, cy, 14, 172, SOMBRA, ACERO, 1.2)
        p.rect(x-5, cy, 4, 170, CLARO)
        for dx in (-11, 11):
            p.rect(x+dx-1.5, 363, 3, 6, TINTA)
    for x in (186, 394):
        for a, b in ((x, x+66), (x+66, x)):
            p.line([(a, 252), (b, 361)], GRIS, 3)
            p.line([(a-1, 252), (b-1, 361)], PLATA, 1)
        p.oval(x+33, 306, 4, 4, GRIS)
    for x in (172, 464):
        p.rect(x, cy-4, 10, 20, ACERO, TINTA)
    # Descarga inferior acodada y tubería de instrumentación.
    p.line([(cx, 337), (cx, 350), (333, 360), (474, 360)], ACERO, 12)
    p.line([(cx-1, 336), (cx-1, 350), (333, 359), (474, 359)], PLATA, 6)
    p.rect(cx-12, 343, 24, 5, GRIS, TINTA)
    _salida(p, 474, 360)
    p.line([(445, 170), (524, 170), (524, 148)], GRIS, 8)
    p.line([(445, 168), (522, 168), (522, 148)], CLARO, 2)
    p.rect(485, 160, 5, 20, SOMBRA, ACERO)
    p.oval(524, 127, 22, 22, SOMBRA, ACERO, 1.8)
    p.oval(524, 127, 18, 18, NIEBLA, GRIS)
    p.text(524, 127, "P", 20, TINTA, True)
    _escalera(p, 137, 47, 387)
    for y in (144, 191, 237):
        p.line([(145, y), (202, y)], GRIS, 3)

    # Reflejo superior descentrado y uniones entre gajos de acero.
    for k in range(38):
        q = 1-k/38
        p.oval(cx-k*1.35, cy-k*1.7, r*q, r*q, _tono(GRIS, BLANCO, 1-q**3.8))
    p.oval(cx, cy, r, r, None, ACERO, 2.2)
    for j in range(-4, 5):
        p.line([(cx+r*sin(j*pi/10)*sin(i*pi/60), cy-r*cos(i*pi/60))
                for i in range(61)], "#8DAAB8", .85)
    for lat in (-.82, -.48, .48, .82):
        ancho = r*sqrt(1-lat**2)
        p.line([(cx-ancho*cos(i*pi/48), cy+r*lat+ancho*.09*sin(i*pi/48))
                for i in range(49)], "#8DAAB8", 1.1)
    arco = [(cx-r*cos(i*pi/64), cy+15*sin(i*pi/64)) for i in range(65)]
    p.poly([(x, y-9) for x, y in arco]+[(x, y+9) for x, y in reversed(arco)],
           color, ACERO, 1.2)
    p.line([(x, y-6) for x, y in arco], _tono(color, BLANCO, .5), 1.4)
    _brida(p, cx, 277, 22)
    for x in (186, 460):
        p.rect(x-8, cy-3, 16, 23, SOMBRA, ACERO)
        p.rect(x-5, cy-2, 4, 20, CLARO)
        p.rect(x-11, cy+18, 22, 5, GRIS, ACERO)
    # Válvulas de alivio, pasarela, soportes y baranda.
    p.line([(143, 46), (204, 102), (259, 46), (386, 46), (414, 90)], GRIS, 3)
    p.rect(303, 37, 40, 20, PLATA, GRIS)
    for x in (295, 350):
        p.rect(x-5, 26, 10, 34, ACERO)
        p.rect(x-9, 21, 18, 13, ROJO, ACERO)
        p.rect(x-4, 9, 8, 13, ROJO, ACERO)
        p.rect(x+9, 24, 13, 6, PLATA, ACERO)
    _baranda(p, 122, 422, 46)
    if detalle:
        _rotulo(p, "Escalera", 9, 94, [(9, 107), (93, 107), (124, 128)])
        _rotulo(p, "Válvula de alivio", 635, 14, [(635, 27), (455, 27), (354, 13)], "e")
        _rotulo(p, "Manómetro", 635, 74, [(635, 87), (556, 87), (537, 112)], "e")
        _rotulo(p, "Junta soldada", 635, 223, [(635, 236), (508, 236), (381, 272)], "e")
        _rotulo(p, "Arriostramiento", 9, 430, [(9, 417), (176, 417), (219, 306)])
        _rotulo(p, "Boca de hombre", 317, 430, [(259, 417), (320, 417), (320, 299)], "center")
        _rotulo(p, "Salida inferior", 635, 430, [(635, 417), (566, 417), (529, 366)], "e")


def _planta(p, esfera, flotante):
    """Vista cenital de referencia para el gestor de unidades."""
    x, y, r = 835, 303, 99
    p.text(x, 155, "VISTA EN PLANTA", 13, GRIS, True)
    p.oval(x, y, r, r, CLARO, ACERO, 2)
    p.oval(x, y, r-7, r-7, NIEBLA, GRIS)
    for j in range(24):
        a = pi*j/12
        d = 70 if flotante else 0
        p.line([(x+d*cos(a), y+d*sin(a)), (x+92*cos(a), y+92*sin(a))], PLATA)
        if esfera and j % 3 == 0:
            p.oval(x+99*cos(a), y+99*sin(a), 6, 6, SOMBRA, ACERO)
    if flotante:
        p.oval(x, y, 70, 70, None, GRIS, 1.5)
    p.oval(x, y, 18, 18, CLARO, GRIS)
    p.oval(x, y, 7, 7, ROJO, ACERO)
    p.rect(x-122, y-9, 109, 18, PLATA, ACERO)
    for dx in range(-118, -12, 8):
        p.line([(x+dx, y-9), (x+dx, y+9)], GRIS)
    p.text(x, 452, "Esfera" if esfera else "Techo flotante" if flotante else "Techo fijo",
           16, TINTA, True)
    p.text(x, 478, "Esquema sin escala", 13, GRIS)


def _ficha(p, nombre, datos, color, esfera, flotante, etapa):
    p.line([(673, 69), (673, 510)], CLARO, 1.5)
    p.text(700, 86, nombre, 22, TINTA, True, "w", 280)
    if not etapa:
        _planta(p, esfera, flotante)
        return
    p.rect(700, 108, 13, 13, color, GRIS, .7)
    p.text(722, 115, datos("prod_name") or "Sin producto indicado", 15, ACERO, True, "w", 255)
    if esfera:
        filas = [("Presión", datos("esf_pres"), "kPa"), ("Temperatura", datos("esf_temp"), "°C"),
                 ("Densidad líquida", datos("esf_dens"), "kg/m³"), ("Masa", datos("esf_masa"), "t"),
                 ("Vol. gas base", datos("esf_vol_gas"), "m³"), ("Fase", datos("esf_fase"), "")]
    else:
        modo = "Espacio libre" if datos("Modo_Sondaje").upper().startswith("ULLAGE") else "Sondaje"
        filas = [(modo, datos("s_tierra"), "mm"),
                 ("Sondaje corregido", datos("s_corr"), "mm"),
                 ("Temperatura", datos("temp"), "°C"),
                 ("Nivel de agua", datos("agua_s_real") or datos("agua_mm"), "mm"),
                 ("Agua libre", datos("vol_nat_agua"), "L")]
        if flotante:
            filas.insert(1, ("Offset del techo", datos("tf_offset") or datos("car_tf_offset"), "mm"))
        else:
            filas.insert(2, ("Radio interno", datos("car_radio_m"), "m"))
    p.rect(698, 143, 282, 79, NIEBLA)
    p.rect(698, 143, 4, 79, VERDE)
    p.text(715, 162, "Volumen líquido" if esfera else "Volumen bruto", 14, GRIS, True, "w")
    vol = _volumen(datos, esfera)
    p.text(715, 195, vol or "—", 26, TINTA, True, "w", 250)
    for j, (campo, valor, unidad) in enumerate(filas):
        y = 249+40*j
        p.text(700, y, campo, 14, GRIS, False, "w", 134)
        p.text(979, y, f"{valor} {unidad}".strip() if valor else "—", 15,
               TINTA, True, "e", 138)
        p.line([(700, y+20), (979, y+20)], CLARO)
    nota = "Banda de identificación del producto" if esfera else "Corte esquemático sin escala"
    p.text(700, 495, nota, 13, GRIS, False, "w", 277)


def _volumen(datos, esfera):
    if esfera and datos("vol_liq"):
        return datos("vol_liq")+" m³"
    dato = datos("vol_nat_prod") if esfera else datos("vol_bruto") or datos("vol_nat_prod")
    return dato+" L" if dato else ""


def _depositos(p, app, etapa, nombres, esfera):
    """Una unidad en detalle o una grilla proporcional de los equipos de la planta."""
    flotante = app.get_tipo_medio() == "TANQUE FLOTANTE"
    n = len(nombres)
    filas = max(1, round(sqrt(n/1.65)))
    cols = max(1, ceil(n/filas))
    w, h = 978/cols, 470/filas
    for i, nombre in enumerate(nombres or [""]):
        def datos(campo):
            if not etapa or not nombre:
                return ""
            clave = campo if campo.startswith("car_") else f"{etapa}_{nombre}_{campo}"
            if campo == "Modo_Sondaje":
                clave = f"{etapa}_{campo}"
            var = app.vars.get(clave)
            return var.get().strip() if var is not None else ""

        color = app.get_prod_color(nombre, etapa)[0] if datos("prod_name") else VERDE
        if n <= 1:
            vista = p.sub(13, 67, 1)
            _ficha(p, nombre, datos, color, esfera, flotante, etapa if n else None)
        else:
            fila, columna = divmod(i, cols)
            en_fila = min(cols, n-fila*cols)
            cx, y = 500+w*(columna+.5-en_fila/2), 55+fila*h
            if columna:
                p.line([(cx-w/2, y+6), (cx-w/2, y+h-8)], CLARO)
            extras = 85 if etapa and filas == 1 else 44 if etapa else 4
            s = min(w/630, max(1, h-42-extras)/402)
            vista = p.sub(cx-319*s, y+30+(h-30-extras-400*s)/2, s)
            p.text(cx, y+16, nombre, 16 if filas <= 2 else 13, TINTA, True, "center", w-10)
            if etapa:
                p.text(cx, y+h-extras+9, datos("prod_name"), 14, ACERO, True, "center", w-10)
                p.text(cx, y+h-extras+29, _volumen(datos, esfera), 15, VERDE, True, "center", w-10)
                if filas == 1:
                    campos = [("esf_pres", "kPa"), ("esf_temp", "°C")] if esfera else [
                        ("s_corr", "mm"), ("temp", "°C")]
                    texto = "   /   ".join(datos(k)+" "+u for k, u in campos if datos(k))
                    p.text(cx, y+h-25, texto, 14, GRIS, False, "center", w-10)
        if esfera:
            _esfera(vista, color, n <= 1)
        else:
            _tanque(vista, app, datos, color, flotante, n <= 1)


def dibujar_tanque(p, app, etapa, nombres):
    _depositos(p, app, etapa, nombres, False)


def dibujar_esfera(p, app, etapa, nombres):
    _depositos(p, app, etapa, nombres, True)
