"""Probar las 15 modalidades sin abrir ventanas y sin cargar datos del usuario."""
from io import BytesIO
from unittest.mock import patch

from laminas_ejemplo import appmod, tk, ejemplo, Canvas, landscape, A4
from visualization.buque import _datos_tanque


class Registro:
    """Captura los textos enviados a Tk, incluyendo los de la guía sin medición."""
    def __init__(self):
        self.textos = []

    def create_text(self, x, y, text, **estilo):
        assert 0 <= x <= 1000 and 0 <= y <= 540, (x, y, text)
        self.textos.append(text)

    def forma(self, *args, **kwargs):
        pass

    create_line = create_rectangle = create_polygon = create_oval = forma


def verificar_vistas(a, lado):
    antes = {k: v.get() for k, v in a.vars.items()}
    for etapa in ("inicial", "final", None):
        cv = Registro()
        a.dibujar_unidad_tk(cv, 0, 0, 1000, 540, lado, etapa)
        assert ("ESQUEMA" if not etapa else etapa.upper()) in cv.textos
        if etapa != "inicial":
            assert not any("%" in txt for txt in cv.textos if txt[:1].isdigit()), cv.textos
        if a.get_tipo_medio() == "BUQUE" and etapa == "inicial":
            assert ("62%" if lado == "BABOR" else "80%") in cv.textos
            assert ("77%" in cv.textos) == (lado == "BABOR")
        if a.get_tipo_medio() == "BUQUE GASERO/GLP" and etapa == "inicial":
            assert "795 kPa" in cv.textos and "18.5 °C" in cv.textos
    assert antes == {k: v.get() for k, v in a.vars.items()}


with patch.object(tk, "_default_root", tk.Tcl()):
    for tipo in appmod.PlanillaFinalApp.TIPO_MEDIOS:
        app = ejemplo(tipo)
        for lado in (("BABOR", "ESTRIBOR") if app.es_maritimo() else ("AMBOS",)):
            verificar_vistas(app, lado)
        buf = BytesIO()
        pdf = Canvas(buf, pagesize=landscape(A4))
        app.generar_reporte_tecnico_global("PRUEBA", "", shared_canvas=pdf)
        pdf.save()
        assert buf.getvalue().startswith(b"%PDF-")

    a = ejemplo("BUQUE")
    assert _datos_tanque(a, "inicial", "TK 3 BABOR", False)[1:3] == (.84, .04)
    assert _datos_tanque(a, "final", "CARBONERA 1", False)[1] is None
    assert _datos_tanque(a, "inicial", "SLOP ESTRIBOR", False)[1] == 0
    a = ejemplo("BUQUE METANERO/GNL")
    assert _datos_tanque(a, "inicial", "TANQUE 1", True)[1] == .62
    a.get_var("inicial_TANQUE 1_vol_vap").set("")
    assert _datos_tanque(a, "inicial", "TANQUE 1", True)[1] is None
    for tipo in ("TANQUE FIJO", "TANQUE FLOTANTE"):
        a = ejemplo(tipo)
        a.get_var("inicial_Modo_Sondaje").set("ULLAGE (espacio libre)")
        prefijo = "inicial_" + a.lista_tanques[0] + "_"
        a.get_var(prefijo + "s_corr").set("3000")
        for ref in ("12000", ""):
            a.get_var(prefijo + "alt_ref").set(ref)
            cv = Registro()
            a.dibujar_unidad_tk(cv, 0, 0, 1000, 540, "AMBOS", "inicial")
            assert ("75.0 %" if ref else "Sin escala") in cv.textos

print("test_laminas OK")
