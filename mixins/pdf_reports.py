"""Generación de PDFs: reporte técnico global, planillas, dibujos ReportLab.

Extraído de app.py sin modificaciones (refactor modular v1.5).
"""
import hashlib

try:
    _real_md5 = hashlib.md5
    def patched_md5(data=b'', **kwargs):
        # Eliminamos el argumento 'usedforsecurity' si existe, porque Python 3.8 no lo entiende
        if 'usedforsecurity' in kwargs:
            del kwargs['usedforsecurity']
        return _real_md5(data, **kwargs)
    hashlib.md5 = patched_md5
except:
    pass


import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader, simpleSplit
import json
import os
from datetime import datetime
import math
import base64
from io import BytesIO
import ctypes
import re
import platform
import subprocess
import traceback
import sqlite3, pathlib

from db import (
    _get_db_path, _init_db,
    db_buscar_funcionarios, db_guardar_funcionario,
    db_todos_funcionarios, db_eliminar_funcionario,
    _get_aduana_db_path, _init_aduana_db,
    db_get_aduanas, db_guardar_aduana, db_eliminar_aduana,
    db_get_lugares_operativos, db_guardar_lugar_operativo,
    db_eliminar_lugar_operativo,
    _init_funciones_db,
    db_get_funciones, db_guardar_funcion, db_eliminar_funcion,
)
from assets.icons import ICON_WINDOW_B64, ICON_REPORT_B64
from visualization.laminas import dibujar_unidad
from applog import app_dir as _app_dir, instalar_hooks as _instalar_hooks


class PdfReportsMixin:
    def preview_pdf_temp(self):
        """Genera PDF temporal con TODOS los reportes y lo abre."""
        import tempfile
        try:
            tmpdir = tempfile.gettempdir()
            tmp_path = os.path.join(tmpdir, "_preview_medicion.pdf")
            c_pdf = canvas.Canvas(tmp_path, pagesize=landscape(A4))
            all_tanks = self.lista_tanques + self.lista_carbonera
            report_count = 0

            # 1. Reporte técnico global
            try:
                self.generar_reporte_tecnico_global("PREVIEW", "", shared_canvas=c_pdf)
                report_count += 1
            except: pass

            # 2. Reporte general
            try:
                self.generar_un_reporte("PREVIEW", all_tanks, is_partial=False, output_folder="", shared_canvas=c_pdf)
                report_count += 1
            except: pass

            # 3. Reportes por documento
            mapa = {}
            for tk_name in all_tanks:
                d_ini = self.get_var(f"inicial_{tk_name}_ddt_assign").get()
                d_fin = self.get_var(f"final_{tk_name}_ddt_assign").get()
                if d_ini:
                    if d_ini not in mapa: mapa[d_ini] = []
                    if tk_name not in mapa[d_ini]: mapa[d_ini].append(tk_name)
                if d_fin and d_fin != d_ini:
                    if d_fin not in mapa: mapa[d_fin] = []
                    if tk_name not in mapa[d_fin]: mapa[d_fin].append(tk_name)
            modes = [("SEGÚN_LAB", "dens_lab"), ("SEGÚN_DOC", "dens_doc"), ("SEGÚN_SAL", "dens_salida")]
            for ddt_num, tanks in mapa.items():
                ddt_obj = next((d for d in self.ddt_data if d["numero"].get() == ddt_num), None)
                if not ddt_obj: continue
                for suffix, mode_key in modes:
                    try:
                        self.generar_un_reporte(f"P_{suffix}", tanks, is_partial=True, ddt_obj=ddt_obj, output_folder="", density_mode_key=mode_key, shared_canvas=c_pdf)
                        report_count += 1
                    except: pass

            c_pdf.save()
            if report_count == 0:
                messagebox.showwarning("Vista Previa", "No se pudo generar ningún reporte.")
                return
            if platform.system() == 'Windows': os.startfile(tmp_path)
            elif platform.system() == 'Darwin': subprocess.call(('open', tmp_path))
            else: subprocess.call(('xdg-open', tmp_path))
        except Exception as e:
            traceback.print_exc()
            messagebox.showerror("Error", f"No se pudo generar la vista previa:\n{e}")

    def generar_con_seleccion(self):
        """Diálogo para seleccionar qué reportes generar."""
        dlg = tk.Toplevel(self.root)
        dlg.title("Seleccionar Reportes a Generar")
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.update_idletasks()
        try:
            dlg.state("zoomed")
        except:
            try:
                dlg.attributes("-zoomed", True)
            except:
                _sw, _sh = dlg.winfo_screenwidth(), dlg.winfo_screenheight()
                dlg.geometry(f"{_sw}x{_sh}+0+0")

        tk.Label(dlg, text="Seleccione los reportes a incluir en el PDF:", font=("Arial", 8, "bold"), bg="#1B3A5C", fg="white").pack(fill="x", ipady=10)

        # --- BARRA INFERIOR PRIMERO ---
        f_bot = tk.Frame(dlg, bg="#2C3E50", height=60)
        f_bot.pack(side="bottom", fill="x")
        f_bot.pack_propagate(False)

        # --- ÁREA PRINCIPAL: 2 columnas izq/der ---
        f_main = tk.Frame(dlg)
        f_main.pack(fill="both", expand=True, padx=15, pady=8)
        f_main.columnconfigure(0, weight=1)
        f_main.columnconfigure(1, weight=1)

        # COLUMNA IZQUIERDA: Globales + Control
        f_izq = ttk.LabelFrame(f_main, text=" Opciones Generales ", padding=10)
        f_izq.grid(row=0, column=0, sticky="nsew", padx=(0,8), pady=4)

        # COLUMNA DERECHA: Documentos (se rellena abajo)
        f_der = ttk.LabelFrame(f_main, text=" Reportes por Documento ", padding=10)
        f_der.grid(row=0, column=1, sticky="nsew", padx=(8,0), pady=4)

        # Alias sf → f_izq para el código existente de checkboxes globales y control
        sf = f_izq

        var_global = tk.BooleanVar(value=True)
        var_general = tk.BooleanVar(value=True)

        ttk.Checkbutton(sf, text="Reporte Técnico Global (Memoria de Cálculo)", variable=var_global).pack(anchor="w", pady=6)
        ttk.Checkbutton(sf, text="Reporte General (Todos los tanques)", variable=var_general).pack(anchor="w", pady=6)

        # --- TIPO DE CONTROL ---
        ttk.Separator(sf, orient="horizontal").pack(fill="x", pady=6)
        f_ctrl = ttk.LabelFrame(sf, text="Tipo de Control (afecta planillas y reportes de cargo)")
        f_ctrl.pack(fill="x", padx=5, pady=4)
        tk.Label(f_ctrl, text="Seleccione según qué se realizó el control:", font=("Arial", 9)).pack(anchor="w", padx=10, pady=2)
        var_ctrl_doc = tk.BooleanVar(value=True)
        var_ctrl_sal = tk.BooleanVar(value=False)
        var_ctrl_lab = tk.BooleanVar(value=False)
        ttk.Checkbutton(f_ctrl, text="Por Documento (planillas y cargos segun documento declarado)", variable=var_ctrl_doc).pack(anchor="w", padx=20)
        ttk.Checkbutton(f_ctrl, text="Por Salida de Zona Primaria (planillas y cargos segun salida)", variable=var_ctrl_sal).pack(anchor="w", padx=20)
        ttk.Checkbutton(f_ctrl, text="Por Analisis de Laboratorio (planillas y cargos segun lab)", variable=var_ctrl_lab).pack(anchor="w", padx=20)

        # ── COLUMNA DERECHA: Documentos ──
        # redirigir a f_der
        sf_doc = f_der
        ttk.Label(sf_doc, text="Reportes por Documento:", font=("Arial", 8, "bold")).pack(anchor="w", pady=(0,4))
        all_tanks = self.lista_tanques + self.lista_carbonera
        mapa = {}
        for tk_name in all_tanks:
            d_ini = self.get_var(f"inicial_{tk_name}_ddt_assign").get()
            d_fin = self.get_var(f"final_{tk_name}_ddt_assign").get()
            if d_ini:
                if d_ini not in mapa: mapa[d_ini] = []
                if tk_name not in mapa[d_ini]: mapa[d_ini].append(tk_name)
            if d_fin and d_fin != d_ini:
                if d_fin not in mapa: mapa[d_fin] = []
                if tk_name not in mapa[d_fin]: mapa[d_fin].append(tk_name)

        doc_vars = {}
        mode_vars = {}
        for ddt_num in mapa:
            ddt_obj = next((d for d in self.ddt_data if d["numero"].get() == ddt_num), None)
            if not ddt_obj: continue
            tipo = ddt_obj["tipo_doc"].get() if "tipo_doc" in ddt_obj else "Detallada"
            prod = ddt_obj["producto"].get()
            n_tanks = len(mapa[ddt_num])

            f_doc = ttk.LabelFrame(sf_doc, text=f"Doc: {ddt_num} ({tipo}) - {prod} - {n_tanks} tanques")
            f_doc.pack(fill="x", pady=4, padx=5)

            var_lab = tk.BooleanVar(value=True)
            var_doc = tk.BooleanVar(value=True)
            var_sal = tk.BooleanVar(value=True)
            ttk.Checkbutton(f_doc, text="Según Laboratorio", variable=var_lab).pack(anchor="w", padx=10)
            ttk.Checkbutton(f_doc, text="Según Documento", variable=var_doc).pack(anchor="w", padx=10)
            ttk.Checkbutton(f_doc, text="Según Salida", variable=var_sal).pack(anchor="w", padx=10)

            doc_vars[ddt_num] = True  # siempre incluido si tiene modos
            mode_vars[ddt_num] = {"lab": var_lab, "doc": var_doc, "sal": var_sal}

        if not mapa:
            tk.Label(sf_doc, text="(No hay documentos asignados a tanques)", fg="gray", font=("Arial", 9, "italic")).pack(anchor="w", padx=10, pady=5)

        # Botones en f_bot (ya creado arriba)
        def seleccionar_todos():
            var_global.set(True); var_general.set(True)
            for mvs in mode_vars.values():
                for v in mvs.values(): v.set(True)
        def deseleccionar_todos():
            var_global.set(False); var_general.set(False)
            for mvs in mode_vars.values():
                for v in mvs.values(): v.set(False)

        tk.Button(f_bot, text="Seleccionar Todo", font=("Arial", 10), bg="#5D6D7E", fg="white", command=seleccionar_todos).pack(side="left", padx=10, pady=10)
        tk.Button(f_bot, text="Deseleccionar Todo", font=("Arial", 9), bg="#5D6D7E", fg="white", command=deseleccionar_todos).pack(side="left", padx=5, pady=10)

        def generar():
            # Detectar REMO que NO se pueden resolver automáticamente
            # (cuando el número no tiene el código de aduana embebido)
            remo_decisions = {}
            for ddt_num in mapa:
                ddt_obj_chk = next((d for d in self.ddt_data if d["numero"].get() == ddt_num), None)
                if ddt_obj_chk:
                    info = self.inferir_tipo_operacion(ddt_obj_chk)
                    if info["necesita_pregunta"]:
                        # Solo llega aquí si no pudo determinarse automáticamente
                        dlg_remo = tk.Toplevel(dlg)
                        dlg_remo.title("REMO - Confirmar direccion")
                        dlg_remo.transient(dlg)
                        dlg_remo.grab_set()
                        dlg_remo.update_idletasks()
                        sw2, sh2 = dlg_remo.winfo_screenwidth(), dlg_remo.winfo_screenheight()
                        dlg_remo.geometry(f"540x260+{(sw2-540)//2}+{(sh2-260)//2}")
                        tk.Label(dlg_remo, text=f"REMO: {ddt_num}", font=("Arial", 8, "bold"), bg="#1B3A5C", fg="white").pack(fill="x", ipady=6)
                        tk.Label(dlg_remo, text="No se pudo determinar la direccion automaticamente.\nIndique si la operacion REMO es a la CARGA o DESCARGA:",
                                 font=("Arial", 10), wraplength=500, justify="center").pack(pady=10)
                        var_remo_d = tk.StringVar(value="remo_descarga")
                        f_remo_d = ttk.Frame(dlg_remo); f_remo_d.pack(pady=5)
                        tk.Radiobutton(f_remo_d, text="A la DESCARGA (aduana origen distinta - Art. 954 C.A.)",
                                       variable=var_remo_d, value="remo_descarga", font=("Arial", 10)).pack(anchor="w", padx=20)
                        tk.Radiobutton(f_remo_d, text="A la CARGA (misma aduana - Art. 959 C.A.)",
                                       variable=var_remo_d, value="remo_carga", font=("Arial", 10)).pack(anchor="w", padx=20)
                        def _ok_remo_d(key=ddt_num):
                            remo_decisions[key] = var_remo_d.get()
                            dlg_remo.destroy()
                        tk.Button(dlg_remo, text="Confirmar", bg="#2E7D32", fg="white",
                                  font=("Arial", 8, "bold"), command=_ok_remo_d).pack(pady=8)
                        dlg_remo.wait_window()
                        if ddt_num not in remo_decisions:
                            remo_decisions[ddt_num] = "remo_descarga"
            dlg.destroy()
            self._generar_reportes_seleccionados(var_global.get(), var_general.get(), mapa, mode_vars,
                                                  ctrl_doc=var_ctrl_doc.get(), ctrl_sal=var_ctrl_sal.get(),
                                                  ctrl_lab=var_ctrl_lab.get(), remo_decisions=remo_decisions)

        def _generar_con_tributos():
            generar()   # first calls generar() which destroys dlg

        tk.Button(f_bot, text="  GENERAR PDF", bg="#27AE60", fg="white", font=("Arial", 8, "bold"),
                  command=generar, cursor="hand2").pack(side="right", padx=20, pady=8, ipadx=14, ipady=5)
        tk.Button(f_bot, text="⚖ TRIBUTOS", bg="#7B1FA2", fg="white", font=("Arial", 8, "bold"),
                  command=lambda: self.dialogo_tributos(dlg)).pack(side="right", padx=6, pady=8)
        tk.Button(f_bot, text="Cancelar", font=("Arial", 9), bg="#E74C3C", fg="white",
                  command=dlg.destroy).pack(side="right", padx=5, pady=10)

    def _generar_reportes_seleccionados(self, inc_global, inc_general, mapa, mode_vars, ctrl_doc=True, ctrl_sal=False, ctrl_lab=False, remo_decisions=None):
        """Genera solo los reportes seleccionados."""
        target_dir = filedialog.askdirectory(title="Seleccione carpeta destino")
        if not target_dir: return
        errors = []
        all_tanks = self.lista_tanques + self.lista_carbonera

        clean_buque = self.clean_filename(self.get_var('car_buque').get())
        if not clean_buque: clean_buque = "Reporte"
        _fecha_str = datetime.now().strftime("%Y%m%d")
        unified_path = os.path.join(target_dir, f"Reporte_Completo_{clean_buque}_{_fecha_str}.pdf")

        # === PASO 1: PRE-CALCULAR CARGOS/DENUNCIAS ANTES DE ABRIR EL CANVAS ===
        # Determinar modo_comp desde ctrl flags
        if ctrl_lab:
            modo_forzado = "laboratorio"
        elif ctrl_sal:
            modo_forzado = "salida"
        else:
            modo_forzado = "documento"

        # Pre-calcular diferencias para todos los documentos
        cargos_pendientes = []
        for ddt_num, tanks in mapa.items():
            ddt_obj = next((d for d in self.ddt_data if d["numero"].get() == ddt_num), None)
            if not ddt_obj: continue
            try:
                # Kilos vacío: para líquidos se calculan acá igual que la planilla
                # (NETO = bruto − agua, × VCF × densidad según modo) para que el
                # cargo/denuncia coincida exactamente con el PDF. Para otros tipos
                # se usan los kv_* pre-calculados de la UI.
                _tm_cp = self.get_tipo_medio()
                _es_liq_cp = _tm_cp in ("BUQUE","BARCAZA","BUQUE QUIMIQUERO","DRAFT SURVEY",
                                        "TANQUE FIJO","TANQUE FLOTANTE","CAMION CISTERNA")
                dens_key_cp = "dens_lab" if modo_forzado == "laboratorio" else ("dens_salida" if modo_forzado == "salida" else "dens_doc")
                kv_suffix = "kv_lab" if modo_forzado == "laboratorio" else ("kv_sal" if modo_forzado == "salida" else "kv_doc")
                sum_kv_i = 0; sum_kv_f = 0
                for tk_name in tanks:
                    for etapa in ["inicial", "final"]:
                        if _es_liq_cp:
                            d_raw = self.get_var(f"{etapa}_{tk_name}_{dens_key_cp}").get()
                            if not d_raw: d_raw = self.get_var(f"{etapa}_{tk_name}_dens_lab").get()
                            d_v = self.parse_float(d_raw)
                            tbl_v = self.get_var(f"{etapa}_{tk_name}_tabla_vcf").get() or "54B (Combustibles)"
                            t_v = self.parse_float(self.get_var(f"{etapa}_{tk_name}_temp").get())
                            neto_v = self.interpolar_prod(etapa, tk_name) - self.interpolar_agua(etapa, tk_name)
                            vcf_v = self.calc_vcf(d_v, t_v, tbl_v) if d_v > 0 else 1.0
                            _dg = d_v / 1000.0 if d_v > 2.0 else d_v
                            val_kv = neto_v * vcf_v * _dg if _dg > 0 else 0.0
                        else:
                            raw_kv = self.get_var(f"{etapa}_{tk_name}_{kv_suffix}").get()
                            try: val_kv = float(str(raw_kv).replace(",","")) if raw_kv and str(raw_kv).replace(".","").replace("-","").replace(",","").isdigit() else 0.0
                            except: val_kv = 0.0
                        if etapa == "inicial": sum_kv_i += val_kv
                        else:                  sum_kv_f += val_kv
                dif_kv = sum_kv_i - sum_kv_f
                doc_k = self.parse_float(ddt_obj["kilos"].get())
                sal_k = sum(self.parse_float(s["kilos"].get()) for s in ddt_obj["salidas"]) if ddt_obj.get("salidas") else 0
                # LAB: kv_lab vs salidas | SAL/DOC: kv vs documento
                target_k = sal_k if (modo_forzado == "laboratorio" and sal_k > 0) else (doc_k if doc_k > 0 else 1)
                diff_k = dif_kv - target_k
                permil_k_val = (diff_k / target_k * 1000) if target_k != 0 else 0
                if abs(permil_k_val) > 6.0:
                    cargos_pendientes.append({
                        "ddt_obj": ddt_obj, "dif_kv": dif_kv,
                        "target_k": target_k, "modo": modo_forzado
                    })
            except Exception as _precalc_err:
                traceback.print_exc()
                messagebox.showerror("Error pre-calculo cargo", f"Error calculando diferencias para {ddt_num}:\n{_precalc_err}")

        # Resolver tipo de operación para cargos (REMO automático o remo_decisions)
        if remo_decisions is None: remo_decisions = {}
        for cp in cargos_pendientes:
            info_op = self.inferir_tipo_operacion(cp["ddt_obj"])
            if info_op["necesita_pregunta"]:
                num_doc = cp["ddt_obj"]["numero"].get()
                remo_tipo = remo_decisions.get(num_doc, "remo_descarga")
                info_op["tipo"] = remo_tipo
                if remo_tipo == "remo_carga":
                    info_op["art_principal"] = "Art. 959 del Código Aduanero"
                    info_op["art_inc"] = "Art. 959 inc. c) C.A."
                    info_op["descripcion"] = "TRANSFERENCIA DE COMBUSTIBLE A LA CARGA (REMO)"
                else:
                    info_op["descripcion"] = "TRANSFERENCIA DE COMBUSTIBLE A LA DESCARGA (REMO)"
            cp["tipo_operacion_info"] = info_op

        # === PASO 2: SI HAY CARGOS, PREGUNTAR FORMATO ===
        modo_cargo_export = "pdf"   # default: embebido en PDF
        if cargos_pendientes:
            _dlg_fmt = tk.Toplevel(self.root)
            _dlg_fmt.title("Formato de Informes de Cargo/Denuncia")
            _dlg_fmt.transient(self.root)
            _dlg_fmt.grab_set()
            _dlg_fmt.update_idletasks()
            _sw, _sh = _dlg_fmt.winfo_screenwidth(), _dlg_fmt.winfo_screenheight()
            _dlg_fmt.geometry(f"500x220+{(_sw-500)//2}+{(_sh-220)//2}")
            _n_inf = len(cargos_pendientes)
            _tipos = sum(1 for cp in cargos_pendientes if cp["target_k"] and abs((cp["dif_kv"]-cp["target_k"])/cp["target_k"]*100) >= 2.0)
            _tipos_str = []
            for cp in cargos_pendientes:
                _dk = cp["dif_kv"] - cp["target_k"]
                _pct = abs(_dk/cp["target_k"]*100) if cp["target_k"] else 0
                _tipos_str.append("Denuncia" if _pct >= 2.0 else "Cargo")
            _resumen = ", ".join(f"{cp['ddt_obj']['numero'].get()} ({t})" for cp, t in zip(cargos_pendientes, _tipos_str))
            tk.Label(_dlg_fmt, text=f"Se generarán {_n_inf} informe(s):", font=("Arial", 8, "bold"), bg="#1B3A5C", fg="white").pack(fill="x", ipady=6)
            tk.Label(_dlg_fmt, text=_resumen, font=("Arial", 9), wraplength=480, justify="center", fg="#333").pack(pady=6)
            tk.Label(_dlg_fmt, text="¿Cómo desea los informes de cargo/denuncia?", font=("Arial", 10)).pack(pady=(4,2))
            _var_fmt = tk.StringVar(value="pdf")
            _f_opts = ttk.Frame(_dlg_fmt); _f_opts.pack(pady=4)
            tk.Radiobutton(_f_opts, text="[PDF]  Embebidos al inicio del PDF unificado",
                           variable=_var_fmt, value="pdf", font=("Arial", 10)).pack(anchor="w", padx=30)
            tk.Radiobutton(_f_opts, text="[WORD] Documentos Word/LibreOffice (.docx) separados",
                           variable=_var_fmt, value="docx", font=("Arial", 10)).pack(anchor="w", padx=30)
            _fmt_ok = [False]
            def _fmt_aceptar():
                _fmt_ok[0] = True; _dlg_fmt.destroy()
            tk.Button(_dlg_fmt, text="Continuar →", bg="#27AE60", fg="white", font=("Arial", 8, "bold"),
                      command=_fmt_aceptar).pack(pady=8)
            _dlg_fmt.wait_window()
            if not _fmt_ok[0]: return  # usuario cerró el diálogo
            modo_cargo_export = _var_fmt.get()
            # ── Paso 2b: Configurar tributos ────────────────────────────
            if not self.dialogo_tributos():
                return  # usuario canceló

        # === PASO 3: CREAR CANVAS ===
        try:
            c = canvas.Canvas(unified_path, pagesize=A4)  # portrait para cargos primero
        except Exception as e:
            traceback.print_exc()
            messagebox.showerror("Error", f"No se pudo crear el PDF:\n{e}")
            return

        report_count = 0
        cargo_count = 0

        # === PASO 4a: CARGOS EN PDF (si modo pdf, al principio) ===
        if modo_cargo_export == "pdf":
            for cp in cargos_pendientes:
                info_op = cp.get("tipo_operacion_info", {})
                try:
                    self._generar_cargo_en_canvas(
                        c,
                        cp["ddt_obj"], cp["dif_kv"],
                        cp["target_k"],
                        ctrl_doc=ctrl_doc, ctrl_sal=ctrl_sal, ctrl_lab=ctrl_lab,
                        modo_comp_forzado=cp["modo"],
                        tipo_operacion=info_op.get("tipo","importacion"),
                        tipo_operacion_info=info_op
                    )
                    cargo_count += 1
                except Exception as _cargo_err:
                    traceback.print_exc()
                    messagebox.showerror("Error en Cargo/Denuncia",
                        f"Error generando cargo para {cp['ddt_obj']['numero'].get()}:\n{_cargo_err}")

        # === PASO 4b: CAMBIAR A LANDSCAPE Y GENERAR REPORTES ===
        # Cambiar tamaño de página para los reportes (landscape A4)
        c.setPageSize(landscape(A4))

        modes_map = [
            ("lab", "SEGÚN_LABORATORIO", "dens_lab"),
            ("doc", "SEGÚN_DOCUMENTO", "dens_doc"),
            ("sal", "SEGÚN_SALIDA", "dens_salida")
        ]

        if inc_global:
            try:
                self.generar_reporte_tecnico_global("DETALLE_TECNICO_GLOBAL", target_dir, shared_canvas=c)
                report_count += 1
            except Exception as e:
                traceback.print_exc()
                errors.append(f"Reporte Técnico Global: {str(e)}")

        if inc_general:
            try:
                self.generar_un_reporte("GENERAL", all_tanks, is_partial=False, output_folder=target_dir, shared_canvas=c)
                report_count += 1
            except Exception as e:
                traceback.print_exc()
                errors.append(f"Reporte General: {str(e)}")

        for ddt_num, tanks in mapa.items():
            ddt_obj = next((d for d in self.ddt_data if d["numero"].get() == ddt_num), None)
            if not ddt_obj: continue
            safe_doc_num = self.clean_filename(ddt_num)
            if not safe_doc_num: safe_doc_num = "SinNombre"
            mvars = mode_vars.get(ddt_num, {})
            for mode_key, suffix, density_key in modes_map:
                if mode_key in mvars and mvars[mode_key].get():
                    try:
                        self.generar_un_reporte(f"DOC_{safe_doc_num}_{suffix}", tanks, is_partial=True, ddt_obj=ddt_obj, output_folder=target_dir, density_mode_key=density_key, shared_canvas=c)
                        report_count += 1
                    except Exception as e:
                        traceback.print_exc()
                        errors.append(f"Reporte {ddt_num} ({suffix}): {str(e)}")



        # === PASO 5: GUARDAR PDF ===
        c.save()

        if errors:
            msg = "Algunos reportes fallaron:\n" + "\n".join(errors[:5])
            if len(errors) > 5: msg += "\n..."
            messagebox.showerror("Errores de Generación", msg)

        # === PASO 6: SI DOCX, GENERAR WORD PARA CADA CARGO ===
        docx_paths = []
        if modo_cargo_export == "docx" and cargos_pendientes:
            for cp in cargos_pendientes:
                info_op = cp.get("tipo_operacion_info", {})
                try:
                    docx_path = self._generar_cargo_docx(
                        cp["ddt_obj"], cp["dif_kv"], cp["target_k"],
                        ctrl_doc=ctrl_doc, ctrl_sal=ctrl_sal, ctrl_lab=ctrl_lab,
                        modo_comp_forzado=cp["modo"],
                        tipo_operacion=info_op.get("tipo", "importacion"),
                        tipo_operacion_info=info_op,
                        output_folder=target_dir
                    )
                    if docx_path:
                        docx_paths.append(docx_path)
                        cargo_count += 1
                except Exception as _docx_err:
                    traceback.print_exc()
                    messagebox.showerror("Error Word", f"Error generando .docx para {cp['ddt_obj']['numero'].get()}:\n{_docx_err}")

        total = report_count + cargo_count
        if total == 0:
            messagebox.showwarning("Atención", "No se generaron reportes.")
        else:
            if modo_cargo_export == "docx" and docx_paths:
                extra = f" + {len(docx_paths)} cargo(s)/denuncia(s) en Word"
            elif cargo_count > 0:
                extra = f" ({cargo_count} cargo(s)/denuncia(s) al inicio del PDF)"
            else:
                extra = " (sin cargos/denuncias)"
            messagebox.showinfo("Listo", f"PDF: {report_count} reporte(s){extra}\n{os.path.basename(unified_path)}")
            try:
                if platform.system() == 'Windows': os.startfile(unified_path)
                elif platform.system() == 'Darwin': subprocess.call(('open', unified_path))
                else: subprocess.call(('xdg-open', unified_path))
            except: pass
            # Abrir los .docx también
            for dp in docx_paths:
                try:
                    if platform.system() == 'Windows': os.startfile(dp)
                    elif platform.system() == 'Darwin': subprocess.call(('open', dp))
                    else: subprocess.call(('xdg-open', dp))
                except: pass

    def generar_todos_reportes(self):
        target_dir = filedialog.askdirectory(title="Seleccione carpeta destino")
        if not target_dir: return
        errors = []
        
        all_tanks = self.lista_tanques + self.lista_carbonera
        
        # --- CREAR UN SOLO PDF UNIFICADO ---
        clean_buque = self.clean_filename(self.get_var('car_buque').get())
        if not clean_buque: clean_buque = "Reporte"
        unified_path = os.path.join(target_dir, f"Reporte_Completo_{clean_buque}.pdf")
        
        try:
            c = canvas.Canvas(unified_path, pagesize=landscape(A4))
        except Exception as e:
            traceback.print_exc()
            messagebox.showerror("Error", f"No se pudo crear el PDF:\n{unified_path}\n\nError: {str(e)}")
            return
        
        report_count = 0
        
        # 1. REPORTE TECNICO GLOBAL
        try:
            self.generar_reporte_tecnico_global("DETALLE_TECNICO_GLOBAL", target_dir, shared_canvas=c)
            report_count += 1
        except Exception as e:
            traceback.print_exc()
            errors.append(f"Reporte Técnico Global: {str(e)}")
        
        # 2. REPORTE GENERAL (incluye carbonera)
        try:
            self.generar_un_reporte("GENERAL", all_tanks, is_partial=False, output_folder=target_dir, shared_canvas=c)
            report_count += 1
        except Exception as e:
            traceback.print_exc()
            errors.append(f"Reporte General: {str(e)}")
        
        # 3. REPORTES POR DOCUMENTO (incluye carbonera en el mapa)
        mapa = {} 
        for tk_name in all_tanks:
            d_ini = self.get_var(f"inicial_{tk_name}_ddt_assign").get()
            d_fin = self.get_var(f"final_{tk_name}_ddt_assign").get()
            if d_ini:
                if d_ini not in mapa: mapa[d_ini] = []
                if tk_name not in mapa[d_ini]: mapa[d_ini].append(tk_name)
            if d_fin and d_fin != d_ini:
                if d_fin not in mapa: mapa[d_fin] = []
                if tk_name not in mapa[d_fin]: mapa[d_fin].append(tk_name)
        modes = [
            ("SEGÚN_LABORATORIO", "dens_lab"),
            ("SEGÚN_DOCUMENTO", "dens_doc"),
            ("SEGÚN_SALIDA", "dens_salida")
        ]
        for ddt_num, tanks in mapa.items():
            ddt_obj = next((d for d in self.ddt_data if d["numero"].get() == ddt_num), None)
            if not ddt_obj: continue
            safe_doc_num = self.clean_filename(ddt_num)
            if not safe_doc_num: safe_doc_num = "SinNombre"
            for suffix, mode_key in modes:
                try:
                    self.generar_un_reporte(f"DOC_{safe_doc_num}_{suffix}", tanks, is_partial=True, ddt_obj=ddt_obj, output_folder=target_dir, density_mode_key=mode_key, shared_canvas=c)
                    report_count += 1
                except Exception as e: 
                    traceback.print_exc()
                    errors.append(f"Reporte Parcial {ddt_num} ({suffix}): {str(e)}")
        
        # --- GUARDAR EL PDF UNIFICADO ---
        c.save()
        
        if errors:
            msg = "Algunos reportes fallaron:\n" + "\n".join(errors[:5]) 
            if len(errors) > 5: msg += "\n..."
            messagebox.showerror("Errores de Generación", msg)
        
        if report_count == 0:
            messagebox.showwarning("Atención", "No se generaron reportes. Verifique que no tenga los archivos abiertos.")
        else:
            messagebox.showinfo("Listo", f"Se generaron {report_count} reportes en un solo PDF:\n{os.path.basename(unified_path)}")
            try:
                if platform.system() == 'Windows': os.startfile(unified_path)
                elif platform.system() == 'Darwin': subprocess.call(('open', unified_path))
                else: subprocess.call(('xdg-open', unified_path))
            except: pass

    def dibujar_perfil_buque(self, c, x, y, width, height, title, tanks_data, ref_heights, water_levels, trim_sign):
        """Compatibilidad con llamadas anteriores que identifican la vista con el título."""
        etapa = "inicial" if "INICIAL" in title else "final"
        lado = "BABOR" if "BABOR" in title else "ESTRIBOR"
        dibujar_unidad(self, c, x, y, width, height, lado, etapa, pdf=True)

    def _celda_sin_marcador(self, var_key):
        """Valor de una variable para las tablas del PDF, ocultando los marcadores
        heredados tipo '[trim 2col]' o '[5pts]' que versiones previas dejaban en los
        campos de interpolación de 2 puntos (prod_s1, agua_s1, ...). El cálculo del
        volumen ya los ignora (ver calculos._pfm); acá evitamos que se filtren como
        texto a las columnas SOND/LTS de la planilla. Devuelve '' si es un marcador."""
        v = self.get_var(var_key).get()
        return "" if v.strip().startswith("[") else v

    def _trim_obj(self, etapa, tk_name, agua=False):
        """Devuelve el dict de la tabla de calibrado × asiento del tanque
        ({'trims': [...], 'rows': [[sondaje, v@t0, v@t1, ...], ...]}) o None."""
        import json
        key = f"{etapa}_{tk_name}_tabla_trim{'_agua' if agua else ''}_json"
        raw = self.get_var(key).get()
        if not raw:
            return None
        try:
            obj = json.loads(raw)
            if obj.get("trims") and obj.get("rows"):
                return obj
        except Exception:
            return None
        return None

    def _trim_dos_puntos(self, etapa, tk_name, agua=False):
        """Para un tanque con tabla × asiento, devuelve los 2 puntos (sondaje, litros)
        que rodean el sondaje medido, con los litros ya interpolados al asiento real.
        Son los mismos 2 puntos entre los que se interpola el volumen final, así que
        sirven para llenar las columnas SOND1/LTS1/SOND2/LTS2 de la planilla.
        Devuelve (s1, l1, s2, l2) como strings, o ('','','','') si no hay tabla."""
        obj = self._trim_obj(etapa, tk_name, agua)
        if not obj:
            return "", "", "", ""
        trims = [float(t) for t in obj["trims"]]
        rows = sorted([r for r in obj["rows"] if r and r[0] is not None], key=lambda r: r[0])
        if not rows:
            return "", "", "", ""
        s_key = f"{etapa}_{tk_name}_agua_s_real" if agua else f"{etapa}_{tk_name}_s_corr"
        s = self.parse_float(self.get_var(s_key).get())
        trim_real = self.parse_float(self.get_var(f"{etapa}_Trimación").get() or "0")

        def _lit_row(r):
            pts = [(trims[c], r[c+1]) for c in range(len(trims))
                   if len(r) > c+1 and r[c+1] is not None]
            return self._interp_1d(pts, trim_real)

        sonds = [r[0] for r in rows]
        if len(rows) == 1:
            i = j = 0
        elif s <= sonds[0]:
            i, j = 0, 1
        elif s >= sonds[-1]:
            i, j = len(rows) - 2, len(rows) - 1
        else:
            i, j = len(rows) - 2, len(rows) - 1
            for k in range(len(rows) - 1):
                if sonds[k] <= s <= sonds[k + 1]:
                    i, j = k, k + 1
                    break

        def _f(n):
            return f"{n:.0f}" if n is not None else ""

        l_i = _lit_row(rows[i])
        if i == j:
            return f"{rows[i][0]:g}", _f(l_i), "", ""
        l_j = _lit_row(rows[j])
        return f"{rows[i][0]:g}", _f(l_i), f"{rows[j][0]:g}", _f(l_j)

    def _dibujar_subtabla_trim(self, c, x, y, etapa, tk_name, agua=False):
        """Dibuja la sub-tabla de interpolación × asiento del tanque (litros por
        sondaje y por asiento) más el volumen interpolado, para que el PDF muestre
        de dónde sale el dato. Devuelve el nuevo `y`. Si el tanque no usa tabla de
        asiento, devuelve `y` sin cambios. No hace saltos de página: el llamador
        debe asegurarse de que haya lugar (ver estimación de alto)."""
        obj = self._trim_obj(etapa, tk_name, agua)
        if not obj:
            return y
        trims = obj["trims"]
        rows = [r for r in obj["rows"] if r and r[0] is not None]
        _lit = "Lts.Agua" if agua else "Litros"
        _que = "AGUA" if agua else "PRODUCTO"
        s_key = f"{etapa}_{tk_name}_agua_s_real" if agua else f"{etapa}_{tk_name}_s_corr"
        s_act = self.parse_float(self.get_var(s_key).get())
        trim_real = self.parse_float(self.get_var(f"{etapa}_Trimación").get() or "0")
        vol, _det = self._interp_trim_table(obj, s_act, trim_real)

        x0 = x + 8
        col_s = 82           # ancho columna sondaje
        col_a = 70           # ancho por columna de asiento
        hdr_w = col_s + col_a * len(trims)

        def _fmt(n):
            return f"{n:,.0f}".replace(",", ".")

        # Título
        c.setFont("Helvetica-Bold", 7)
        c.setFillColor(colors.HexColor("#1B3A5C"))
        c.drawString(x0, y, f"Interpolación × asiento ({_que}) — {_lit} por sondaje y asiento:")
        y -= 11
        # Encabezado
        c.setFillColor(colors.HexColor("#EAF2F8"))
        c.rect(x0, y-2, hdr_w, 10, fill=1, stroke=0)
        c.setStrokeColor(colors.HexColor("#AEB6BF")); c.setLineWidth(0.4)
        c.rect(x0, y-2, hdr_w, 10, fill=0, stroke=1)
        c.setFont("Helvetica-Bold", 6.5)
        c.setFillColor(colors.black)
        c.drawString(x0+3, y, "Sondaje (mm)")
        for i, t in enumerate(trims):
            c.drawString(x0 + col_s + i*col_a + 3, y, f"@ {t:g} m")
        y -= 11
        # Filas de datos
        c.setFont("Helvetica", 6.5)
        for r in rows:
            c.drawString(x0+3, y, f"{r[0]:g}")
            for i in range(len(trims)):
                val = r[i+1] if len(r) > i+1 and r[i+1] is not None else None
                c.drawString(x0 + col_s + i*col_a + 3, y, _fmt(val) if val is not None else "—")
            c.setStrokeColor(colors.HexColor("#D5DBDB")); c.setLineWidth(0.3)
            c.line(x0, y-2, x0+hdr_w, y-2)
            y -= 10
        # Resultado interpolado
        c.setFont("Helvetica-Bold", 7)
        c.setFillColor(colors.HexColor("#1B3A5C"))
        vol_txt = _fmt(vol) if vol is not None else "—"
        c.drawString(x0, y-1,
                     f"Asiento real: {trim_real:+.2f} m   →   Sondaje corr.: {s_act:.0f} mm"
                     f"   →   Volumen interpolado: {vol_txt} L")
        c.setFillColor(colors.black)
        return y - 12

    def generar_reporte_tecnico_global(self, suffix, output_folder, shared_canvas=None):
        clean_name = self.clean_filename(self.get_var('car_buque').get())
        filename = f"Reporte_Tecnico_Global_{clean_name}_{datetime.now().strftime('%Y%m%d')}.pdf"
        full_path = os.path.join(output_folder, filename)
        
        if shared_canvas:
            c = shared_canvas
            w, h = landscape(A4)
        else:
            try: c = canvas.Canvas(full_path, pagesize=landscape(A4))
            except: return None
            w, h = landscape(A4)
        
        def draw_logo_header(title_suffix, etapa=None):
            try:
                raw_b64 = ICON_REPORT_B64.strip().replace("\n", "").replace("\r", "")
                icon_data = base64.b64decode(raw_b64)
                img = ImageReader(BytesIO(icon_data))
                c.drawImage(img, 30, h-70, width=50, height=50, preserveAspectRatio=True, mask=None)
            except: 
                c.saveState()
                c.rect(30, h-70, 50, 50)
                c.drawString(40, h-45, "ARCA")
                c.restoreState()

            c.setFont("Helvetica-Bold", 14)
            c.drawCentredString(w/2, h-40, "ARCA - DGA")
            
            # TITULO DINAMICO
            _tm_pl = self.get_tipo_medio()
            if "BARCAZA" in _tm_pl: base_title = "PLANILLA DE SONDAJES - BARCAZA"
            elif "CAMION GAS" in _tm_pl: base_title = "PLANILLA DE MEDICION - CAMION GAS/GLP"
            elif "CAMION" in _tm_pl: base_title = "PLANILLA DE MEDICION - CAMION CISTERNA"
            elif "TANQUE FIJO" in _tm_pl: base_title = "PLANILLA DE SONDAJES - TANQUE FIJO"
            elif "TANQUE FLOTANTE" in _tm_pl: base_title = "PLANILLA DE SONDAJES - TANQUE FLOTANTE"
            elif _tm_pl == "OLEODUCTO": base_title = "ACTA DE MEDICION - OLEODUCTO"
            elif _tm_pl == "POLIDUCTO": base_title = "ACTA DE MEDICION - POLIDUCTO"
            elif _tm_pl == "GASODUCTO": base_title = "ACTA DE MEDICION - GASODUCTO"
            elif _tm_pl == "MEDICION ELECTRICA": base_title = "ACTA DE MEDICION ELECTRICA"
            elif "GASERO" in _tm_pl or ("GLP" in _tm_pl and "CAMION" not in _tm_pl): base_title = "PLANILLA DE SONDAJES - BUQUE GASERO/GLP"
            elif "METANERO" in _tm_pl or "GNL" in _tm_pl: base_title = "PLANILLA DE SONDAJES - BUQUE METANERO/GNL"
            elif "QUIMIQUERO" in _tm_pl: base_title = "PLANILLA DE SONDAJES - BUQUE QUIMIQUERO"
            elif "ESFERA" in _tm_pl: base_title = "PLANILLA DE MEDICIÓN - ESFERA DE GAS A PRESIÓN"
            elif "DRAFT SURVEY" in _tm_pl: base_title = "PLANILLA DE SONDAJES - DRAFT SURVEY"
            else: base_title = "PLANILLA DE SONDAJES DE TANQUES DE BUQUES"
            
            c.setFont("Helvetica-Bold", 10)
            c.drawCentredString(w/2, h-55, f"{base_title} - {title_suffix}")
            
            if etapa:
                fecha = self.get_var(f"{etapa}_Fecha").get()
                hora  = self.get_var(f"{etapa}_Hora").get()
                c.setFont("Helvetica", 9)
                # ── Mostrar calados SOLO para tipos marítimos con calados reales ──
                _tmh = self.get_tipo_medio()
                _es_mar_h = _tmh in ("BUQUE","BARCAZA","BUQUE QUIMIQUERO","DRAFT SURVEY",
                                     "BUQUE GASERO/GLP","BUQUE METANERO/GNL")
                if _es_mar_h:
                    c_proa    = self.get_var(f"{etapa}_Calados Proa").get()
                    c_popa    = self.get_var(f"{etapa}_Calados Popa").get()
                    trim      = self.get_var(f"{etapa}_Trimación").get()
                    c_babor   = self.get_var(f"{etapa}_Calados Babor").get()
                    c_estribor= self.get_var(f"{etapa}_Calados Estribor").get()
                    asiento   = self.get_var(f"{etapa}_Lista").get()
                    header_info = (f"FECHA: {fecha}  HORA: {hora}  |  "
                                   f"CALADO PROA: {c_proa}  |  CALADO POPA: {c_popa}  |  "
                                   f"TRIM: {trim}  |  BABOR: {c_babor}  |  "
                                   f"ESTRIBOR: {c_estribor}  |  ESCORA: {asiento}")
                else:
                    header_info = f"FECHA: {fecha}  |  HORA: {hora}  |  {_tmh}"
                c.drawCentredString(w/2, h-75, header_info)
        
        def draw_signatures_2_lines():
            y_sig = 40
            c.setLineWidth(1)
            c.setFillColor(colors.black)
            c.line(100, y_sig, 300, y_sig)
            c.drawCentredString(200, y_sig-12, "Aduana")
            c.line(500, y_sig, 700, y_sig)
            c.drawCentredString(600, y_sig-12, "Interesado")

        all_tanks = self.lista_tanques + self.lista_carbonera
        
        # 1. TABLA INICIAL
        _tm_pdf = self.get_tipo_medio()
        _es_tie_pdf = self.es_tierra()
        _es_cam_pdf = self.es_camion()
        _es_gas_pdf = self.es_gasero()
        _es_duc_pdf = self.es_ducto()
        _es_elec_pdf = self.es_electrico()
        _es_cgb_pdf = self.es_camion_gas()
        _es_esf_pdf = self.es_esfera()
        if _es_duc_pdf:
            draw_logo_header("ACTA DE MEDICION - DUCTO", "inicial")
            headers = ["TRAMO/PUNTO", "PRODUCTO", "CONT.INI", "CONT.FIN", "VOL.LIN(m3)", "P(kPa)", "T(C)", "Z", "VOL.BASE(m3)", "CORIOLIS(kg)"]
            x_pos = [50, 120, 195, 255, 315, 370, 415, 455, 505, 595]
        elif _es_elec_pdf:
            draw_logo_header("ACTA DE MEDICION ELECTRICA", "inicial")
            headers = ["PUNTO", "INI.kWh Act", "FIN.kWh Act", "kWh Act", "INI.kWh Rea", "FIN.kWh Rea", "kWh Rea", "cos fi", "V", "A"]
            x_pos = [50, 115, 180, 245, 295, 355, 415, 465, 510, 550]
        elif _es_esf_pdf:
            draw_logo_header("DETALLE TÉCNICO - ESFERA DE GAS - INICIAL", "inicial")
            headers = ["ESFERA", "PRODUCTO", "P(kPa)", "T(°C)", "DENS", "VOL.LIQ", "FASE", "VOL.NAT", "Z", "MASA(kg)"]
            x_pos = [50, 130, 210, 270, 330, 390, 450, 510, 575, 640]
        elif _es_gas_pdf:
            draw_logo_header("DETALLE TÉCNICO - BUQUE GASERO - INICIAL", "inicial")
            headers = ["TANQUE", "PRODUCTO", "P(kPa)", "T(°C)", "DENS.LIQ", "VOL.LIQ", "FASE", "VOL.NAT", "Z", "MASA(kg)"]
            x_pos = [50, 130, 210, 270, 330, 390, 450, 510, 575, 640]
        elif _es_tie_pdf or _es_cam_pdf or _es_cgb_pdf:
            draw_logo_header("DETALLE TECNICO - INICIAL (TIERRA/CAMION)", "inicial")
            headers = ["TANQUE", "PRODUCTO", "N° UTI", "ALT REF", "SONDAJE", "VOL.BRUTO", "AGUA", "S.CORR", "TEMP", "LTS NAT"]
            x_pos = [50, 120, 210, 265, 310, 365, 420, 480, 545, 605]
        else:
            draw_logo_header("DETALLE TÉCNICO - INICIAL PRODUCTO", "inicial")
            headers = ["TANQUE", "PRODUCTO", "N° UTI", "ALT REF", "SOND 1", "LTS 1", "SOND 2", "LTS 2", "DESC", "CORREGIDO", "TEMP", "LTS NAT"]
            x_pos = [50, 130, 230, 280, 330, 380, 430, 480, 530, 580, 650, 715]
        y = h - 110
        c.setFont("Helvetica-Bold", 8)
        for i, txt in enumerate(headers): c.drawString(x_pos[i], y, txt)
        y -= 15
        c.setFont("Helvetica", 8)
        
        for tk_name in all_tanks:
            if _es_duc_pdf:
                vals = [tk_name,
                    self.get_var(f"inicial_{tk_name}_prod_name").get(),
                    self.get_var(f"inicial_{tk_name}_cont_ini").get(),
                    self.get_var(f"inicial_{tk_name}_cont_fin").get(),
                    self.get_var(f"inicial_{tk_name}_vol_linea").get(),
                    self.get_var(f"inicial_{tk_name}_P_lin").get() or self.get_var("car_presion_op").get(),
                    self.get_var(f"inicial_{tk_name}_T_lin").get() or self.get_var("car_temp_op").get(),
                    self.get_var(f"inicial_{tk_name}_Z").get(),
                    self.get_var(f"inicial_{tk_name}_vol_base").get(),
                    self.get_var(f"inicial_{tk_name}_masa_coriolis").get()]
            elif _es_elec_pdf:
                vals = [tk_name,
                    self.get_var(f"inicial_{tk_name}_el_ini_act").get(),
                    self.get_var(f"inicial_{tk_name}_el_fin_act").get(),
                    self.get_var(f"inicial_{tk_name}_el_kwh_act").get(),
                    self.get_var(f"inicial_{tk_name}_el_ini_rea").get(),
                    self.get_var(f"inicial_{tk_name}_el_fin_rea").get(),
                    self.get_var(f"inicial_{tk_name}_el_kwh_rea").get(),
                    self.get_var(f"inicial_{tk_name}_el_fp").get(),
                    self.get_var(f"inicial_{tk_name}_el_V").get(),
                    self.get_var(f"inicial_{tk_name}_el_A").get()]
            elif _es_esf_pdf or _es_gas_pdf:
                vals = [tk_name,
                    self.get_var(f"inicial_{tk_name}_prod_name").get(),
                    self.get_var(f"inicial_{tk_name}_P_lin").get() or self.get_var("car_presion_op").get(),
                    self.get_var(f"inicial_{tk_name}_temp").get(),
                    self.get_var(f"inicial_{tk_name}_dens_lab").get(),
                    self.get_var(f"inicial_{tk_name}_vol_liq").get() or self.get_var(f"inicial_{tk_name}_vol_bruto").get(),
                    self.get_var(f"inicial_{tk_name}_fase").get(),
                    self.get_var(f"inicial_{tk_name}_vol_nat_prod").get(),
                    self.get_var(f"inicial_{tk_name}_Z").get(),
                    self.get_var(f"inicial_{tk_name}_masa_kg").get()]
            elif _es_tie_pdf or _es_cam_pdf or _es_cgb_pdf:
                vals = [tk_name,
                    self.get_var(f"inicial_{tk_name}_prod_name").get(),
                    self.get_var(f"inicial_{tk_name}_num_uti").get(),
                    self.get_var(f"inicial_{tk_name}_alt_ref").get(),
                    self.get_var(f"inicial_{tk_name}_s_tierra").get(),
                    self.get_var(f"inicial_{tk_name}_vol_bruto").get(),
                    self.get_var(f"inicial_{tk_name}_vol_nat_agua").get(),
                    self.get_var(f"inicial_{tk_name}_s_corr").get(),
                    self.get_var(f"inicial_{tk_name}_temp").get(),
                    self.get_var(f"inicial_{tk_name}_vol_nat_prod").get()]
            else:
                if self._trim_obj("inicial", tk_name):
                    _s1, _l1, _s2, _l2 = self._trim_dos_puntos("inicial", tk_name)
                else:
                    _s1 = self._celda_sin_marcador(f"inicial_{tk_name}_prod_s1")
                    _l1 = self._celda_sin_marcador(f"inicial_{tk_name}_prod_l1")
                    _s2 = self._celda_sin_marcador(f"inicial_{tk_name}_prod_s2")
                    _l2 = self._celda_sin_marcador(f"inicial_{tk_name}_prod_l2")
                vals = [tk_name, self.get_var(f"inicial_{tk_name}_prod_name").get(), self.get_var(f"inicial_{tk_name}_num_uti").get(), self.get_var(f"inicial_{tk_name}_alt_ref").get(), _s1, _l1, _s2, _l2, self.get_var(f"inicial_{tk_name}_desc_tubo").get(), self.get_var(f"inicial_{tk_name}_s_corr").get(), self.get_var(f"inicial_{tk_name}_temp").get(), self.get_var(f"inicial_{tk_name}_vol_nat_prod").get()]
            for i, v in enumerate(vals):
                if i < len(x_pos): c.drawString(x_pos[i], y, str(v))
            y -= 12
            if y < 80:
                draw_signatures_2_lines()
                c.showPage()
                if _es_duc_pdf: _cont_lbl = "ACTA DE MEDICION - DUCTO (CONT.)"
                elif _es_elec_pdf: _cont_lbl = "ACTA DE MEDICION ELECTRICA (CONT.)"
                elif _es_esf_pdf: _cont_lbl = "DETALLE TÉCNICO - ESFERA DE GAS (CONT.)"
                elif _es_gas_pdf: _cont_lbl = "DETALLE TÉCNICO - BUQUE GASERO (CONT.)"
                elif _es_tie_pdf or _es_cam_pdf or _es_cgb_pdf: _cont_lbl = "DETALLE TECNICO - INICIAL (CONT.)"
                else: _cont_lbl = "DETALLE TÉCNICO - INICIAL PRODUCTO (CONT.)"
                draw_logo_header(_cont_lbl, "inicial")
                y = h - 110
        
        draw_signatures_2_lines()
        c.showPage()
        
        # 2. TABLA FINAL
        if _es_duc_pdf: _lbl_final = "ACTA DE MEDICION - DUCTO (FINAL)"
        elif _es_elec_pdf: _lbl_final = "ACTA DE MEDICION ELECTRICA (FINAL)"
        elif _es_esf_pdf: _lbl_final = "DETALLE TÉCNICO - ESFERA DE GAS (FINAL)"
        elif _es_gas_pdf: _lbl_final = "DETALLE TÉCNICO - BUQUE GASERO (FINAL)"
        elif _es_tie_pdf or _es_cam_pdf or _es_cgb_pdf: _lbl_final = "DETALLE TECNICO - FINAL (TIERRA/CAMION)"
        else: _lbl_final = "DETALLE TÉCNICO - FINAL PRODUCTO"
        draw_logo_header(_lbl_final, "final")
        y = h - 110
        c.setFont("Helvetica-Bold", 8)
        for i, txt in enumerate(headers): c.drawString(x_pos[i], y, txt)
        y -= 15
        c.setFont("Helvetica", 8)
        for tk_name in all_tanks:
            if _es_duc_pdf:
                vals = [tk_name,
                    self.get_var(f"final_{tk_name}_prod_name").get(),
                    self.get_var(f"final_{tk_name}_cont_ini").get(),
                    self.get_var(f"final_{tk_name}_cont_fin").get(),
                    self.get_var(f"final_{tk_name}_vol_linea").get(),
                    self.get_var(f"final_{tk_name}_P_lin").get() or self.get_var("car_presion_op").get(),
                    self.get_var(f"final_{tk_name}_T_lin").get() or self.get_var("car_temp_op").get(),
                    self.get_var(f"final_{tk_name}_Z").get(),
                    self.get_var(f"final_{tk_name}_vol_base").get(),
                    self.get_var(f"final_{tk_name}_masa_coriolis").get()]
            elif _es_elec_pdf:
                vals = [tk_name,
                    self.get_var(f"final_{tk_name}_el_ini_act").get(),
                    self.get_var(f"final_{tk_name}_el_fin_act").get(),
                    self.get_var(f"final_{tk_name}_el_kwh_act").get(),
                    self.get_var(f"final_{tk_name}_el_ini_rea").get(),
                    self.get_var(f"final_{tk_name}_el_fin_rea").get(),
                    self.get_var(f"final_{tk_name}_el_kwh_rea").get(),
                    self.get_var(f"final_{tk_name}_el_fp").get(),
                    self.get_var(f"final_{tk_name}_el_V").get(),
                    self.get_var(f"final_{tk_name}_el_A").get()]
            elif _es_esf_pdf or _es_gas_pdf:
                vals = [tk_name,
                    self.get_var(f"final_{tk_name}_prod_name").get(),
                    self.get_var(f"final_{tk_name}_P_lin").get() or self.get_var("car_presion_op").get(),
                    self.get_var(f"final_{tk_name}_temp").get(),
                    self.get_var(f"final_{tk_name}_dens_lab").get(),
                    self.get_var(f"final_{tk_name}_vol_liq").get() or self.get_var(f"final_{tk_name}_vol_bruto").get(),
                    self.get_var(f"final_{tk_name}_fase").get(),
                    self.get_var(f"final_{tk_name}_vol_nat_prod").get(),
                    self.get_var(f"final_{tk_name}_Z").get(),
                    self.get_var(f"final_{tk_name}_masa_kg").get()]
            elif _es_tie_pdf or _es_cam_pdf or _es_cgb_pdf:
                vals = [tk_name,
                    self.get_var(f"final_{tk_name}_prod_name").get(),
                    self.get_var(f"final_{tk_name}_num_uti").get(),
                    self.get_var(f"final_{tk_name}_alt_ref").get(),
                    self.get_var(f"final_{tk_name}_s_tierra").get(),
                    self.get_var(f"final_{tk_name}_vol_bruto").get(),
                    self.get_var(f"final_{tk_name}_vol_nat_agua").get(),
                    self.get_var(f"final_{tk_name}_s_corr").get(),
                    self.get_var(f"final_{tk_name}_temp").get(),
                    self.get_var(f"final_{tk_name}_vol_nat_prod").get()]
            else:
                if self._trim_obj("final", tk_name):
                    _s1, _l1, _s2, _l2 = self._trim_dos_puntos("final", tk_name)
                else:
                    _s1 = self._celda_sin_marcador(f"final_{tk_name}_prod_s1")
                    _l1 = self._celda_sin_marcador(f"final_{tk_name}_prod_l1")
                    _s2 = self._celda_sin_marcador(f"final_{tk_name}_prod_s2")
                    _l2 = self._celda_sin_marcador(f"final_{tk_name}_prod_l2")
                vals = [tk_name, self.get_var(f"final_{tk_name}_prod_name").get(), self.get_var(f"final_{tk_name}_num_uti").get(), self.get_var(f"final_{tk_name}_alt_ref").get(), _s1, _l1, _s2, _l2, self.get_var(f"final_{tk_name}_desc_tubo").get(), self.get_var(f"final_{tk_name}_s_corr").get(), self.get_var(f"final_{tk_name}_temp").get(), self.get_var(f"final_{tk_name}_vol_nat_prod").get()]
            for i, v in enumerate(vals):
                if i < len(x_pos): c.drawString(x_pos[i], y, str(v))
            y -= 12
            if y < 80:
                draw_signatures_2_lines()
                c.showPage()
                if _es_duc_pdf: _cont_lbl2 = "ACTA DUCTO - FINAL (CONT.)"
                elif _es_elec_pdf: _cont_lbl2 = "ACTA ELECTRICA - FINAL (CONT.)"
                elif _es_esf_pdf: _cont_lbl2 = "ESFERA DE GAS - FINAL (CONT.)"
                elif _es_gas_pdf: _cont_lbl2 = "BUQUE GASERO - FINAL (CONT.)"
                elif _es_tie_pdf or _es_cam_pdf or _es_cgb_pdf: _cont_lbl2 = "DETALLE TECNICO - FINAL (CONT.)"
                else: _cont_lbl2 = "DETALLE TÉCNICO - FINAL PRODUCTO (CONT.)"
                draw_logo_header(_cont_lbl2, "final")
                y = h - 110
                
        draw_signatures_2_lines()
        c.showPage()

        # 3. MEMORIA DE CALCULO — adaptada al tipo de medición
        _tm_rep = self.get_tipo_medio()
        _es_met_rep = "METANERO" in _tm_rep or "GNL" in _tm_rep
        _es_gas_rep = ("GASERO" in _tm_rep or "GLP" in _tm_rep) and not _es_met_rep
        _es_liq_mar = _tm_rep in ("BUQUE","BARCAZA","BUQUE QUIMIQUERO","DRAFT SURVEY")
        _es_tie_rep = self.es_tierra()
        _es_cam_rep = self.es_camion() and not self.es_camion_gas()
        _es_duc_rep = self.es_ducto()
        _es_el_rep  = self.es_electrico()
        _es_esf_rep = self.es_esfera()

        for etapa in ['inicial', 'final']:
            draw_logo_header(f"MEMORIA DE CÁLCULO ({etapa.upper()})", etapa)
            y = h - 100
            tanks_on_page = 0

            # Cabecera de sección según tipo
            c.setFont("Helvetica-Bold", 9)
            c.setFillColor(colors.HexColor("#1B3A5C"))
            tipo_label = {
                True: "BUQUE METANERO/GNL — Composición Molar + Fases",
                False: None,
            }
            if _es_met_rep:
                c.drawString(40, y, "TIPO: BUQUE METANERO/GNL — Composición Molar + Fases Líquida/Gaseosa")
            elif _es_gas_rep:
                c.drawString(40, y, "TIPO: BUQUE GASERO/GLP — Presión, Temperatura, Factor Z")
            elif _es_liq_mar:
                c.drawString(40, y, "TIPO: BUQUE/QUIMIQUERO — Sondaje UTI, Tablas de Calibrado, VCF")
            elif _es_esf_rep:
                c.drawString(40, y, "TIPO: ESFERA DE GAS — Presión/Temperatura/Densidad Líquida")
            elif _es_duc_rep:
                c.drawString(40, y, "TIPO: DUCTO — Contadores volumétricos, Factor Z, Volumen Base")
            elif _es_el_rep:
                c.drawString(40, y, "TIPO: MEDICIÓN ELÉCTRICA — Lectura kWh activa/reactiva")
            else:
                c.drawString(40, y, f"TIPO: {_tm_rep} — Sondaje / Varilla / Calibrado")
            c.setFont("Helvetica", 8)
            c.setFillColor(colors.black)
            y -= 16

            for tk_name in all_tanks:
                if not self.get_var(f"{etapa}_{tk_name}_prod_name").get(): continue

                if tanks_on_page >= 5 or y < 80:
                    draw_signatures_2_lines()
                    c.showPage()
                    draw_logo_header(f"MEMORIA DE CÁLCULO ({etapa.upper()} - CONT.)", etapa)
                    y = h - 100; tanks_on_page = 0

                prod_name = self.get_var(f"{etapa}_{tk_name}_prod_name").get()
                vol_nat = self.get_var(f"{etapa}_{tk_name}_vol_nat_prod").get() or "0"

                # Encabezado de tanque
                c.setFillColor(colors.HexColor("#ECF0F1"))
                c.setLineWidth(0)
                c.rect(38, y-3, w-76, 14, fill=1, stroke=0)
                c.setStrokeColor(colors.HexColor("#AEB6BF")); c.setLineWidth(0.5)
                c.rect(38, y-3, w-76, 14, fill=0, stroke=1)
                c.setFont("Helvetica-Bold", 8)
                c.setFillColor(colors.HexColor("#1B3A5C"))
                c.drawString(42, y+2, f"TANQUE: {tk_name}  —  PRODUCTO: {prod_name}")
                c.setFont("Helvetica", 7.5)
                c.setFillColor(colors.black)
                y -= 14

                # ── Tipo MARITIMO LIQUIDO (UTI) ─────────────────────────────
                if _es_liq_mar:
                    s_uti = self.get_var(f"{etapa}_{tk_name}_alt_uti").get() or "—"
                    desc  = self.get_var(f"{etapa}_{tk_name}_desc_tubo").get() or "0"
                    s_corr = self.get_var(f"{etapa}_{tk_name}_s_corr").get() or "—"
                    alt_ref = self.get_var(f"{etapa}_{tk_name}_alt_ref").get() or "—"
                    num_uti = self.get_var(f"{etapa}_{tk_name}_num_uti").get() or "—"
                    interp_str = self.get_interpolation_details(etapa, tk_name)
                    dens = self.parse_float(self.get_var(f"{etapa}_{tk_name}_dens_lab").get() or "0") or \
                           self.parse_float(self.get_var(f"{etapa}_{tk_name}_dens_doc").get() or "0")
                    temp = self.parse_float(self.get_var(f"{etapa}_{tk_name}_temp").get() or "0")
                    tbl  = self.get_var(f"{etapa}_{tk_name}_tabla_vcf").get() or "54B"
                    vcf_str = self.get_vcf_details(dens, temp, tbl)
                    agua_real = self.get_var(f"{etapa}_{tk_name}_agua_s_real").get() or "0"
                    agua_lts  = self.get_var(f"{etapa}_{tk_name}_vol_nat_agua").get() or "0"
                    _neto_v = self.parse_float(vol_nat) - self.parse_float(agua_lts)
                    try:
                        # Vol.15°C y peso sobre el NETO (bruto − agua), igual que la planilla
                        v15_val = _neto_v * self.calc_vcf(dens, temp, tbl)
                        _d_air = dens / 1000.0 if dens > 2.0 else dens
                        kg_air_val = v15_val * (_d_air - 0.0011) if _d_air > 0 else 0
                    except: v15_val = 0; kg_air_val = 0
                    _lbl_interp = ("Interpolación × asiento"
                                   if self._trim_obj(etapa, tk_name) else "Interpolación tabla")
                    lines_m = [
                        f"  UTI Nro: {num_uti}  |  Alt.Referencia: {alt_ref} mm",
                        f"  1. Sondaje UTI: {s_uti} mm  —  Desc.tubo: {desc} mm  →  Sondaje Corr.: {s_corr} mm",
                        f"  2. {_lbl_interp}: {interp_str}  =  {vol_nat} Lts (bruto)",
                        f"  3. Agua de fondo: {agua_real} mm  →  {agua_lts} Lts  |  Vol.Neto: {_neto_v:,.0f} Lts",
                        f"  4. VCF ({tbl}): {vcf_str}  |  Vol.15°C: {_neto_v:,.0f}×VCF = {v15_val:,.0f} Lts",
                        f"  5. Dens.lab: {dens}  |  Temp: {temp}°C  |  Peso en aire: {v15_val:,.0f}×({dens}−0.0011) = {kg_air_val:,.0f} Kg",
                    ]
                    if self.get_var(f"{etapa}_{tk_name}_tabla_trim_agua_json").get():
                        lines_m.insert(4, f"     Interp. agua: {self.get_water_interp_details(etapa, tk_name)}")

                # ── Tipo METANERO (GNL) ───────────────────────────────────────
                elif _es_met_rep:
                    MW = {"CH4":16.04,"C2H6":30.07,"C3H8":44.10,"C4H10":58.12,
                          "iC4":58.12,"nC5":72.15,"N2":28.01,"CO2":44.01,"H2S":34.08}
                    comp_parts = []
                    for k in MW.keys():
                        v = self.get_var(f"{etapa}_{tk_name}_gc_{k}").get()
                        if v and float(v or "0") > 0:
                            comp_parts.append(f"{k}:{v}%")
                    gc_str = "  ".join(comp_parts) or "—"
                    gc_pm  = self.get_var(f"{etapa}_{tk_name}_gc_PM").get() or "—"
                    gc_sum = self.get_var(f"{etapa}_{tk_name}_gc_sum").get() or "—"
                    vl = self.get_var(f"{etapa}_{tk_name}_vol_liq").get() or "—"
                    vv = self.get_var(f"{etapa}_{tk_name}_vol_vap").get() or "—"
                    dl = self.get_var(f"{etapa}_{tk_name}_dens_liq").get() or "—"
                    dv = self.get_var(f"{etapa}_{tk_name}_dens_vap").get() or "—"
                    tl = self.get_var(f"{etapa}_{tk_name}_temp_liq").get() or "—"
                    tv = self.get_var(f"{etapa}_{tk_name}_temp_vap").get() or "—"
                    pres = self.get_var(f"{etapa}_{tk_name}_pres_gnl").get() or "—"
                    masa_l = self.get_var(f"{etapa}_{tk_name}_masa_liq").get() or "—"
                    masa_v = self.get_var(f"{etapa}_{tk_name}_masa_vap").get() or "—"
                    lines_m = [
                        f"  Composición molar: {gc_str}",
                        f"  Suma %mol: {gc_sum}  |  PM calculado: {gc_pm} g/mol",
                        f"  FASE LÍQUIDA: Vol={vl} m³  Dens={dl} kg/m³  Temp={tl}°C  Masa={masa_l} t",
                        f"  FASE GASEOSA: Vol={vv} m³  Dens={dv} kg/m³  Temp={tv}°C  Masa={masa_v} kg",
                        f"  Presión: {pres} kPa",
                    ]

                # ── Tipo GASERO (GLP/Propano/Butano) ──────────────────────────
                elif _es_gas_rep:
                    pres = self.get_var(f"{etapa}_{tk_name}_presion").get() or "—"
                    tl   = self.get_var(f"{etapa}_{tk_name}_temp_liq").get() or "—"
                    z    = self.get_var(f"{etapa}_{tk_name}_factor_z").get() or "—"
                    dv   = self.get_var(f"{etapa}_{tk_name}_dens_vapor").get() or "—"
                    fase = self.get_var(f"{etapa}_{tk_name}_fase").get() or "—"
                    # vol_nat en m³ o litros según disponible
                    lines_m = [
                        f"  Presión: {pres} kPa  |  Temperatura: {tl}°C  |  Factor Z: {z}",
                        f"  Densidad vapor: {dv} kg/m³  |  Fase: {fase}",
                        f"  Volumen liquido natural: {vol_nat}",
                    ]

                # ── Tipo ESFERA ───────────────────────────────────────────────
                elif _es_esf_rep:
                    pres  = self.get_var(f"{etapa}_{tk_name}_esf_pres").get() or "—"
                    temp  = self.get_var(f"{etapa}_{tk_name}_esf_temp").get() or "—"
                    dens  = self.get_var(f"{etapa}_{tk_name}_esf_dens").get() or "—"
                    vl    = self.get_var(f"{etapa}_{tk_name}_vol_liq").get() or "—"
                    vgas  = self.get_var(f"{etapa}_{tk_name}_esf_vol_gas").get() or "—"
                    masa  = self.get_var(f"{etapa}_{tk_name}_esf_masa").get() or "—"
                    fase  = self.get_var(f"{etapa}_{tk_name}_esf_fase").get() or "—"
                    lines_m = [
                        f"  Presión: {pres} kPa  |  Temperatura: {temp}°C",
                        f"  Densidad líq.: {dens} kg/m³  |  Vol.líquido: {vl} m³",
                        f"  Vol.gas base (15°C): {vgas} m³  |  Masa: {masa} t  |  Fase: {fase}",
                    ]

                # ── Tipo TIERRA o CAMION ──────────────────────────────────────
                elif _es_tie_rep or _es_cam_rep:
                    s_tierra = self.get_var(f"{etapa}_{tk_name}_s_tierra").get() or "—"
                    s_corr   = self.get_var(f"{etapa}_{tk_name}_s_corr").get() or "—"
                    vol_bruto = self.get_var(f"{etapa}_{tk_name}_vol_bruto").get() or "—"
                    interp_str = self.get_interpolation_details(etapa, tk_name)
                    dens = self.parse_float(self.get_var(f"{etapa}_{tk_name}_dens_lab").get() or "0")
                    temp = self.parse_float(self.get_var(f"{etapa}_{tk_name}_temp").get() or "0")
                    tbl  = self.get_var(f"{etapa}_{tk_name}_tabla_vcf").get() or "54B"
                    vcf_str = self.get_vcf_details(dens, temp, tbl)
                    _agua_t = self.parse_float(self.get_var(f"{etapa}_{tk_name}_vol_nat_agua").get() or "0")
                    _neto_t = self.parse_float(vol_nat) - _agua_t
                    try:
                        # parse_float (no float()): vol_nat de tierra viene con coma de miles
                        v15_val = _neto_t * self.calc_vcf(dens, temp, tbl)
                        _d_air = dens / 1000.0 if dens > 2.0 else dens
                        kg_air_val = v15_val * (_d_air - 0.0011) if _d_air > 0 else 0
                    except: v15_val = 0; kg_air_val = 0
                    lines_m = [
                        f"  1. Sondaje/Varilla: {s_tierra} mm  →  Corregido: {s_corr} mm",
                        f"  2. Interpolación: {interp_str}  =  {vol_nat} Lts",
                        f"  3. Agua: {_agua_t:,.0f} Lts  |  Vol.Neto: {_neto_t:,.0f} Lts",
                        f"  4. VCF ({tbl}): {vcf_str}  |  Vol.15°C: {v15_val:,.0f} Lts",
                        f"  5. Dens: {dens}  |  Temp: {temp}°C  |  Peso en aire: {kg_air_val:,.0f} Kg",
                    ]

                # ── Tipo DUCTO ────────────────────────────────────────────────
                elif _es_duc_rep:
                    c_ini = self.get_var(f"{etapa}_{tk_name}_cont_ini").get() or "—"
                    c_fin = self.get_var(f"{etapa}_{tk_name}_cont_fin").get() or "—"
                    vl    = self.get_var(f"{etapa}_{tk_name}_vol_linea").get() or "—"
                    P_lin = self.get_var(f"{etapa}_{tk_name}_P_lin").get() or "—"
                    T_lin = self.get_var(f"{etapa}_{tk_name}_T_lin").get() or "—"
                    Z     = self.get_var(f"{etapa}_{tk_name}_Z").get() or "—"
                    vb    = self.get_var(f"{etapa}_{tk_name}_vol_base").get() or "—"
                    lines_m = [
                        f"  Contador ini: {c_ini} m³  |  Contador fin: {c_fin} m³  |  Vol.línea: {vl} m³",
                        f"  P línea: {P_lin} kPa  |  T línea: {T_lin}°C  |  Factor Z: {Z}",
                        f"  Vol.base (ref 101.325 kPa / 15°C): {vb} m³",
                    ]

                # ── Tipo ELECTRICO ─────────────────────────────────────────────
                elif _es_el_rep:
                    ia = self.get_var(f"{etapa}_{tk_name}_el_ini_act").get() or "—"
                    fa = self.get_var(f"{etapa}_{tk_name}_el_fin_act").get() or "—"
                    ka = self.get_var(f"{etapa}_{tk_name}_el_kwh_act").get() or "—"
                    ir = self.get_var(f"{etapa}_{tk_name}_el_ini_rea").get() or "—"
                    fr = self.get_var(f"{etapa}_{tk_name}_el_fin_rea").get() or "—"
                    kr = self.get_var(f"{etapa}_{tk_name}_el_kwh_rea").get() or "—"
                    ct = self.get_var(f"{etapa}_{tk_name}_el_const").get() or "1"
                    fp = self.get_var(f"{etapa}_{tk_name}_el_fp").get() or "—"
                    lines_m = [
                        f"  kWh Activa:  Ini={ia}  Fin={fa}  Cte={ct}  →  {ka} kWh",
                        f"  kWh Reactiva: Ini={ir}  Fin={fr}  Cte={ct}  →  {kr} kWh",
                        f"  cos fi calculado: {fp}",
                    ]

                else:
                    lines_m = [f"  Vol.Natural: {vol_nat}"]

                # Imprimir líneas de la memoria
                for line_m in lines_m:
                    if y < 70:
                        draw_signatures_2_lines(); c.showPage()
                        draw_logo_header(f"MEMORIA DE CÁLCULO ({etapa.upper()} - CONT.)", etapa)
                        y = h - 100; tanks_on_page = 0
                    c.setFont("Helvetica", 7.5)
                    c.setFillColor(colors.black)
                    c.drawString(40, y, line_m)
                    y -= 11

                # Sub-tabla de interpolación × asiento (producto y/o agua) para
                # tanques marítimos que usan tabla de calibrado por asiento.
                if _es_liq_mar:
                    for _agua in (False, True):
                        _obj = self._trim_obj(etapa, tk_name, agua=_agua)
                        if not _obj:
                            continue
                        _alto = 34 + 10 * len([r for r in _obj["rows"] if r and r[0] is not None])
                        if y - _alto < 70:
                            draw_signatures_2_lines(); c.showPage()
                            draw_logo_header(f"MEMORIA DE CÁLCULO ({etapa.upper()} - CONT.)", etapa)
                            y = h - 100; tanks_on_page = 0
                        y = self._dibujar_subtabla_trim(c, 40, y, etapa, tk_name, agua=_agua)
                        y -= 4

                y -= 4
                tanks_on_page += 1

            draw_signatures_2_lines()
            c.showPage()
        
        # 4. Gráficos. Reservar las mismas áreas de cabecera y firmas en ambas etapas.
        for etapa in ("inicial", "final"):
            draw_logo_header(f"DETALLE TÉCNICO - GRÁFICO VISUAL - {etapa.upper()}", etapa)
            if self.es_maritimo():
                for lado, y in (("BABOR", 303), ("ESTRIBOR", 77)):
                    dibujar_unidad(self, c, 34, y, w - 68, 202, lado, etapa, pdf=True)
                c.setStrokeColor(colors.HexColor("#B5CBD3"))
                c.setLineWidth(0.6)
                c.line(34, 291, w - 34, 291)
                c.setStrokeColor(colors.black)
            else:
                dibujar_unidad(self, c, 34, 72, w - 68, h - 166, "AMBOS", etapa, pdf=True)
            c.setFont("Helvetica", 9)
            draw_signatures_2_lines()
            c.showPage()

        if not shared_canvas:
            c.save()
            return full_path
        return None

    def generar_un_reporte(self, suffix, tank_list, is_partial=False, ddt_obj=None, output_folder="", density_mode_key="dens_lab", shared_canvas=None):
        clean_buque = self.clean_filename(self.get_var('car_buque').get())
        clean_suffix = self.clean_filename(suffix)
        filename = f"Planilla_{clean_buque}_{clean_suffix}_{datetime.now().strftime('%Y%m%d')}.pdf"
        full_path = os.path.join(output_folder, filename)
        if shared_canvas:
            c = shared_canvas
            w, h = landscape(A4)
        else:
            print(f"Intentando guardar en: {full_path}")
            try: 
                c = canvas.Canvas(full_path, pagesize=landscape(A4))
            except Exception as e:
                traceback.print_exc() 
                messagebox.showerror("Error de PDF", f"No se pudo crear el archivo:\n{full_path}\n\nError: {str(e)}")
                return None
            w, h = landscape(A4)
        sum_ini = {"neto":0, "15":0, "kv": 0, "ka": 0}
        sum_fin = {"neto":0, "15":0, "kv": 0, "ka": 0}
        
        # Para tipos sin VCF/densidad clásica, usar vol_nat_prod directamente
        _sum_tm = self.get_tipo_medio()
        _sum_es_liq = _sum_tm in ("BUQUE","BARCAZA","BUQUE QUIMIQUERO","DRAFT SURVEY",
                                   "TANQUE FIJO","TANQUE FLOTANTE","CAMION CISTERNA")
        _sum_es_elec = self.es_electrico()
        _sum_es_duc  = self.es_ducto()

        for tk_name in tank_list:
            if _sum_es_elec:
                # kWh activa como "neto"
                i_v = self.parse_float(self.get_var(f"inicial_{tk_name}_el_kwh_act").get() or "0")
                f_v = self.parse_float(self.get_var(f"final_{tk_name}_el_kwh_act").get() or "0")
                sum_ini["neto"] += i_v; sum_ini["15"] += i_v
                sum_fin["neto"] += f_v; sum_fin["15"] += f_v
                continue
            elif _sum_es_duc:
                # vol_base como "neto"
                i_v = self.parse_float(self.get_var(f"inicial_{tk_name}_vol_base").get() or "0")
                f_v = self.parse_float(self.get_var(f"final_{tk_name}_vol_base").get() or "0")
                sum_ini["neto"] += i_v; sum_ini["15"] += i_v
                sum_fin["neto"] += f_v; sum_fin["15"] += f_v
                continue
            elif not _sum_es_liq:
                # Gas/esfera/camion gas: vol_nat_prod como "neto"
                i_v = self.parse_float(self.get_var(f"inicial_{tk_name}_vol_nat_prod").get() or "0")
                f_v = self.parse_float(self.get_var(f"final_{tk_name}_vol_nat_prod").get() or "0")
                sum_ini["neto"] += i_v; sum_ini["15"] += i_v
                sum_fin["neto"] += f_v; sum_fin["15"] += f_v
                continue
            
            # Líquidos clásicos: cálculo completo con VCF y densidades
            d_i_raw = self.get_var(f"inicial_{tk_name}_{density_mode_key}").get()
            if not d_i_raw: d_i_raw = self.get_var(f"inicial_{tk_name}_dens_lab").get()
            d_i = self.parse_float(d_i_raw)
            table_type = self.get_var(f"inicial_{tk_name}_tabla_vcf").get()
            if not table_type: table_type = "54B (Combustibles)"
            i_temp = self.get_var(f"inicial_{tk_name}_temp").get()
            i_temp = self.parse_float(i_temp) 
            i_bruto = self.interpolar_prod("inicial", tk_name)
            i_agua = self.interpolar_agua("inicial", tk_name)
            i_neto = i_bruto - i_agua
            i_vcf = self.calc_vcf(d_i, i_temp, table_type) if d_i > 0 else 1.0
            i_15 = i_neto * i_vcf
            _di_g = d_i / 1000.0 if d_i > 2.0 else d_i
            i_kv = i_15 * _di_g if _di_g > 0 else 0
            i_ka = i_15 * (_di_g - 0.0011) if _di_g > 0 else 0
            sum_ini["neto"] += i_neto
            sum_ini["15"] += i_15
            sum_ini["kv"] += i_kv
            sum_ini["ka"] += i_ka
            d_f_raw = self.get_var(f"final_{tk_name}_{density_mode_key}").get()
            if not d_f_raw: d_f_raw = self.get_var(f"final_{tk_name}_dens_lab").get()
            d_f = self.parse_float(d_f_raw)
            table_type_f = self.get_var(f"final_{tk_name}_tabla_vcf").get()
            if not table_type_f: table_type_f = "54B (Combustibles)"
            f_temp = self.get_var(f"final_{tk_name}_temp").get()
            f_temp = self.parse_float(f_temp) 
            f_bruto = self.interpolar_prod("final", tk_name)
            f_agua = self.interpolar_agua("final", tk_name)
            f_neto = f_bruto - f_agua
            f_vcf = self.calc_vcf(d_f, f_temp, table_type_f) if d_f > 0 else 1.0
            f_15 = f_neto * f_vcf
            _df_g = d_f / 1000.0 if d_f > 2.0 else d_f
            f_kv = f_15 * _df_g if _df_g > 0 else 0
            f_ka = f_15 * (_df_g - 0.0011) if _df_g > 0 else 0
            sum_fin["neto"] += f_neto
            sum_fin["15"] += f_15
            sum_fin["kv"] += f_kv
            sum_fin["ka"] += f_ka
        
        avg_d_i = sum_ini["kv"] / sum_ini["15"] if sum_ini["15"] > 0 else 0
        avg_d_f = sum_fin["kv"] / sum_fin["15"] if sum_fin["15"] > 0 else 0
        kv_i, ka_i = sum_ini["kv"], sum_ini["ka"]
        kv_f, ka_f = sum_fin["kv"], sum_fin["ka"]
        dif_net = sum_ini['neto'] - sum_fin['neto']
        dif_15 = sum_ini['15'] - sum_fin['15']
        dif_ka = ka_i - ka_f
        dif_kv = kv_i - kv_f

        try:
            raw_b64 = ICON_REPORT_B64.strip().replace("\n", "").replace("\r", "")
            icon_data = base64.b64decode(raw_b64)
            img = ImageReader(BytesIO(icon_data))
            c.drawImage(img, 30, h-70, width=100, height=50, preserveAspectRatio=True, mask=None)
        except: pass
        
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(w/2, h-40, "ARCA - DGA")
        num_print = self.get_var('car_num_planilla_gen').get()
        if is_partial and ddt_obj:
            val = ddt_obj['num_planilla'].get()
            num_print = val if val else num_print

        # TITULO DINAMICO (aplica a todos los reportes, parciales y generales)
        _tm_pl = self.get_tipo_medio()
        if "BARCAZA" in _tm_pl: base_title = "PLANILLA DE SONDAJES - BARCAZA"
        elif "CAMION GAS" in _tm_pl: base_title = "PLANILLA DE MEDICION - CAMION GAS/GLP"
        elif "CAMION" in _tm_pl: base_title = "PLANILLA DE MEDICION - CAMION CISTERNA"
        elif "TANQUE FIJO" in _tm_pl: base_title = "PLANILLA DE SONDAJES - TANQUE FIJO"
        elif "TANQUE FLOTANTE" in _tm_pl: base_title = "PLANILLA DE SONDAJES - TANQUE FLOTANTE"
        elif _tm_pl == "OLEODUCTO": base_title = "ACTA DE MEDICION - OLEODUCTO"
        elif _tm_pl == "POLIDUCTO": base_title = "ACTA DE MEDICION - POLIDUCTO"
        elif _tm_pl == "GASODUCTO": base_title = "ACTA DE MEDICION - GASODUCTO"
        elif _tm_pl == "MEDICION ELECTRICA": base_title = "ACTA DE MEDICION ELECTRICA"
        elif _tm_pl == "ESFERA DE GAS": base_title = "PLANILLA DE MEDICIÓN - ESFERA DE GAS"
        elif "GASERO" in _tm_pl or ("GLP" in _tm_pl and "CAMION" not in _tm_pl): base_title = "PLANILLA DE SONDAJES - BUQUE GASERO/GLP"
        elif "METANERO" in _tm_pl or "GNL" in _tm_pl: base_title = "PLANILLA DE SONDAJES - BUQUE METANERO/GNL"
        elif "QUIMIQUERO" in _tm_pl: base_title = "PLANILLA DE SONDAJES - BUQUE QUIMIQUERO"
        elif "DRAFT SURVEY" in _tm_pl: base_title = "PLANILLA DE SONDAJES - DRAFT SURVEY"
        else: base_title = "PLANILLA DE SONDAJES DE TANQUES DE BUQUES"
            

        c.drawRightString(w-40, h-55, f"NUMERO: {num_print}")
        
        doc_num_safe = ""
        if ddt_obj: doc_num_safe = ddt_obj['numero'].get()
        
        calc_title = suffix.replace(f"DOC_{self.clean_filename(doc_num_safe)}_", "").replace("_", " ") if is_partial else "GENERAL"
        c.setFont("Helvetica-Bold", 9)
        c.drawCentredString(w/2, h-55, base_title)
        c.setFont("Helvetica", 8)
        c.drawCentredString(w/2, h-68, f"AGENCIA DE RECAUDACIÓN ADUANERA - {calc_title}")
        
        all_ddts_assigned = set()
        all_prods_assigned = set()
        for tk_name in tank_list:
            for etapa in ("inicial", "final"):
                d = self.get_var(f"{etapa}_{tk_name}_ddt_assign").get()
                if d: all_ddts_assigned.add(d)
            p = self.get_var(f"inicial_{tk_name}_prod_name").get()
            if p: all_prods_assigned.add(p)
        # La planilla parcial puede corresponder al documento de la etapa final.
        if is_partial:
            all_ddts_assigned = {doc_num_safe}
        txt_ddt = ", ".join(sorted(all_ddts_assigned))
        label_ddt_title = "Documentos" if len(all_ddts_assigned) > 1 else "Documento"
        txt_prod = ", ".join(sorted(all_prods_assigned))
        y_header_start = h - 90
        col1 = 53; col2 = 335; col3 = 595
        c.setFont("Helvetica", 8)
        actores = self._actores_pdf(ddt_obj or {}) if is_partial else self._actores_pdf()
        aduana_cod  = self.aduana_codigo()
        aduana_nom  = self.aduana_nombre()
        lugar_op_val = (self.get_var("car_lop_codigo").get() + " " + self.get_var("car_lop_desc").get()).strip()
        aduana_str  = f"Aduana: {aduana_cod} - {aduana_nom}" if aduana_cod else f"Aduana: {aduana_nom}"

        # Varios intervinientes pueden ocupar más de un renglón por columna.
        def columna(x, ancho, textos):
            y = y_header_start
            for texto in textos:
                for linea in simpleSplit(texto, "Helvetica", 8, ancho):
                    c.drawString(x, y, linea)
                    y -= 12
            return y

        y_izq = columna(col1, col2 - col1 - 8, [
            f"Buque: {self.get_var('car_buque').get()} (IMO: {self.get_var('car_imo').get()})",
            f"Despachante: {actores['despachante']}",
            f"Importador/Exportador: {actores['impexp']}",
            f"MANI: {self.get_var('car_mani').get()}",
            aduana_str,
            f"{label_ddt_title}: {txt_ddt}",
            f"Lugar Op.: {lugar_op_val}" if lugar_op_val else "",
        ])
        y_der = columna(col2, col3 - col2 - 8, [
            aduana_str,
            f"ATA: {actores['ata']}",
            f"Viaje: {self.get_var('car_conocimientos').get()}",
            f"Producto: {txt_prod}",
        ])
        current_y = min(y_header_start - 84, y_izq, y_der - 24)
        if is_partial and ddt_obj:
            tot_sal_l = 0; tot_sal_k = 0
            for s in ddt_obj["salidas"]:
                try: tot_sal_l += self.parse_float(s['litros'].get()); tot_sal_k += self.parse_float(s['kilos'].get())
                except: pass
            doc_l = self.parse_float(ddt_obj['litros'].get())
            doc_k = self.parse_float(ddt_obj['kilos'].get())
            target_l = tot_sal_l if tot_sal_l > 0 else doc_l
            target_k = tot_sal_k if tot_sal_k > 0 else doc_k
            label_diff = "con Salidas" if tot_sal_l > 0 else "con Documento"
            diff_l = dif_15 - target_l
            diff_k = dif_kv - target_k 
            # Por mil: diferencia / valor declarado * 1000
            permil_l = (diff_l / target_l * 1000) if target_l != 0 else 0
            permil_k = (diff_k / target_k * 1000) if target_k != 0 else 0
            is_red_l = abs(permil_l) > 6.0
            is_red_k = abs(permil_k) > 6.0
            c.setFont("Helvetica", 8)
            dens_ddt = self.parse_float(ddt_obj['densidad'].get())
            tipo_doc_str = ddt_obj['tipo_doc'].get() if 'tipo_doc' in ddt_obj else "Detallada"
            c.drawString(col1, current_y, f"Documento {tipo_doc_str}: Litros {doc_l:,.0f}, Kilos {doc_k:,.0f}, Densidad {dens_ddt}")
            y_diff_top = y_der
            col_font_l = colors.red if is_red_l else colors.blue
            txt_l = f"Diferencias Litros (15°C) {label_diff}: {diff_l:,.0f} ({permil_l:.2f} ‰)"
            c.setFillColor(col_font_l)
            c.setFont("Helvetica", 8)
            c.drawString(col2, y_diff_top, txt_l)
            col_font_k = colors.red if is_red_k else colors.blue
            txt_k = f"Diferencias Kilos (Vacío) {label_diff}: {diff_k:,.0f} ({permil_k:.2f} ‰)"
            c.setFillColor(col_font_k)
            c.drawString(col2, y_diff_top - 12, txt_k)
            c.setFillColor(colors.black) 
            y_dens = y_header_start - 12
            c.setFont("Helvetica", 7)
            if lugar_op_val:
                c.drawString(col3, y_dens, f"Lugar Op.: {lugar_op_val}")
                y_dens -= 10
            c.setFont("Helvetica-Bold", 8)
            c.drawString(col3, y_dens, "COMPARATIVAS DENSIDAD:")
            y_dens -= 12
            c.setFont("Helvetica", 7)
            dens_salida_avg = 0
            if ddt_obj["salidas"]:
                tm=0; tv=0
                for s in ddt_obj["salidas"]:
                    dv=self.parse_float(s['densidad'].get()); lv=self.parse_float(s['litros'].get())
                    tm+=(dv*lv); tv+=lv
                if tv>0: dens_salida_avg = tm/tv
            def fmt_diff(v1, v2):
                d = v1 - v2
                pct = (d / v1) * 1000 if v1 != 0 else 0
                return f"{d:.5f} ({pct:.2f} ‰)"
            if dens_salida_avg > 0:
                # Solo comparar contra salidas si hay salidas cargadas
                c.drawString(col3, y_dens, f"Diferencia Doc vs Salida: {fmt_diff(dens_ddt, dens_salida_avg)}")
                y_dens -= 10
                c.drawString(col3, y_dens, f"Diferencia Salida vs Inicial: {fmt_diff(dens_salida_avg, avg_d_i)}")
                y_dens -= 10
                c.drawString(col3, y_dens, f"Diferencia Salida vs Final: {fmt_diff(dens_salida_avg, avg_d_f)}")
                y_dens -= 10
            c.drawString(col3, y_dens, f"Diferencia Doc vs Inicial: {fmt_diff(dens_ddt, avg_d_i)}")
            y_dens -= 10
            c.drawString(col3, y_dens, f"Diferencia Doc vs Final: {fmt_diff(dens_ddt, avg_d_f)}")
            y_dens -= 10
            c.drawString(col3, y_dens, f"Diferencia Ponderada Inicial vs Final: {fmt_diff(avg_d_i, avg_d_f)}")
            current_y -= 10
            c.setFont("Helvetica", 7)
            for s in ddt_obj["salidas"]:
                line_salida = f"Salida {s['numero'].get()}: Litros {s['litros'].get()}, Kilos {s['kilos'].get()}, Densidad {s['densidad'].get()}"
                c.drawString(col1, current_y, line_salida) 
                current_y -= 10
            current_y -= 5
        y_med = current_y - 10
        col_final_header = 600
        # Determinar si este reporte es de tipo marítimo para mostrar calados
        _tmr = self.get_tipo_medio()
        _es_mar_r = _tmr in ("BUQUE","BARCAZA","BUQUE QUIMIQUERO","DRAFT SURVEY",
                             "BUQUE GASERO/GLP","BUQUE METANERO/GNL")

        c.setFont("Helvetica-Bold", 8)
        c.drawString(col1, y_med, "MEDICION INICIAL")
        c.setFont("Helvetica", 8)
        
        f_ini = self.get_var('inicial_Fecha').get()
        h_ini = self.get_var('inicial_Hora').get()
        
        c.drawString(col1 + 140, y_med, f"Fecha: {f_ini}")
        c.drawString(col1 + 220, y_med, f"Hora: {h_ini}")
        if _es_mar_r:
            c_proa_i  = self.get_var('inicial_Calados Proa').get()
            c_popa_i  = self.get_var('inicial_Calados Popa').get()
            trim_i    = self.get_var('inicial_Trimación').get()
            bab_i     = self.get_var('inicial_Calados Babor').get()
            est_i     = self.get_var('inicial_Calados Estribor').get()
            asiento_i = self.get_var('inicial_Lista').get()
            c.drawString(col1, y_med - 10,
                         f"Calados: Proa {c_proa_i} | Popa {c_popa_i} | Trim {trim_i} | Babor {bab_i} | Estribor {est_i} | Escora {asiento_i}")

        c.setFont("Helvetica-Bold", 8)
        c.drawString(col_final_header - 180, y_med, "MEDICION FINAL")
        c.setFont("Helvetica", 8)
        
        f_fin = self.get_var('final_Fecha').get()
        h_fin = self.get_var('final_Hora').get()

        c.drawString(col_final_header + 90, y_med, f"Fecha: {f_fin}")
        c.drawString(col_final_header + 170, y_med, f"Hora: {h_fin}")
        if _es_mar_r:
            c_proa_f  = self.get_var('final_Calados Proa').get()
            c_popa_f  = self.get_var('final_Calados Popa').get()
            trim_f    = self.get_var('final_Trimación').get()
            bab_f     = self.get_var('final_Calados Babor').get()
            est_f     = self.get_var('final_Calados Estribor').get()
            asiento_f = self.get_var('final_Lista').get()
            c.drawString(col_final_header - 180, y_med - 10,
                         f"Calados: Proa {c_proa_f} | Popa {c_popa_f} | Trim {trim_f} | Babor {bab_f} | Estribor {est_f} | Escora {asiento_f}")

        
  
 
        
        y_table = y_med - 25
        c.setLineWidth(2)
        c.line(35, y_table, w-35, y_table)
        
        # ── Headers adaptativos según tipo de medición ──────────────────
        _tm_rep_t = self.get_tipo_medio()
        _es_liq_rep = _tm_rep_t in ("BUQUE","BARCAZA","BUQUE QUIMIQUERO","DRAFT SURVEY")
        _es_gas_rep_t = self.es_gasero()
        _es_duc_rep_t = self.es_ducto()
        _es_el_rep_t  = self.es_electrico()
        _es_tie_rep_t = self.es_tierra()
        _es_cam_rep_t = self.es_camion() and not self.es_camion_gas()
        _es_cgb_rep_t = self.es_camion_gas()
        _es_esf_rep_t = self.es_esfera()
        
        if _es_liq_rep:
            h_col = ["Tanque N° B/E", "Alt.Ref", "Sondeo\nUti", "Sondeo\nAgua", "Temp\nºC", "Sondeo\nCorr", "Litros\nc/agua", "Litros\nAgua", "Litros\nNetos", "F.C.V.", "Litros\n15ºC"]
        elif _es_el_rep_t:
            h_col = ["Punto Medición", "kWh\nActiva", "kWh\nReactiva", "cos fi", "Demanda\nkW", "Tensión\nV", "Corriente\nA", "V·A", "Fases", "—", "—"]
        elif _es_duc_rep_t:
            h_col = ["Tramo/Punto", "Cont.\nInicial", "Cont.\nFinal", "Vol.Línea\nm3", "P línea\nkPa", "T línea\nºC", "Factor Z", "Vol.Base\nm3", "Vol.Base\nKm3", "Caudal\nm3/h", "Masa\nCoriolis"]
        elif _es_gas_rep_t:
            h_col = ["Tanque", "Producto", "Presión\nkPa", "Temp\nºC", "Dens.Liq\nkg/m3", "Vol.Liq\nm3", "Fase", "Vol.Nat\nLts", "Factor Z", "—", "—"]
        elif _es_esf_rep_t:
            h_col = ["Esfera", "Presión\nkPa", "Temp\nºC", "Dens.Liq\nkg/m3", "Vol.Liq\nm3", "Vol.Gas\nBase m3", "Masa\nt", "Fase", "—", "—", "—"]
        elif _es_cgb_rep_t:
            h_col = ["Compartim.", "Presión\nkPa", "Temp\nºC", "Dens.Liq\nkg/m3", "Masa\nkg", "Vol.Líq\nL", "Vol.Gas\nm3", "Fase", "—", "—", "—"]
        elif _es_tie_rep_t or _es_cam_rep_t:
            h_col = ["Tanque/Comp.", "N°Util.", "Sondaje\nmm", "Sondaje\nCorr mm", "Temp\nºC", "Vol.Bruto\nLts", "Litros\nAgua", "Litros\nNetos", "F.C.V.", "Litros\n15ºC", "—"]
        else:
            h_col = ["Tanque N° B/E", "Altura Ref", "Sondeo\nUti", "Sondeo\nAgua", "Temp\nºC", "Sondeo\nCorregido", "Litros\nc/agua", "Litros\nAgua", "Litros\nNetos", "F.C.V.", "Litros\n15ºC"]
        
        h_left = h_col
        h_right = h_col
        x_start = 53
        col_w_name = 50 
        col_w_num = 31 
        c.setFont("Helvetica-Bold", 6)
        def draw_header_row(start_x, headers):
            curr_x = start_x
            for i, h in enumerate(headers):
                w_curr = col_w_name if i == 0 else col_w_num
                y_off = 0 if "\n" not in h else 6
                for l in h.split("\n"): 
                    c.drawString(curr_x, y_table - 8 - y_off, l)
                    y_off -= 6
                curr_x += w_curr
            return curr_x
        end_x_left = draw_header_row(x_start, h_left)
        x_mid = x_start + 360 + 15  # = 428 centrado
        draw_header_row(x_mid, h_right)
        c.line(35, y_table - 25, w-35, y_table - 25)
        y_row = y_table - 35
        c.setFont("Helvetica", 6)
        def val_or_zero(v):
            """Return '0' if value is empty/placeholder."""
            s = str(v).strip()
            if not s or s in ("DD/MM/AAAA", "00:00"): return "0"
            return s
        for tk_name in tank_list:
            i_ref = val_or_zero(self.get_var(f"inicial_{tk_name}_alt_ref").get())
            i_uti = val_or_zero(self.get_var(f"inicial_{tk_name}_alt_uti").get())
            i_temp = self.get_var(f"inicial_{tk_name}_temp").get()
            i_temp = self.parse_float(i_temp) 
            i_corr = val_or_zero(self.get_var(f"inicial_{tk_name}_s_corr").get())
            i_agua_real = val_or_zero(self.get_var(f"inicial_{tk_name}_agua_s_real").get())
            d_i_raw = self.get_var(f"inicial_{tk_name}_{density_mode_key}").get()
            if not d_i_raw: d_i_raw = self.get_var(f"inicial_{tk_name}_dens_lab").get()
            d_i = self.parse_float(d_i_raw)
            table_type = self.get_var(f"inicial_{tk_name}_tabla_vcf").get()
            if not table_type: table_type = "54B (Combustibles)"
            i_bruto = self.interpolar_prod("inicial", tk_name)
            i_agua = self.interpolar_agua("inicial", tk_name)
            i_neto = i_bruto - i_agua
            i_vcf = self.calc_vcf(d_i, i_temp, table_type) if d_i > 0 else 1.0
            i_15 = i_neto * i_vcf
            f_ref = val_or_zero(self.get_var(f"final_{tk_name}_alt_ref").get())
            f_uti = val_or_zero(self.get_var(f"final_{tk_name}_alt_uti").get())
            f_temp = self.get_var(f"final_{tk_name}_temp").get()
            f_temp = self.parse_float(f_temp) 
            f_corr = val_or_zero(self.get_var(f"final_{tk_name}_s_corr").get())
            f_agua_real = val_or_zero(self.get_var(f"final_{tk_name}_agua_s_real").get())
            d_f_raw = self.get_var(f"final_{tk_name}_{density_mode_key}").get()
            if not d_f_raw: d_f_raw = self.get_var(f"final_{tk_name}_dens_lab").get()
            d_f = self.parse_float(d_f_raw)
            table_type_f = self.get_var(f"final_{tk_name}_tabla_vcf").get()
            if not table_type_f: table_type_f = "54B (Combustibles)"
            f_bruto = self.interpolar_prod("final", tk_name)
            f_agua = self.interpolar_agua("final", tk_name)
            f_neto = f_bruto - f_agua
            f_vcf = self.calc_vcf(d_f, f_temp, table_type_f) if d_f > 0 else 1.0
            f_15 = f_neto * f_vcf
            
            # Construir vals_i y vals_f según tipo
            def draw_data_row(start_x, vals):
                curr_x = start_x
                for i, v in enumerate(vals):
                    w_curr = col_w_name if i == 0 else col_w_num
                    c.drawString(curr_x, y_row, str(v))
                    curr_x += w_curr
            
            if _es_liq_rep:
                vals_i = [tk_name, i_ref, i_uti, i_agua_real, f"{i_temp:.1f}" if i_temp else "0", i_corr, f"{i_bruto:.0f}", f"{i_agua:.0f}", f"{i_neto:.0f}", f"{i_vcf:.4f}", f"{i_15:.0f}"]
                vals_f = [tk_name, f_ref, f_uti, f_agua_real, f"{f_temp:.1f}" if f_temp else "0", f_corr, f"{f_bruto:.0f}", f"{f_agua:.0f}", f"{f_neto:.0f}", f"{f_vcf:.4f}", f"{f_15:.0f}"]
            elif _es_el_rep_t:
                def _eg(k): return val_or_zero(self.get_var(k).get())
                vals_i = [tk_name, _eg(f"inicial_{tk_name}_el_kwh_act"), _eg(f"inicial_{tk_name}_el_kwh_rea"),
                          _eg(f"inicial_{tk_name}_el_fp"), _eg(f"inicial_{tk_name}_el_dem"),
                          _eg(f"inicial_{tk_name}_el_V"), _eg(f"inicial_{tk_name}_el_A"),
                          _eg(f"inicial_{tk_name}_el_VA"), _eg(f"inicial_{tk_name}_el_fases"), "—", "—"]
                vals_f = [tk_name, _eg(f"final_{tk_name}_el_kwh_act"), _eg(f"final_{tk_name}_el_kwh_rea"),
                          _eg(f"final_{tk_name}_el_fp"), _eg(f"final_{tk_name}_el_dem"),
                          _eg(f"final_{tk_name}_el_V"), _eg(f"final_{tk_name}_el_A"),
                          _eg(f"final_{tk_name}_el_VA"), _eg(f"final_{tk_name}_el_fases"), "—", "—"]
            elif _es_duc_rep_t:
                def _dg(k): return val_or_zero(self.get_var(k).get())
                vals_i = [tk_name, _dg(f"inicial_{tk_name}_cont_ini"), _dg(f"inicial_{tk_name}_cont_fin"),
                          _dg(f"inicial_{tk_name}_vol_linea"), _dg(f"inicial_{tk_name}_P_lin"),
                          _dg(f"inicial_{tk_name}_T_lin"), _dg(f"inicial_{tk_name}_Z"),
                          _dg(f"inicial_{tk_name}_vol_base"), _dg(f"inicial_{tk_name}_vol_base_km3"),
                          _dg(f"inicial_{tk_name}_caudal_mh"), _dg(f"inicial_{tk_name}_masa_coriolis")]
                vals_f = [tk_name, _dg(f"final_{tk_name}_cont_ini"), _dg(f"final_{tk_name}_cont_fin"),
                          _dg(f"final_{tk_name}_vol_linea"), _dg(f"final_{tk_name}_P_lin"),
                          _dg(f"final_{tk_name}_T_lin"), _dg(f"final_{tk_name}_Z"),
                          _dg(f"final_{tk_name}_vol_base"), _dg(f"final_{tk_name}_vol_base_km3"),
                          _dg(f"final_{tk_name}_caudal_mh"), _dg(f"final_{tk_name}_masa_coriolis")]
            elif _es_gas_rep_t:
                def _gg(k): return val_or_zero(self.get_var(k).get())
                vals_i = [tk_name, _gg(f"inicial_{tk_name}_prod_name"), _gg(f"inicial_{tk_name}_presion"),
                          _gg(f"inicial_{tk_name}_temp_liq"), _gg(f"inicial_{tk_name}_dens_liq"),
                          _gg(f"inicial_{tk_name}_vol_liq"), _gg(f"inicial_{tk_name}_fase"),
                          _gg(f"inicial_{tk_name}_vol_nat_prod"), _gg(f"inicial_{tk_name}_factor_z"), "—", "—"]
                vals_f = [tk_name, _gg(f"final_{tk_name}_prod_name"), _gg(f"final_{tk_name}_presion"),
                          _gg(f"final_{tk_name}_temp_liq"), _gg(f"final_{tk_name}_dens_liq"),
                          _gg(f"final_{tk_name}_vol_liq"), _gg(f"final_{tk_name}_fase"),
                          _gg(f"final_{tk_name}_vol_nat_prod"), _gg(f"final_{tk_name}_factor_z"), "—", "—"]
            elif _es_esf_rep_t:
                def _sfg(k): return val_or_zero(self.get_var(k).get())
                vals_i = [tk_name, _sfg(f"inicial_{tk_name}_esf_pres"), _sfg(f"inicial_{tk_name}_esf_temp"),
                          _sfg(f"inicial_{tk_name}_esf_dens"), _sfg(f"inicial_{tk_name}_vol_liq"),
                          _sfg(f"inicial_{tk_name}_esf_vol_gas"), _sfg(f"inicial_{tk_name}_esf_masa"),
                          _sfg(f"inicial_{tk_name}_esf_fase"), "—", "—", "—"]
                vals_f = [tk_name, _sfg(f"final_{tk_name}_esf_pres"), _sfg(f"final_{tk_name}_esf_temp"),
                          _sfg(f"final_{tk_name}_esf_dens"), _sfg(f"final_{tk_name}_vol_liq"),
                          _sfg(f"final_{tk_name}_esf_vol_gas"), _sfg(f"final_{tk_name}_esf_masa"),
                          _sfg(f"final_{tk_name}_esf_fase"), "—", "—", "—"]
            elif _es_cgb_rep_t:
                def _cgg(k): return val_or_zero(self.get_var(k).get())
                vals_i = [tk_name, _cgg(f"inicial_{tk_name}_cg_pres"), _cgg(f"inicial_{tk_name}_cg_temp"),
                          _cgg(f"inicial_{tk_name}_cg_dens"), _cgg(f"inicial_{tk_name}_cg_masa"),
                          _cgg(f"inicial_{tk_name}_cg_vol"), _cgg(f"inicial_{tk_name}_cg_vol_gas"),
                          _cgg(f"inicial_{tk_name}_fase"), "—", "—", "—"]
                vals_f = [tk_name, _cgg(f"final_{tk_name}_cg_pres"), _cgg(f"final_{tk_name}_cg_temp"),
                          _cgg(f"final_{tk_name}_cg_dens"), _cgg(f"final_{tk_name}_cg_masa"),
                          _cgg(f"final_{tk_name}_cg_vol"), _cgg(f"final_{tk_name}_cg_vol_gas"),
                          _cgg(f"final_{tk_name}_fase"), "—", "—", "—"]
            else:
                # Tierra y camión cisterna
                def _tg(k): return val_or_zero(self.get_var(k).get())
                vals_i = [tk_name, _tg(f"inicial_{tk_name}_num_uti"), _tg(f"inicial_{tk_name}_s_tierra"),
                          _tg(f"inicial_{tk_name}_s_corr"), f"{i_temp:.1f}" if i_temp else "0",
                          _tg(f"inicial_{tk_name}_vol_bruto"), f"{i_agua:.0f}",
                          f"{i_neto:.0f}", f"{i_vcf:.4f}", f"{i_15:.0f}", "—"]
                vals_f = [tk_name, _tg(f"final_{tk_name}_num_uti"), _tg(f"final_{tk_name}_s_tierra"),
                          _tg(f"final_{tk_name}_s_corr"), f"{f_temp:.1f}" if f_temp else "0",
                          _tg(f"final_{tk_name}_vol_bruto"), f"{f_agua:.0f}",
                          f"{f_neto:.0f}", f"{f_vcf:.4f}", f"{f_15:.0f}", "—"]
            draw_data_row(x_start, vals_i)
            draw_data_row(x_mid, vals_f)
            y_row -= 10
            if y_row < 50: c.showPage(); y_row = h - 50
        c.line(35, y_row+5, w-35, y_row+5); y_row -= 5 
        c.setFont("Helvetica-Bold", 8)
        c.setFillColor(colors.blue)
        texto_inicial = f"El total de litros naturales es {sum_ini['neto']:,.0f} y de litros a 15 es {sum_ini['15']:,.0f}"
        c.drawString(x_start, y_row, texto_inicial)
        texto_final = f"El total de litros naturales es {sum_fin['neto']:,.0f} y de litros a 15 es {sum_fin['15']:,.0f}"
        c.drawString(x_mid, y_row, texto_final)
        y_row -= 10
        c.setFillColor(colors.black)
        y_row -= 15

        if is_partial:
            x_transf = x_mid + 245 
            def draw_stat_line(lbl, val_i, val_f, transf_label=None, transf_val=None, color_transf=colors.black):
                c.setFillColor(colors.black)
                c.drawString(x_start, y_row, f"{lbl}: {val_i}")
                c.drawString(x_mid, y_row, f"{lbl}: {val_f}")
                if transf_label:
                    c.setFillColor(colors.black)
                    c.setFont("Helvetica-Bold", 8)
                    c.drawString(x_transf, y_row, f"{transf_label}: ")
                    if transf_val is not None:
                        c.setFillColor(color_transf)
                        c.setFont("Helvetica", 8)
                        width_lbl = c.stringWidth(f"{transf_label}: ", "Helvetica-Bold", 8)
                        c.drawString(x_transf + width_lbl, y_row, str(transf_val))
                c.setFillColor(colors.black) 
            
            c.setFont("Helvetica", 8)
            draw_stat_line("Total Litros Naturales Netos", f"{sum_ini['neto']:,.0f}", f"{sum_fin['neto']:,.0f}", "Diferencia Litros Naturales", f"{dif_net:,.0f}")
            y_row -= 12
            draw_stat_line("Total Litros a 15º C", f"{sum_ini['15']:,.0f}", f"{sum_fin['15']:,.0f}", "Diferencia Litros a 15 C", f"{dif_15:,.0f}")
            y_row -= 12
            draw_stat_line("Densidad del producto", f"{avg_d_i:.4f}", f"{avg_d_f:.4f}", "Diferencia Kilos Aire", f"{dif_ka:,.0f}")
            y_row -= 12
            draw_stat_line("Total Kilos Aire", f"{ka_i:,.0f}", f"{ka_f:,.0f}", "Diferencia Kilos Vacío", f"{dif_kv:,.0f}")
            y_row -= 12
            c.setFont("Helvetica-Bold", 8)
            c.drawString(x_start, y_row, f"Total Kilogramos al Vacío: {kv_i:,.0f}")
            c.drawString(x_mid, y_row, f"Total Kilogramos al Vacío: {kv_f:,.0f}")
            dens_transf = avg_d_f if avg_d_f > 0 else avg_d_i
            c.drawString(x_transf, y_row, "Densidad Doc: ")
            c.setFont("Helvetica", 8)
            c.drawString(x_transf + c.stringWidth("Densidad Doc: ", "Helvetica-Bold", 8), y_row, f"{dens_transf:.4f}")
            y_row -= 12
            y_row -= 25
        else:
            c.setFont("Helvetica-Bold", 10)
            c.drawString(53, y_row, "Producto por Tanque:")
            y_row -= 15
            mapa_ddt = {}
            for tk_name in tank_list:
                d_assign = self.get_var(f"inicial_{tk_name}_ddt_assign").get()
                if d_assign:
                    if d_assign not in mapa_ddt: mapa_ddt[d_assign] = []
                    mapa_ddt[d_assign].append(tk_name)
            c.setFont("Helvetica", 8)
            for d_num, tks in mapa_ddt.items():
                found = next((d for d in self.ddt_data if d["numero"].get() == d_num), None)
                if found:
                    prod = found["producto"].get()
                    pos = found["pos_arancel"].get()
                    tipo = found["tipo_doc"].get() if "tipo_doc" in found else "Detallada"
                    chunks = [tks[i:i + 4] for i in range(0, len(tks), 4)]
                    first_chunk = ", ".join(chunks[0])
                    linea = f"Documento {tipo}: {d_num} - {prod} - Pos. Arancelaria: {pos} - Tanques: {first_chunk}"
                    c.drawString(53, y_row, linea)
                    y_row -= 12
                    for chunk in chunks[1:]:
                        linea_cont = f"       (Cont. Tanques): {', '.join(chunk)}"
                        c.drawString(53, y_row, linea_cont)
                        y_row -= 12
        y_sig_line = 40
        y_sig_text = 30
        c.setLineWidth(1)
        c.setFillColor(colors.black)
        c.line(40, y_sig_line, 190, y_sig_line)
        c.drawCentredString(115, y_sig_text, "Aduana Inicial")
        c.line(240, y_sig_line, 390, y_sig_line)
        c.drawCentredString(315, y_sig_text, "Interesado Inicial")
        c.line(440, y_sig_line, 590, y_sig_line)
        c.drawCentredString(515, y_sig_text, "Aduana Final")
        c.line(640, y_sig_line, 790, y_sig_line)
        c.drawCentredString(715, y_sig_text, "Interesado Final")
        c.showPage()
        if not shared_canvas:
            c.save()
            return full_path
        return None

