"""Punto de entrada único para la vista previa, el gestor de tanques y el PDF."""
from .lienzo import Lienzo

TITULOS = {
    "TANQUE FIJO": "Tanque de techo fijo",
    "TANQUE FLOTANTE": "Tanque de techo flotante",
    "ESFERA DE GAS": "Esfera de gas",
    "CAMION CISTERNA": "Camión cisterna",
    "CAMION GAS/GLP": "Camión de gas licuado",
    "OLEODUCTO": "Oleoducto",
    "POLIDUCTO": "Poliducto",
    "GASODUCTO": "Gasoducto",
    "MEDICION ELECTRICA": "Medición eléctrica",
}


def dibujar_unidad(app, canvas, x, y, w, h, lado, etapa, tanques=None, carboneras=None, *, pdf=False):
    """En el gestor se reciben las listas provisorias y etapa es None."""
    if w <= 0 or h <= 0:
        return
    mar = app.es_maritimo()
    alto = 258 if mar else 540
    p = Lienzo(canvas, x, y, w, h, pdf=pdf, alto=alto)
    nombres = app.lista_tanques if tanques is None else tanques
    if pdf:
        canvas.saveState()
        canvas.setLineJoin(1)
    try:
        p.rect(0, 0, 1000, alto, "#FFFFFF")
        if mar:
            from .buque import dibujar_buque
            combustibles = app.lista_carbonera if carboneras is None else carboneras
            dibujar_buque(p, app, etapa, lado, nombres, combustibles)
        else:
            _terrestre(p, app, etapa, nombres)
    finally:
        if pdf:
            canvas.restoreState()


def _terrestre(p, app, etapa, nombres):
    tipo = app.get_tipo_medio()
    identificador = app.vars.get("car_patente" if app.es_camion() else "car_buque")
    unidad = identificador.get().strip() if identificador is not None else ""
    p.rect(10, 9, 5, 25, "#008476")
    p.text(26, 22, TITULOS.get(tipo, tipo), 22, "#102E46", True, "w", 365)
    p.text(405, 22, unidad, 16, "#234863", True, "w", 416)
    p.text(985, 22, etapa.upper() if etapa else "ESQUEMA", 15, "#007568", True, "e")
    p.line([(10, 46), (990, 46)], "#CDDDE4", 1.3)

    if tipo.startswith("TANQUE"):
        from .depositos import dibujar_tanque as dibujar
    elif tipo == "ESFERA DE GAS":
        from .depositos import dibujar_esfera as dibujar
    elif app.es_camion():
        from .camiones import dibujar_camion as dibujar
    elif app.es_ducto():
        from .redes import dibujar_ducto as dibujar
    elif app.es_electrico():
        from .redes import dibujar_electrica as dibujar
    else:
        raise ValueError(f"Tipo de medición desconocido: {tipo}")
    dibujar(p, app, etapa, nombres)
