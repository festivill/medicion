# Alta real de documentos, plantillas y persistencia de los actores.
import json
import os
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, simpledialog
from _base import nueva_app, setup_buque
from mixins import persistencia


def buscar(padre, clase, texto=None):
    for w in padre.winfo_children():
        if isinstance(w, clase) and (texto is None or w.cget("text").strip() == texto):
            return w
        hijo = buscar(w, clase, texto)
        if hijo is not None:
            return hijo


root, a, out = nueva_app()
setup_buque(a)
persistencia._app_dir = a._caratulas_dir = lambda: Path(out)
anteriores = set(a.ACTORES_CARATULA_ANTIGUA)
assert anteriores.isdisjoint(a.vars)
actores = {
    "despachante": "DESP A", "cuit_desp": "20-11111111-1",
    "impexp": "FIRMA A", "cuit_impexp": "30-22222222-2",
    "ata": "AGENCIA A", "cuit_ata": "",
}
d1, = a.ddt_data
d1["numero"].set("DOC-1")
for k, v in actores.items():
    d1[k].set(v)

a.popup_tipo_documento()
buscar(root.grab_current(), tk.Button, "ACEPTAR").invoke()
d1, d2 = a.ddt_data
assert d2["numero"].get() and all(d2[k].get() == v for k, v in actores.items())
d2["impexp"].set("FIRMA B")
d2["cuit_ata"].set("30-33333333-3")
assert d1["impexp"].get() == "FIRMA A"
assert not a._actores_primer_documento()["cuit_ata"]
d2["boton_copiar"].invoke()
assert all(d2[k].get() == v for k, v in actores.items())

# Una plantilla vieja no debe volver a cargar datos generales ni tocar los documentos.
simpledialog.askstring = lambda *args, **kw: "plantilla"
a.get_var("car_mani").set("NO GUARDAR")
a.guardar_caratula()
plantilla = Path(out) / "plantilla.json"
datos = json.loads(plantilla.read_text(encoding="utf-8"))
assert datos["car_buque"] == "TEST SHIP" and datos["_tipo_medio"] == "BUQUE"
assert "car_mani" not in datos and anteriores.isdisjoint(datos)
datos.update(car_buque="OTRO BUQUE", car_impexp="ANTERIOR")
plantilla.write_text(json.dumps(datos), encoding="utf-8")
a.cargar_caratula()
buscar(root.grab_current(), tk.Listbox).selection_set(0)
buscar(root.grab_current(), tk.Button, "Cargar").invoke()
assert a.get_var("car_buque").get() == "OTRO BUQUE"
assert anteriores.isdisjoint(a.vars) and d1["impexp"].get() == "FIRMA A"

# Un dato borrado en el segundo documento sigue en blanco al reabrir.
d2["impexp"].set("")
d2["cuit_impexp"].set("")
a.get_var("car_impexp").set("ANTERIOR")
assert not a._ddt_actor(d2, "impexp")
meg = Path(out) / "prueba.meg"
filedialog.asksaveasfilename = filedialog.askopenfilename = lambda **kw: str(meg)
a.guardar_datos_manual()
a.auto_save_loop()
os.environ.pop("MEDICION_SKIP_AUTOLOAD", None)
for archivo, abrir in ((meg, a.cargar_datos), (Path(out) / "autosave.json", a._recuperar_autosave)):
    assert anteriores.isdisjoint(json.loads(archivo.read_text()))
    a.ddt_data[1]["impexp"].set("CAMBIO SIN GUARDAR")
    abrir()
    primero, segundo = a.ddt_data
    assert all(primero[k].get() == v for k, v in actores.items())
    assert not segundo["impexp"].get() and not segundo["cuit_impexp"].get()
    assert segundo["despachante"].get() == "DESP A"

root.destroy()
print("test_actores_caratulas OK")
