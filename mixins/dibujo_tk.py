"""Vista previa de las mismas láminas vectoriales que se imprimen en el PDF."""
import tkinter as tk
from tkinter import ttk

from visualization.laminas import dibujar_unidad


class DibujoTkMixin:
    def construir_preview_tab(self):
        main = ttk.Frame(self.tab_preview)
        main.pack(fill="both", expand=True)
        barra = tk.Frame(main, bg="#102E46")
        barra.pack(fill="x")
        cv = tk.Canvas(main, bg="#E4EDF1", highlightthickness=0)
        cv.pack(fill="both", expand=True)
        self.etapa_preview = tk.StringVar(value="inicial")

        def actualizar():
            self.refresh_preview_canvas(cv)

        tk.Label(barra, text="Medición", font=("Arial", 10, "bold"), fg="white",
                 bg="#102E46").pack(side="left", padx=(16, 8))
        for etapa in ("inicial", "final"):
            tk.Radiobutton(barra, text=etapa.capitalize(), value=etapa, variable=self.etapa_preview,
                           command=actualizar, indicatoron=False, selectcolor="#007568",
                           fg="white", bg="#234863", activebackground="#176D7C",
                           activeforeground="white", bd=0, width=9, pady=7,
                           font=("Arial", 9, "bold")).pack(side="left", padx=1, pady=9)

        def boton(texto, comando, color, lado):
            tk.Button(barra, text=texto, command=comando, bg=color, fg="white",
                      cursor="hand2", bd=0, padx=12, pady=7, font=("Arial", 9, "bold")
                      ).pack(side=lado, padx=7, pady=9)

        boton("Actualizar", actualizar, "#234863", "left")
        boton("Generar reportes PDF…", self.generar_con_seleccion, "#007568", "right")
        boton("Vista previa PDF", self.preview_pdf_temp, "#234863", "right")

        # Agrupar los eventos al arrastrar el borde de la ventana.
        pendiente = None

        def cancelar(event):
            nonlocal pendiente
            if pendiente is not None:
                cv.after_cancel(pendiente)
                pendiente = None

        def redimensionar(event):
            nonlocal pendiente
            cancelar(event)
            pendiente = cv.after(60, actualizar)

        cv.bind("<Destroy>", cancelar)
        cv.bind("<Configure>", redimensionar)
        cv.bind("<Map>", lambda event: actualizar())

    def refresh_preview_canvas(self, cv):
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 200 or h < 140:
            return
        cv.delete("all")
        etapa = self.etapa_preview.get()
        lados = ("BABOR", "ESTRIBOR") if self.es_maritimo() else ("AMBOS",)
        alto = (h - 12) / len(lados)
        for i, lado in enumerate(lados):
            self.dibujar_unidad_tk(cv, 12, 12 + i * alto, w - 24, alto - 12, lado, etapa)

    def dibujar_unidad_tk(self, cv, x, y, width, height, side_label, etapa_key,
                          tank_names=None, carb_names=None):
        dibujar_unidad(self, cv, x, y, width, height, side_label, etapa_key, tank_names, carb_names)

    dibujar_buque_tk = dibujar_unidad_tk
