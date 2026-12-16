"""
Auto-updater silencioso para el Sistema de Medición.

Al iniciar la aplicación, en un hilo en segundo plano:
  - Si no hay internet: no hace nada (silencioso).
  - Si hay internet: descarga el archivo VERSION del repositorio público en GitHub.
  - Si la versión remota es mayor que la local, descarga el ZIP de la rama main.
  - Una vez completada la descarga, pregunta al usuario si desea actualizar.
  - Si el usuario acepta: extrae el ZIP, reemplaza los archivos del programa
    (preservando datos locales: .db, .meg, autosave.json) y solicita reiniciar.

Requiere solo la biblioteca estándar de Python.
"""

import os
import sys
import io
import json
import shutil
import zipfile
import tempfile
import threading
import urllib.request
import urllib.error

GITHUB_USER = "festivill"
GITHUB_REPO = "medicion"
GITHUB_BRANCH = "main"

VERSION_URL = f"https://raw.githubusercontent.com/{GITHUB_USER}/{GITHUB_REPO}/{GITHUB_BRANCH}/VERSION"
ZIP_URL = f"https://github.com/{GITHUB_USER}/{GITHUB_REPO}/archive/refs/heads/{GITHUB_BRANCH}.zip"

NET_TIMEOUT = 5  # segundos para chequeo rápido de versión
DOWNLOAD_TIMEOUT = 60  # segundos para descarga del ZIP

PRESERVE_PATTERNS = (
    ".db", ".meg", ".bak", ".tar.gz",
)
PRESERVE_NAMES = {
    "autosave.json",
    ".git",
    "__pycache__",
}
# Bases distribuidas desde el repo: en cada actualización se fusionan con la
# copia local del cliente en vez de reemplazarla. Las filas del repo se
# insertan/actualizan según su clave natural; las filas que el cliente cargó
# localmente (claves que no están en el repo) se conservan.
# funcionarios.db NO se distribuye (datos personales): cada instalación crea la
# suya en blanco y ninguna actualización la toca.
MERGE_DB_KEYS = {
    "aduanas.db": {
        "aduanas": ("codigo",),
        "lugares_operativos": ("codigo", "aduana_codigo"),
        "funciones": ("nombre",),
    },
}


def _app_dir():
    return os.path.dirname(os.path.abspath(__file__))


def _read_local_version():
    path = os.path.join(_app_dir(), "VERSION")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return "0.0.0"


def _parse_version(s):
    s = (s or "").strip().lstrip("vV")
    parts = []
    for chunk in s.split("."):
        num = ""
        for ch in chunk:
            if ch.isdigit():
                num += ch
            else:
                break
        parts.append(int(num) if num else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:4])


def _fetch_remote_version():
    try:
        req = urllib.request.Request(
            VERSION_URL,
            headers={"User-Agent": "medicion45-updater"},
        )
        with urllib.request.urlopen(req, timeout=NET_TIMEOUT) as resp:
            data = resp.read().decode("utf-8", errors="ignore").strip()
            return data.splitlines()[0].strip() if data else None
    except Exception:
        return None


def _download_zip():
    try:
        req = urllib.request.Request(
            ZIP_URL,
            headers={"User-Agent": "medicion45-updater"},
        )
        with urllib.request.urlopen(req, timeout=DOWNLOAD_TIMEOUT) as resp:
            buf = io.BytesIO()
            shutil.copyfileobj(resp, buf)
            buf.seek(0)
            return buf.getvalue()
    except Exception:
        return None


def _should_preserve(rel_path):
    name = os.path.basename(rel_path)
    if name in PRESERVE_NAMES:
        return True
    for part in rel_path.replace("\\", "/").split("/"):
        if part in PRESERVE_NAMES:
            return True
    for pat in PRESERVE_PATTERNS:
        if name.endswith(pat):
            return True
    return False


def _merge_db(src_path, dst_path, table_keys):
    """Fusiona la base del repo (src) sobre la base local del cliente (dst).

    Por cada tabla con clave natural declarada: inserta las filas del repo que
    el cliente no tiene y actualiza las columnas no-clave de las que sí tiene
    (el repo es autoritativo para sus propias filas). Las filas locales cuya
    clave no existe en el repo quedan intactas. Tablas sin clave declarada se
    fusionan por coincidencia exacta de todas las columnas (solo inserción)."""
    import sqlite3

    if not os.path.exists(dst_path):
        shutil.copy2(src_path, dst_path)
        return

    src = sqlite3.connect(src_path)
    dst = sqlite3.connect(dst_path, timeout=10)
    try:
        tables = [
            r[0] for r in src.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name != 'sqlite_sequence'"
            )
        ]
        for table in tables:
            create_sql = src.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name=?",
                (table,),
            ).fetchone()[0]
            exists = dst.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                (table,),
            ).fetchone()
            if not exists:
                dst.execute(create_sql)

            cols = [r[1] for r in src.execute(f"PRAGMA table_info('{table}')")]
            data_cols = [c for c in cols if c != "id"]
            keys = table_keys.get(table)
            if keys is None:
                keys, value_cols = tuple(data_cols), []
            else:
                value_cols = [c for c in data_cols if c not in keys]

            col_list = ", ".join(data_cols)
            placeholders = ", ".join("?" for _ in data_cols)
            where_key = " AND ".join(f"{k} IS ?" for k in keys)

            for row in src.execute(f"SELECT {col_list} FROM {table}"):
                vals = dict(zip(data_cols, row))
                key_vals = [vals[k] for k in keys]
                found = dst.execute(
                    f"SELECT 1 FROM {table} WHERE {where_key}", key_vals
                ).fetchone()
                if not found:
                    dst.execute(
                        f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})",
                        row,
                    )
                elif value_cols:
                    set_expr = ", ".join(f"{c} = ?" for c in value_cols)
                    dst.execute(
                        f"UPDATE {table} SET {set_expr} WHERE {where_key}",
                        [vals[c] for c in value_cols] + key_vals,
                    )
        dst.commit()
    finally:
        src.close()
        dst.close()


def _extraer_zip(zf, destino):
    """Extrae el ZIP preservando los permisos Unix que trae cada entrada.

    zipfile.extractall() los descarta y deja todo en 0644: el lanzador
    (run.sh) perdía el bit de ejecución en cada actualización y el acceso
    directo del escritorio dejaba de abrir la aplicación."""
    for zi in zf.infolist():
        ruta = zf.extract(zi, destino)
        modo = (zi.external_attr >> 16) & 0o7777
        if modo:   # 0 = el ZIP no trae permisos (p.ej. creado en Windows)
            try:
                os.chmod(ruta, modo)
            except OSError:
                pass


def _restaurar_ejecutables(app_dir):
    """Red de seguridad: deja los lanzadores ejecutables aunque el ZIP no
    haya traído permisos (ZIP generado en Windows, umask restrictiva, etc.)."""
    for rel in ("run.sh", "instalar.sh", os.path.join("tests", "run_all.sh")):
        ruta = os.path.join(app_dir, rel)
        if os.path.isfile(ruta):
            try:
                os.chmod(ruta, os.stat(ruta).st_mode | 0o111)
            except OSError:
                pass


def _apply_update(zip_bytes, app_dir):
    """Extrae el ZIP a una carpeta temporal y copia los archivos al app_dir.
    Preserva archivos de datos locales. Devuelve (ok, mensaje)."""
    tmp_root = tempfile.mkdtemp(prefix="medicion45_upd_")
    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            _extraer_zip(zf, tmp_root)

        entries = [e for e in os.listdir(tmp_root) if os.path.isdir(os.path.join(tmp_root, e))]
        if not entries:
            return False, "El paquete descargado no contiene archivos."
        src_root = os.path.join(tmp_root, entries[0])

        for dirpath, dirnames, filenames in os.walk(src_root):
            dirnames[:] = [d for d in dirnames if d not in PRESERVE_NAMES]
            rel_dir = os.path.relpath(dirpath, src_root)
            target_dir = app_dir if rel_dir == "." else os.path.join(app_dir, rel_dir)
            os.makedirs(target_dir, exist_ok=True)
            for fname in filenames:
                rel_file = fname if rel_dir == "." else os.path.join(rel_dir, fname)
                src_file = os.path.join(dirpath, fname)
                dst_file = os.path.join(target_dir, fname)
                if fname in MERGE_DB_KEYS and rel_dir == ".":
                    try:
                        _merge_db(src_file, dst_file, MERGE_DB_KEYS[fname])
                    except Exception:
                        pass  # base local en uso o corrupta: se reintenta en el próximo update
                    continue
                if _should_preserve(rel_file):
                    continue
                try:
                    shutil.copy2(src_file, dst_file)
                except PermissionError:
                    try:
                        if os.path.exists(dst_file):
                            os.replace(src_file, dst_file)
                    except Exception as e:
                        return False, f"No se pudo reemplazar {rel_file}: {e}"
                except Exception as e:
                    return False, f"Error copiando {rel_file}: {e}"
        _restaurar_ejecutables(app_dir)
        return True, "Actualización aplicada correctamente."
    finally:
        try:
            shutil.rmtree(tmp_root, ignore_errors=True)
        except Exception:
            pass


def _instalar_dependencias():
    """Tras aplicar una actualización, instala las dependencias que falten
    (requirements.txt puede haber sumado librerías nuevas, p.ej. python-docx).
    Best-effort: si falla, la app avisa al usar la función que la necesite."""
    try:
        import subprocess
        req = os.path.join(_app_dir(), "requirements.txt")
        if os.path.exists(req):
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "--quiet",
                 "--no-warn-script-location", "-r", req],
                timeout=300,
            )
    except Exception:
        pass


def _ask_and_apply(root, zip_bytes, remote_version, local_version):
    """Se ejecuta en el hilo principal de Tk: pregunta al usuario y aplica."""
    try:
        from tkinter import messagebox
    except Exception:
        return

    msg = (
        f"Hay una nueva versión disponible.\n\n"
        f"   Versión instalada: {local_version}\n"
        f"   Versión disponible: {remote_version}\n\n"
        f"La actualización ya fue descargada.\n"
        f"¿Desea instalarla ahora?"
    )
    try:
        accept = messagebox.askyesno("Actualización disponible", msg, parent=root)
    except Exception:
        accept = False

    if not accept:
        return

    ok, info = _apply_update(zip_bytes, _app_dir())
    if ok:
        _instalar_dependencias()
        try:
            messagebox.showinfo(
                "Actualización completa",
                "La actualización se aplicó correctamente.\n"
                "Cierre y vuelva a abrir el programa para usar la nueva versión.",
                parent=root,
            )
        except Exception:
            pass
    else:
        try:
            messagebox.showwarning(
                "Actualización incompleta",
                f"No fue posible aplicar la actualización:\n\n{info}",
                parent=root,
            )
        except Exception:
            pass


def _worker(root):
    try:
        local_v = _read_local_version()
        remote_v = _fetch_remote_version()
        if not remote_v:
            return  # sin internet o sin respuesta: silencioso
        if _parse_version(remote_v) <= _parse_version(local_v):
            return  # ya estamos al día
        zip_bytes = _download_zip()
        if not zip_bytes:
            return  # falló la descarga: silencioso
        try:
            root.after(0, lambda: _ask_and_apply(root, zip_bytes, remote_v, local_v))
        except Exception:
            pass
    except Exception:
        return


def check_for_updates_async(root, delay_ms=1500):
    """Lanza el chequeo en segundo plano. No bloquea la UI.
    Si no hay internet o cualquier error, falla en silencio."""
    def _start():
        t = threading.Thread(target=_worker, args=(root,), daemon=True)
        t.start()
    try:
        root.after(delay_ms, _start)
    except Exception:
        _start()
