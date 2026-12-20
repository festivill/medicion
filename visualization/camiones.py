"""Elevación lateral y corte longitudinal de las cisternas de transporte."""
from math import acos, cos, pi, sin

TINTA = "#102E46"
ACERO = "#52758A"
AZUL = "#234863"
CLARO = "#DBE8EE"
FONDO = "#F1F6F9"
BLANCO = "#FFFFFF"
VERDE = "#008476"
ROJO = "#DC603C"
AGUA = "#3498DB"
IZQ, DER, TECHO, PISO = 218, 944, 124, 278


def _rueda(p, x):
    y = 338
    for radio, color in ((35, "#101F2D"), (32, "#2C3E4A"), (28, "#1D2D3B"),
                         (23, "#0E1A24"), (20, "#A0B7C5"), (18, "#E4EEF3"),
                         (15, "#7993A5"), (10, AZUL), (7, "#B5CBD6"), (4, ACERO)):
        p.oval(x, y, radio, radio, color)
    for i in range(8):
        dx, dy = cos(i*pi/4), sin(i*pi/4)
        p.oval(x + 13*dx, y + 13*dy, 2.1, 2.1, TINTA)
        p.oval(x + 8*dx, y + 8*dy, 1, 1, BLANCO)


def _tractor(p):
    """Cabina adelantada, vista del lado del conductor."""
    p.rect(49, 286, 315, 28, TINTA)
    # Deflector de techo y escape.
    p.line([(202, 254), (202, 276), (212, 286)], TINTA, 10)
    p.line([(202, 254), (202, 276), (212, 286)], ACERO, 7)
    for y in (187, 250):
        p.rect(188, y, 18, 5, AZUL, TINTA)
    p.rect(197, 156, 9, 117, ACERO, TINTA)
    p.rect(199, 157, 3, 108, CLARO)
    p.poly([(195, 157), (195, 150), (208, 145), (208, 157)], AZUL, TINTA)
    p.poly([(58, 143), (79, 123), (105, 113), (143, 107), (182, 107),
            (188, 144)], "#087977", TINTA, 2)
    p.line([(89, 129), (113, 119), (161, 114), (177, 114)], "#64D0C4", 2)
    p.poly([(28, 310), (28, 226), (48, 160), (56, 141), (67, 137),
            (181, 137), (189, 149), (189, 298), (148, 316), (132, 296),
            (80, 296), (59, 317)], "#119A94", TINTA, 2)
    p.poly([(28, 253), (145, 228), (189, 228), (189, 293), (147, 306),
            (132, 290), (79, 290), (61, 310), (28, 307)], "#056968")
    p.poly([(28, 259), (140, 236), (189, 236), (189, 247), (145, 247),
            (28, 270)], CLARO)
    p.line([(29, 274), (147, 251), (188, 251)], "#F8B94C", 3)
    # Parabrisas, cristal de puerta y reflejos.
    p.poly([(26, 222), (47, 154), (65, 154), (50, 222)], TINTA)
    p.poly([(32, 215), (49, 160), (59, 160), (47, 215)], "#538EA3")
    p.poly([(58, 219), (72, 155), (143, 155), (143, 208), (101, 208),
            (77, 219)], "#0B2537", TINTA, 2)
    p.poly([(64, 213), (76, 160), (138, 160), (138, 202), (100, 202),
            (76, 213)], "#386782")
    p.poly([(65, 210), (76, 160), (125, 160), (92, 202)], "#76A9BE")
    p.poly([(78, 161), (92, 161), (72, 188)], "#B6D7DE")
    p.line([(84, 159), (79, 216)], TINTA, 3)
    p.line([(66, 151), (149, 151), (149, 284), (56, 284), (56, 225)], TINTA)
    p.rect(122, 217, 19, 6, TINTA)
    p.rect(125, 218, 13, 2, "#9BB9CA")
    p.poly([(35, 154), (51, 144), (107, 144), (108, 151), (35, 158)], AZUL, TINTA)
    p.rect(51, 144, 11, 4, "#FFB646", TINTA)
    p.line([(64, 173), (37, 170), (28, 181), (28, 207), (41, 212)], TINTA, 3)
    p.rect(21, 179, 12, 27, TINTA, TINTA, 2)
    p.rect(23, 181, 6, 18, ACERO)
    for y in range(155, 199, 9):
        p.line([(161, y), (182, y)], "#045550", 4)
        p.line([(162, y+3), (181, y+3)], "#42BCB3")
    # Guardabarros, faros, estribos y tanque de combustible.
    p.poly([(23, 294), (23, 331), (62, 331), (78, 302), (122, 302),
            (143, 331), (186, 331), (186, 294)], AZUL, TINTA, 2)
    p.poly([(23, 298), (58, 298), (52, 310), (23, 310)], FONDO, TINTA)
    p.rect(23, 300, 7, 9, "#FFA82D")
    for y in (317, 325):
        p.rect(30, y, 22, 3, "#95B3C5")
    p.rect(149, 299, 71, 39, "#93AEC0", TINTA, 2)
    p.rect(150, 303, 69, 12, "#E6F0F6")
    p.rect(150, 329, 69, 7, ACERO)
    for x in (158, 206):
        p.rect(x, 299, 5, 39, AZUL)
    p.line([(58, 331), (71, 302), (82, 295), (119, 295), (132, 303),
            (144, 331)], TINTA, 6)
    _rueda(p, 101)


def _chasis(p, gas):
    p.oval(499, 372, 477, 8, "#DCE7ED")
    p.line([(15, 373), (984, 373)], "#97B2C1", 1.4)
    _tractor(p)
    p.rect(236, 285, 719, 21, TINTA, TINTA)
    p.rect(236, 286, 718, 6, ACERO)
    # Apoyos, defensa posterior y cintas reflectivas.
    for x in (284, 415, 673, 855):
        p.poly([(x-27, 273), (x-15, 286), (x+15, 286), (x+27, 273)], AZUL, TINTA)
    p.rect(943, 292, 15, 57, AZUL, TINTA, 2)
    p.rect(948, 308, 14, 13, ROJO, TINTA)
    p.rect(934, 343, 37, 9, ACERO, TINTA)
    p.rect(955, 344, 14, 7, ROJO)
    for x in range(247, 942, 56):
        p.rect(x, 294, 42, 5, "#F4F9F9")
        p.rect(x, 294, 21, 5, "#CE4636")
    for a, b in ((246, 354), (727, 916)):
        p.line([(a-22, 337), (a-16, 316), (a, 305), (b, 305),
                (b+14, 319), (b+18, 335)], AZUL, 8)
        p.rect(b+13, 322, 6, 35, TINTA)
    for x in (261, 339, 744, 821, 898):
        _rueda(p, x)
    p.rect(392, 306, 15, 33, ACERO, TINTA)
    p.rect(396, 338, 7, 13, CLARO, TINTA)
    p.rect(386, 349, 27, 5, TINTA)
    p.line([(404, 338), (434, 306)], TINTA, 4)
    # Caja de conexiones y bocas de descarga.
    p.rect(438, 310, 237, 42, AZUL, TINTA, 2)
    p.rect(443, 315, 227, 32, "#BCCFD9")
    p.rect(444, 317, 225, 6, FONDO)
    p.rect(444, 341, 225, 5, "#7792A3")
    if gas:
        p.line([(473, 316), (473, 330), (617, 330), (617, 316)], TINTA, 9)
        p.line([(473, 316), (473, 330), (617, 330), (617, 316)], CLARO, 4)
        for x in (511, 581):
            p.poly([(x-10, 322), (x+10, 338), (x+10, 322), (x-10, 338)], ROJO, TINTA)
            p.line([(x-8, 319), (x+8, 319)], TINTA, 3)
    else:
        for x in (454, 653):
            p.rect(x, 326, 8, 10, TINTA, FONDO)
        p.line([(556, 315), (556, 347)], ACERO)
        p.line([(444, 340), (669, 340)], VERDE, 3)
    for y in (311, 344):
        p.rect(681, y, 23, 5, ACERO, TINTA)
    p.rect(686, 316, 12, 28, ROJO, TINTA)
    p.rect(686, 325, 12, 5, BLANCO)


def _casco(p, radio, arriba, abajo, color, inicio=IZQ, fin=DER, borde=None):
    """Franja horizontal ajustada a los dos cabezales elípticos."""
    if arriba >= abajo:
        return
    cy = (TECHO + PISO)/2
    ry = (PISO - TECHO)/2
    a = acos((cy-arriba)/ry)
    b = acos((cy-abajo)/ry)
    n = max(2, round((b-a)*14))
    lado = []
    for i in range(n+1):
        t = a + (b-a)*i/n
        lado.append((radio*(1-sin(t)), cy-ry*cos(t)))
    puntos = [(min(fin, max(inicio, IZQ+dx)), y) for dx, y in lado]
    puntos.extend((max(inicio, min(fin, DER-dx)), y) for dx, y in reversed(lado))
    p.poly(puntos, color, borde, 2)


def _deposito(p, gas, filas):
    radio = 74 if gas else 30
    _casco(p, radio, TECHO, PISO, "#9AB3C2")
    for y, h, color in ((127, 9, "#DFEDF4"), (136, 13, "#FBFDFE"),
                        (149, 18, "#E5EFF4"), (167, 58, "#D4E4ED"),
                        (225, 20, "#C4D8E3"), (245, 16, "#AEC6D4"),
                        (269, 6, "#819FAD")):
        _casco(p, radio, y, y+h, color)
    ancho = (DER-IZQ) / max(1, len(filas))
    for i, fila in enumerate(filas):
        x = IZQ + ancho*i
        medio = x + ancho/2
        # En una cisterna a presión la envolvente exterior es única.
        if fila.get("nivel") is not None:
            y = PISO - fila["nivel"]*(PISO-TECHO)
            _casco(p, radio, y, PISO, fila["color"], x, x+ancho)
            _casco(p, radio, y, min(y+2.5, PISO), fila["borde"], x, x+ancho)
            _casco(p, radio, max(y, PISO-10), PISO, fila["borde"], x, x+ancho)
            if fila.get("agua"):
                ya = PISO - fila["agua"]*(PISO-TECHO)
                _casco(p, radio, ya, PISO, AGUA, x, x+ancho)
                _casco(p, radio, ya, min(ya+1.5, PISO), "#166CA9", x, x+ancho)
        if i and not gas and ancho > 12:
            p.rect(x-4, TECHO, 8, PISO-TECHO, "#A3BDCA", ACERO)
            p.rect(x-2.5, TECHO, 2.5, PISO-TECHO, FONDO)
            p.rect(x-3, 256, 6, 20, ACERO)
        if not gas and ancho > 27:
            w = min(ancho/2.4, 48)
            p.rect(medio-w/2, 115, w, 9, ACERO, TINTA)
            p.rect(medio-w/2-2, 111, w+4, 6, "#B2C7D3", TINTA)
            p.line([(medio-5, 111), (medio-5, 107), (medio+5, 107),
                    (medio+5, 111)], AZUL, 2)
            p.rect(medio-6, 278, 12, 8, ACERO, TINTA)
            p.oval(medio, 284, 5, 5, VERDE, TINTA)
        if ancho > 41:
            # Índices comunes al corte y a la tabla de lecturas.
            p.oval(medio, 199, 17, 17, BLANCO, AZUL, 1.5)
            p.text(medio, 199, f"{i+1:02d}", 16, TINTA, True)
        if ancho > 98 and fila.get("nivel") is not None:
            # Regla de altura relativa, independiente del volumen aforado.
            margen = radio+12 if gas else 26
            regla = x+ancho-(margen if i == len(filas)-1 else 15)
            if regla-medio > 27:
                p.line([(regla, TECHO+3), (regla, PISO-3)], BLANCO, 2)
                p.line([(regla, TECHO+3), (regla, PISO-3)], AZUL)
                for k in range(1, 20):
                    marca = TECHO + k*(PISO-TECHO)/20
                    largo = 10 if k % 5 == 0 else 5
                    p.line([(regla-largo, marca), (regla, marca)], BLANCO, 2)
                    p.line([(regla-largo, marca), (regla, marca)], AZUL)
                p.poly([(regla-1, y), (regla+8, y-5), (regla+8, y+5)], TINTA, BLANCO)
    _casco(p, radio, TECHO, PISO, None, borde=TINTA)
    if gas:
        for x in (IZQ+radio, DER-radio):
            p.line([(x, TECHO), (x, PISO)], ACERO, 2)
            p.line([(x+3, TECHO+2), (x+3, PISO-2)], BLANCO)
        # Parasol elevado y válvulas de alivio con guarda.
        for x in range(300, 878, 112):
            p.rect(x, 111, 6, 13, "#A3BDCA", AZUL)
        p.poly([(269, 116), (288, 108), (860, 108), (891, 116)],
               FONDO, AZUL, 1.5)
        p.rect(678, 106, 87, 18, CLARO, AZUL)
        for x in (700, 741):
            p.rect(x-6, 99, 12, 16, ACERO, TINTA)
            p.rect(x-11, 94, 22, 6, ROJO, TINTA)
            p.rect(x-10, 111, 20, 6, TINTA)
        p.line([(945, 189), (956, 194), (956, 289)], AZUL, 5)
    else:
        # Pasarela superior y escalera trasera.
        p.line([(247, 103), (929, 103), (952, 122), (952, 284)], AZUL, 3)
        p.line([(933, 124), (933, 285)], AZUL, 3)
        for x in range(256, 919, 130):
            p.line([(x, 103), (x, 124)], AZUL, 2)
        for y in range(131, 284, 17):
            p.line([(932, y), (953, y)], ACERO, 2)


def _valor(app, clave):
    var = app.vars.get(clave)
    return var.get().strip() if var is not None else ""


def _lecturas(app, etapa, nombre, gas, radio, largo):
    datos = {"nombre": nombre, "color": CLARO, "borde": ACERO}
    if not etapa:
        return datos

    def leer(campo):
        return _valor(app, f"{etapa}_{nombre}_{campo}")

    datos["producto"] = leer("prod_name")
    if datos["producto"]:
        datos["color"], datos["borde"] = app.get_prod_color(nombre, etapa)
    else:
        datos["color"], datos["borde"] = app.PROD_COLORS["default"]
    if gas:
        for clave in ("cg_vol", "cg_pres", "cg_temp", "cg_dens", "cg_masa", "cg_vol_gas"):
            datos[clave] = leer(clave)
        datos["vol"] = datos["cg_vol"] or leer("vol_nat_prod")
        if radio > 0 and largo > 0 and datos["vol"]:
            # cg_vol se guarda con coma de millares y punto decimal. La
            # sección circular exige convertir volumen en altura, no es lineal.
            try:
                litros = float(datos["vol"].replace(",", ""))
            except ValueError:
                return datos
            fraccion = litros / (1000*pi*radio**2*largo)
            if 0 <= fraccion <= 1:
                a, b = 0, pi
                for _ in range(20):
                    t = (a+b)/2
                    if (t - sin(t)*cos(t))/pi < fraccion:
                        a = t
                    else:
                        b = t
                datos["nivel"] = (1-cos(t))/2
    else:
        datos["vol"] = leer("vol_bruto") or leer("vol_nat_prod")
        datos["varilla"] = leer("s_tierra") or leer("s_corr")
        datos["agua_mm"] = leer("agua_s_real") or leer("agua_mm")
        datos["ticket"] = leer("ticket_l")
        datos["ticket_kg"] = leer("ticket_k")
        diametro = 2000*radio if radio > 0 else app.parse_float(leer("alt_ref"))
        s = app.parse_float(datos["varilla"])
        if datos["varilla"] and 0 <= s <= diametro and diametro > 0:
            datos["nivel"] = s/diametro
            datos["agua"] = min(s, max(0, app.parse_float(datos["agua_mm"])))/diametro
    return datos


def _cuadro(p, filas, gas, guia):
    n = len(filas)
    if not n:
        p.text(500, 453, "Sin compartimentos", 16, ACERO)
        return
    if not guia and n == 1:
        f = filas[0]
        campos = (("Volumen líquido", "vol", "L"), ("Masa", "cg_masa", "kg"),
                  ("Presión", "cg_pres", "kPa"), ("Temperatura", "cg_temp", "°C"),
                  ("Densidad líquida", "cg_dens", "kg/m³"),
                  ("Gas a 15 °C", "cg_vol_gas", "m³")) if gas else (
                  ("Volumen bruto", "vol", "L"), ("Varilla", "varilla", "mm"),
                  ("Agua", "agua_mm", "mm"), ("Ticket planta", "ticket", "L"),
                  ("Masa de ticket", "ticket_kg", "kg"))
        p.rect(18, 395, 964, 37, TINTA)
        p.rect(18, 395, 7, 37, f["color"])
        p.text(35, 413, "01   /   " + f["nombre"], 14, BLANCO, True, "w", 327)
        p.text(375, 413, f["producto"], 16, BLANCO, True, "w", 298)
        if f.get("nivel") is not None:
            txt = "Altura estimada" if gas else "Altura medida"
            p.text(965, 413, f"{txt}   {f['nivel']:.0%} del diámetro", 13, BLANCO, True, "e", 270)
        p.rect(18, 432, 964, 82, FONDO)
        ancho = 964 / len(campos)
        for i, (rotulo, clave, unidad) in enumerate(campos):
            x = 18 + ancho*i
            if i:
                p.line([(x, 444), (x, 502)], CLARO, 1.5)
            p.text(x+ancho/2, 457, rotulo, 14, ACERO, False, max_width=ancho-12)
            valor = f[clave] + " " + unidad if f[clave] else "—"
            p.text(x+ancho/2, 485, valor, 18, TINTA, True, max_width=ancho-12)
        return
    if guia:
        p.text(20, 407, "Distribución de compartimentos", 15, TINTA, True, "w")
        p.line([(20, 426), (982, 426)], CLARO, 2)
    # Una columna por compartimento. Para listas largas se distribuyen
    # en varias filas conservando la numeración del corte.
    alto = 90 if guia else 134
    inicio = 433 if guia else 389
    bandas = max(1, (n+7)//8)
    columnas = (n+bandas-1)//bandas
    w, h = 964/columnas, alto/bandas
    for i, f in enumerate(filas):
        x = 18 + (i%columnas)*w
        y = inicio + (i//columnas)*h
        p.rect(x+1, y, w-2, h-3, FONDO)
        p.rect(x+1, y, w-2, 4, VERDE if guia or not f.get("producto") else f["color"])
        centro = x+w/2
        if guia:
            p.text(centro, y+h*.35, f"{i+1:02d}", min(20, h*.36), VERDE, True)
            p.text(centro, y+h*.69, f["nombre"], min(14, h*.3), TINTA, True, max_width=w-9)
            continue
        vol = f["vol"] + " L" if f["vol"] else "—"
        if bandas > 1:
            p.text(centro, y+h*.31, f"{i+1:02d}  {f['nombre']}", min(13, h*.26), TINTA, True, max_width=w-8)
            p.text(centro, y+h*.66, f["producto"] + "  " + vol, min(13, h*.26), AZUL, max_width=w-8)
            continue
        p.text(centro, y+23, f["nombre"], 13, AZUL, True, max_width=w-10)
        p.text(centro, y+46, f["producto"] or "—", 15, TINTA, True, max_width=w-10)
        p.text(centro, y+73, vol, 19, TINTA, True, max_width=w-10)
        if gas:
            valores = (("Presión", "cg_pres", "kPa"), ("Temp.", "cg_temp", "°C"))
        else:
            valores = (("Varilla", "varilla", "mm"), ("Agua", "agua_mm", "mm"))
        for j, (label, k, unidad) in enumerate(valores):
            v = f[k] + " " + unidad if f[k] else "—"
            if k == "varilla" and f.get("nivel") is not None:
                v += f"  ({f['nivel']:.0%})"
            p.text(centro, y+96+20*j, label + "  " + v, 13, AZUL, max_width=w-9)


def dibujar_camion(p, app, etapa, nombres):
    gas = app.es_camion_gas()
    def general(clave):
        return _valor(app, "car_" + clave) if etapa else ""
    radio = general("radio_camion")
    largo = general("largo_camion")
    precinto = general("precinto")
    r, longitud = app.parse_float(radio), app.parse_float(largo)
    # La longitud informada es la de toda la cisterna. No repartirla
    # entre recipientes de gas de capacidades desconocidas.
    filas = [_lecturas(app, etapa, nombre, gas, r, longitud if len(nombres) == 1 else 0)
             for nombre in nombres]
    if precinto:
        p.text(20, 74, "Precinto   " + precinto, 14, TINTA, True, "w", 181)
    else:
        p.text(20, 74, "Vista lateral", 14, ACERO, True, "w")
    cotas = []
    if largo:
        cotas.append(f"Largo  {largo} m")
    if radio:
        cotas.append(f"Radio  {radio} m")
    texto = "     /     ".join(cotas) or ("Recipiente a presión" if gas else "Corte longitudinal")
    p.line([(IZQ, 62), (IZQ, 118)], ACERO)
    p.line([(DER, 62), (DER, 103)], ACERO)
    p.line([(IZQ, 74), (DER, 74)], ACERO)
    for x, d in ((IZQ, 1), (DER, -1)):
        p.poly([(x, 74), (x+d*10, 70), (x+d*10, 78)], ACERO)
    p.rect(416, 60, 330, 28, BLANCO)
    p.text(581, 74, texto, 15, AZUL, True, max_width=309)
    _chasis(p, gas)
    _deposito(p, gas, filas)
    _cuadro(p, filas, gas, not etapa)
