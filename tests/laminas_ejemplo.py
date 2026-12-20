"""Muestrario con datos ficticios. Uso: python tests/laminas_ejemplo.py archivo.pdf [resumen.pdf]"""
from pathlib import Path
import sys
from unittest.mock import patch

from _base import appmod, tk
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen.canvas import Canvas
from visualization.laminas import dibujar_unidad
from visualization.lienzo import Lienzo


def ejemplo(tipo):
    a = object.__new__(appmod.PlanillaFinalApp)
    a.vars = {}
    a.funcionarios_data, a.ddt_data = [], []
    a.is_loading_data = False
    a.norma_astm = tk.StringVar(value="1980")
    a.get_var("car_tipo_medio").set(tipo)
    a.get_var("car_tipo_nave").set(tipo)
    a._init_tanks_for_tipo(tipo)

    def cargar(prefijo, **datos):
        for k, v in datos.items():
            a.get_var(prefijo + k).set(str(v))

    cargar("car_", buque="Terminal Austral", patente="AC 000 XX", precinto="PR-008", radio_m=10,
           radio_camion=1.05, largo_camion=10.8)
    if a.es_maritimo():
        cargar("car_", buque="Estrella Austral")
        for lado, lectura in zip(("Popa", "Proa", "Babor", "Estribor"), (7.20, 6.40, 6.95, 6.65)):
            a.get_var("inicial_Calados " + lado).set(f"{lectura:.2f}")
        a.calc_trim("inicial")
    for i, nombre in enumerate(a.lista_tanques + a.lista_carbonera):
        prefijo = f"inicial_{nombre}_"
        if a.es_maritimo():
            pct = (62, 80, 77, 65, 84, 54, 49, 75, 40, 54, 87, 86, 74, 71, 28, 23, 14, 0, 55)[i]
            if a.es_gasero() and nombre not in a.lista_carbonera:
                if "GLP" in tipo:
                    cargar(prefijo, prod_name="GLP", presion=795 + i*5, temp_liq=round(18.5 + i*.3, 1))
                else:
                    cargar(prefijo, prod_name="GNL", vol_liq=23*pct, vol_vap=23*(100-pct))
            else:
                producto = "GASOIL" if i < 8 else "NAFTA" if i < 14 else "FUEL OIL"
                if "SLOP" in nombre:
                    producto = "SLOP"
                if "QUIMIQUERO" in tipo:
                    producto = "METANOL" if i < 6 else "SOLVENTE"
                if "CARBONERA" in nombre:
                    producto = "DIESEL"
                cargar(prefijo, prod_name=producto, alt_ref=10000, s_corr=10000-100*pct,
                       agua_s_real=400 if i in (4, 10, 16) else 0, vol_nat_prod=24810*pct)
        elif a.es_tierra():
            fijo = tipo == "TANQUE FIJO"
            cargar(prefijo, prod_name="GASOIL" if fijo else "NAFTA", alt_ref=12000,
                   s_tierra=7480 if fijo else 5920, tf_offset=0 if fijo else 80,
                   s_corr=7480 if fijo else 5840, agua_s_real=120 if fijo else 0,
                   vol_bruto=2349911 if fijo else 1834690, vol_nat_agua=37699 if fijo else 0, temp=17.8)
        elif a.es_esfera():
            cargar(prefijo, prod_name="GLP", esf_pres=860, esf_temp=16.5, esf_dens=527, vol_liq=610,
                   esf_masa="321.470", esf_fase="LÍQUIDA",
                   esf_vol_gas=round(a.calc_volumen_base_gas(610, 860, 16.5, a.calc_factor_z(860, 16.5)), 2))
        elif a.es_camion_gas():
            cargar(prefijo, prod_name="GLP", cg_pres=810, cg_temp=22, cg_dens=515,
                   cg_masa=12875, cg_vol="25,000.0",
                   cg_vol_gas=round(a.calc_volumen_base_gas(25, 810, 22, a.calc_factor_z(810, 22)), 2))
        elif a.es_camion():
            altura = (1540, 1050, 1680, 650, 1270, 1780)[i]
            cargar(prefijo, prod_name="NAFTA" if i in (1, 4) else "GASOIL", s_tierra=altura,
                   agua_s_real=65 if i == 2 else 0,
                   vol_bruto=round(a.calc_volumen_cilindro_horizontal(altura, 1.05, 1.8)))
        elif a.es_ducto():
            producto = {"OLEODUCTO": "CRUDO", "POLIDUCTO": "NAFTA", "GASODUCTO": "GAS NATURAL"}[tipo]
            cargar(prefijo, prod_name=producto, P_lin=4820, T_lin=18.5, caudal_mh=340,
                   cont_ini="93450.500", cont_fin="94210.500", vol_linea="760.000", pig_diam=24)
            if a.es_gasoducto():
                z = a.calc_factor_z(4820, 18.5)
                cargar(prefijo, Z=round(z, 5), vol_base=round(a.calc_volumen_base_gas(760, 4820, 18.5, z), 3))
            else:
                densidad = 830 if producto == "CRUDO" else 740
                cargar(prefijo, coriolis_kgh=340*densidad, masa_coriolis=760*densidad)
        elif a.es_electrico():
            cargar(prefijo, el_ini_act=13008, el_fin_act=13284, el_kwh_act=5520, el_ini_rea=4200,
                   el_fin_rea=4268, el_kwh_rea=1360, el_const=20, el_dem=82.5, el_V=380,
                   el_A=112, el_VA=42560, el_fp=round(a.calc_fp_kwh(5520, 1360), 4), el_fp_med=0.97, el_fases=3)
    return a


def catalogo(destino):
    w, h = landscape(A4)
    c = Canvas(str(destino), pagesize=(w, h))
    c.setTitle("Sistema de Medición · Láminas técnicas")
    c.setAuthor("Sistema de Medición")
    tipos = appmod.PlanillaFinalApp.TIPO_MEDIOS
    for i, tipo in enumerate(tipos, 1):
        a = ejemplo(tipo)
        c.bookmarkPage(tipo)
        c.addOutlineEntry(tipo, tipo)
        p = Lienzo(c, 0, 0, w, h, alto=h * 1000 / w)
        p.rect(0, 0, 1000, 7, "#00796E")
        p.text(36, 37, "SISTEMA DE MEDICIÓN     /     LÁMINAS TÉCNICAS", 12, "#52758A", True, "w")
        p.text(963, 37, f"{i:02d}    /    {len(tipos)}", 13, "#00796E", True, "e")
        if a.es_maritimo():
            p.text(36, 76, tipo, 22, "#102E46", True, "w")
            p.text(964, 76, "Perfil de carga y escora", 15, "#234863", False, "e")
            for y, lado in ((298, "BABOR"), (67, "ESTRIBOR")):
                dibujar_unidad(a, c, 30, y, w-60, 204, lado, "inicial", pdf=True)
            p.line([(36, 370), (964, 370)], "#B3CBD7")
        else:
            dibujar_unidad(a, c, 30, 64, w-60, 454, "AMBOS", "inicial", pdf=True)
        p.line([(36, 647), (964, 647)], "#B3CBD7")
        p.text(36, 672, "EJEMPLO CON DATOS FICTICIOS", 11, "#00796E", True, "w")
        p.text(964, 672, "Esquema ilustrativo sin escala", 12, "#52758A", False, "e")
        c.showPage()
    c.save()


def resumen(destino):
    """Una selección de los dibujos a modo de portada, sin datos de la instalación."""
    w, h = 1060, 924
    c = Canvas(str(destino), pagesize=(w, h))
    c.setAuthor("Sistema de Medición")
    c.setTitle("Medición · Selección de láminas técnicas")
    p = Lienzo(c, 0, 0, w, h, alto=h * 1000 / w)
    p.rect(0, 0, 1000, 6, "#00796E")
    p.text(28, 33, "MEDICIÓN   /   LÁMINAS TÉCNICAS", 15, "#102E46", True, "w")
    p.text(972, 33, "DATOS FICTICIOS", 11, "#00796E", True, "e")
    for y in (53, 310, 587):
        p.line([(28, y), (972, y)], "#B3CBD7")
    p.line([(500, 325), (500, 852)], "#B3CBD7")
    dibujar_unidad(ejemplo("BUQUE"), c, 30, 602, 1000, 258, "BABOR", "inicial", pdf=True)
    for i, tipo in enumerate(("TANQUE FIJO", "CAMION CISTERNA", "GASODUCTO", "MEDICION ELECTRICA")):
        x, y = 30 + (i % 2) * 515, 310 - (i // 2) * 293
        dibujar_unidad(ejemplo(tipo), c, x, y, 485, 262, "AMBOS", "inicial", pdf=True)
    c.showPage()
    c.save()


if __name__ == "__main__":
    with patch.object(tk, "_default_root", tk.Tcl()):
        catalogo(Path(sys.argv[1]))
        if len(sys.argv) > 2:
            resumen(Path(sys.argv[2]))
