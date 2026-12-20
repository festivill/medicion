"""Cargos y denuncias reales en PDF y Word, sin abrir ventanas."""
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from _base import appmod, tk
from docx import Document
from reportlab.pdfgen.canvas import Canvas


def documento(numero, operador, cuit, agencia, cuit_ata):
    datos = dict(numero=numero, producto="GASOIL", kilos="1000", litros="1250",
                 densidad="0.8", impexp=operador, cuit_impexp=cuit,
                 ata=agencia, cuit_ata=cuit_ata)
    return {k: tk.StringVar(value=v) for k, v in datos.items()}


def comprobar(app, out, doc, otro, kilos, tipo):
    # Sin compresión, los datos ASCII del encabezado quedan legibles en el PDF.
    buf = BytesIO()
    canvas = Canvas(buf, pageCompression=0)
    app._generar_cargo_en_canvas(canvas, doc, kilos, 1000)
    canvas.save()
    pdf = buf.getvalue()
    assert ("INFORME DE " + tipo).encode() in pdf
    assert b"GLOBAL" not in pdf
    assert doc["numero"].get().encode() in pdf
    for nombre, cuit in (("impexp", "cuit_impexp"), ("ata", "cuit_ata")):
        if doc[nombre].get():
            assert any(doc[nombre].get().encode() in linea and
                       doc[cuit].get().encode() in linea for linea in pdf.splitlines()), nombre
    for campo in ("numero", "impexp", "cuit_impexp", "ata", "cuit_ata"):
        assert otro[campo].get().encode() not in pdf, campo

    ruta = app._generar_cargo_docx(doc, kilos, 1000, output_folder=out)
    word = Document(ruta)
    assert word.paragraphs[0].text == "INFORME DE " + tipo
    datos = {fila.cells[0].text: fila.cells[1].text for fila in word.tables[0].rows}
    assert datos["Documento"] == doc["numero"].get()
    assert datos["Operador / Imp-Exp"] == doc["impexp"].get()


with patch.object(tk, "_default_root", tk.Tcl()), TemporaryDirectory() as out:
    app = appmod.PlanillaFinalApp.__new__(appmod.PlanillaFinalApp)
    app.vars = {}
    app.funcionarios_data = []
    app.get_var("car_buque").set("BUQUE DE PRUEBA")
    for clave in app.DDT_ACTOR_KEYS:
        app.get_var("car_" + clave).set("GLOBAL-" + clave)

    a = documento("DOC-A", "OPERADOR-A", "30-11111111-1", "ATA-A", "30-22222222-2")
    b = documento("DOC-B", "OPERADOR-B", "30-33333333-3", "ATA-B", "30-44444444-4")
    app.ddt_data = [a, b]
    comprobar(app, out, a, b, 990, "CARGO TRIBUTARIO")
    comprobar(app, out, b, a, 970, "DENUNCIA")

    # Si se borra un dato, ni el primer documento ni la carátula lo reponen.
    for clave in ("impexp", "cuit_impexp", "ata", "cuit_ata"):
        b[clave].set("")
    comprobar(app, out, b, a, 990, "CARGO TRIBUTARIO")

print("test_cargos_actores OK")
