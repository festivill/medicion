# Sistema de Medición de Hidrocarburos ARCA

Aplicación de escritorio para la confección de planillas oficiales de medición
de hidrocarburos líquidos y gaseosos según las normas vigentes:

- **ASTM D1250-1980** (tablas impresas — 4 zonas de densidad en Tabla 54B)
- **API MPMS 11.1-2004** (cálculo digital — K0=346.4228, K1=0.4033 en 54B)
- **VCF para gases**: GLP (K0/rho²), GNL (α=0.00468) y NH₃ (α=0.00226)

## Instalación

1. Bajar este repositorio: **Code → Download ZIP** (o `git clone`).
2. Descomprimir en una carpeta.
3. Ejecutar el instalador de su sistema:
   - **Windows**: doble clic en **`instalar.bat`**.
   - **Linux**: `bash instalar.sh`.

Ambos instaladores dejan todo listo sin permisos de administrador (en Linux
solo piden `sudo` si falta Tkinter/venv del sistema): Python con Tkinter,
las dependencias (`reportlab`) y un acceso directo con el ícono ARCA en el
escritorio / menú de aplicaciones.

Para abrir el programa: el acceso directo **"Sistema de Medición"**, o
`Medicion.bat` (Windows) / `./run.sh` (Linux) dentro de la carpeta.

El detalle de qué descarga y configura cada instalador está en
[`INSTALL.md`](INSTALL.md).

## Documentos y salidas

Cargá el despachante, el importador o exportador, la agencia marítima (ATA)
y sus CUIT en el primer documento. Al agregar otro, se copian esos datos
una vez. Podés editarlos por separado o usar **Copiar del 1er doc**.

Cada cargo o denuncia usa los datos de su documento. El PDF muestra el
operador y la agencia con sus CUIT. El Word muestra el nombre del operador.
Las planillas incluyen también al despachante.

Al abrir mediciones antiguas, el programa recupera los datos de la carátula
si el documento no los tenía. Si falta solo el nombre o el CUIT, completa
el par cuando coincide el otro dato. Las plantillas de carátula no cambian
los intervinientes de los documentos.

## Láminas técnicas

En la vista previa podés alternar entre la medición inicial y la final.
El informe técnico usa los mismos dibujos vectoriales. Son esquemas sin
escala. Los colores identifican el producto y el azul marca el agua libre.

En buques, el porcentaje de altura se obtiene a partir del vacío medido
con la UTI y la altura de referencia. **CB** identifica las carboneras.
Para cargas de gas se indica la proporción de líquido cuando se conocen
los dos volúmenes de fase. En gaseros con datos de proceso se muestran
la presión y la temperatura. En tierra se distingue entre sondaje desde
el fondo (INNAGE) y espacio libre (ULLAGE). Un guion indica que falta
información para esa lectura.

Para generar un muestrario de los 15 medios con datos ficticios, ejecutá
`python tests/laminas_ejemplo.py ejemplo.pdf` con el entorno del programa.

## Actualización automática

Al abrirse, el programa consulta en segundo plano si hay una versión nueva
publicada en este repositorio. Si la hay, descarga el paquete y le pregunta
al usuario si desea instalarla. Si no hay conexión a Internet, no hace nada
(silencioso). Los datos locales (`.db`, `.meg`, `autosave.json`) se preservan
en todas las actualizaciones.

## Estructura

- `main.py` — punto de entrada.
- `app.py` — aplicación principal (UI Tkinter, lógica de cálculo).
- `updater.py` — módulo de auto-actualización.
- `db/` — acceso a SQLite (funcionarios, aduanas, lugares operativos).
- `calculations/`, `models/`, `ui/`, `utils/`, `visualization/`, `reports/` —
  módulos auxiliares.
- `assets/` — íconos embebidos.
- `instalar.bat`, `Medicion.bat`, `arca-icon.ico` — instalador y launcher
  para Windows.
- `instalar.sh`, `run.sh`, `arca-icon.png` — instalador y launcher para Linux.
- `requirements.txt`, `INSTALL.md` — dependencias y checklist de instalación.
- `VERSION` — versión actual publicada.
