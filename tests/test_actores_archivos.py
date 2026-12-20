# Migración de archivos anteriores y encabezados, sin crear ventanas.
from _base import appmod

a = object.__new__(appmod.PlanillaFinalApp)
antes = {
    "car_despachante": "DESP A", "car_cuit_desp": "20-11111111-1",
    "car_impexp": "FIRMA A", "car_cuit_impexp": "30-22222222-2",
    "car_ata": "AGENCIA A", "car_cuit_ata": "30-33333333-3",
}
docs = [
    {"numero": "A"},
    {"numero": "B", "impexp": "FIRMA B", "cuit_ata": "30-44444444-4"},
    {"numero": "C", "impexp": "firma a", "cuit_ata": "30333333333"},
]
for clave in ("_ddt_list", "_ddt_struct"):
    primero, otro, parcial = a._documentos_medicion({**antes, clave: docs})
    assert all(primero[k] == antes["car_" + k] for k in a.DDT_ACTOR_KEYS)
    assert otro["impexp"] == "FIRMA B" and not otro.get("cuit_impexp")
    assert otro["cuit_ata"] == "30-44444444-4" and not otro.get("ata")
    assert parcial["cuit_impexp"] == antes["car_cuit_impexp"]
    assert parcial["ata"] == antes["car_ata"]
    assert docs[0] == {"numero": "A"}  # no cambia el archivo de origen

sin_docs, = a._documentos_medicion({**antes, "_ddt_struct": []})
assert sin_docs["despachante"] == "DESP A"
assert a._data_tiene_contenido({"_ddt_list": docs})
assert a._data_tiene_contenido({"_ddt_struct": [{"ata": "AGENCIA A"}]})
assert not a._data_tiene_contenido({"_ddt_struct": [{}]})

a.ddt_data = [primero, otro, dict(primero)]
assert a._actores_pdf()["impexp"] == "FIRMA A (30-22222222-2) / FIRMA B"
assert a._actores_pdf(otro)["ata"] == "30-44444444-4"
assert a._actores_pdf({})["impexp"] == ""
print("test_actores_archivos OK")
