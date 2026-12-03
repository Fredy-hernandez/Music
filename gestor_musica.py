"""
Gestor de Música Local - Fase 1 (Núcleo de datos, escáner e interfaz base)
Autor Fase 1: Hernández Morales Fredy Alejandro
Módulos implementados: M1 (Escáner), M2 (Lector de metadatos), M3 (Índice SQLite), M10 (UI base)
Autor Fase 3: López Heredia Mariana Donaji 
Módulos implementados: (Editor M5, Organizador M6, Bitácora/Reversión M9, Atajos RNF-07)
"""

import os
import re
import sys
import json
import wave
import shutil
import sqlite3
import subprocess
from datetime import datetime
from pathlib import Path
from collections import defaultdict
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import mutagen
    MUTAGEN_DISPONIBLE = True
except ImportError:
    MUTAGEN_DISPONIBLE = False

EXTENSIONES_SOPORTADAS = {".mp3", ".flac", ".wav", ".m4a", ".ogg"}
DB_PATH = "biblioteca_musica.db"


# ==============================================================================
# CAPA DE DATOS (SQLite Local: Índice + Bitácora) - M3 y M9
# ==============================================================================
class GestorBaseDatos:
    """Administra el índice local, las consultas y la bitácora de operaciones reversibles."""

    def __init__(self, ruta_db: str = DB_PATH):
        self.ruta_db = ruta_db
        self._inicializar_tablas()

    def _conectar(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.ruta_db)
        conn.row_factory = sqlite3.Row
        return conn

    def _inicializar_tablas(self):
        with self._conectar() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS carpetas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ruta TEXT UNIQUE NOT NULL,
                    fecha_agregado TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS canciones (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ruta TEXT UNIQUE NOT NULL,
                    nombre_archivo TEXT NOT NULL,
                    titulo TEXT NOT NULL,
                    artista TEXT NOT NULL,
                    album TEXT NOT NULL,
                    anio TEXT NOT NULL,
                    genero TEXT NOT NULL,
                    duracion_seg INTEGER NOT NULL,
                    duracion_texto TEXT NOT NULL,
                    formato TEXT NOT NULL,
                    tamano_bytes INTEGER NOT NULL,
                    incompleto INTEGER NOT NULL DEFAULT 0,
                    fecha_indexado TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS bitacora (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    operacion TEXT NOT NULL,
                    fecha TEXT NOT NULL,
                    detalles_json TEXT NOT NULL,
                    revertida INTEGER NOT NULL DEFAULT 0
                )
            """)

    def registrar_carpeta(self, ruta_carpeta: str):
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._conectar() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO carpetas (ruta, fecha_agregado) VALUES (?, ?)",
                (ruta_carpeta, ahora)
            )

    def obtener_carpetas(self) -> list[str]:
        with self._conectar() as conn:
            cur = conn.execute("SELECT ruta FROM carpetas ORDER BY ruta")
            return [fila["ruta"] for fila in cur.fetchall()]

    def guardar_cancion(self, datos: dict):
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._conectar() as conn:
            conn.execute("""
                INSERT INTO canciones (
                    ruta, nombre_archivo, titulo, artista, album, anio, genero,
                    duracion_seg, duracion_texto, formato, tamano_bytes, incompleto, fecha_indexado
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(ruta) DO UPDATE SET
                    nombre_archivo=excluded.nombre_archivo,
                    titulo=excluded.titulo,
                    artista=excluded.artista,
                    album=excluded.album,
                    anio=excluded.anio,
                    genero=excluded.genero,
                    duracion_seg=excluded.duracion_seg,
                    duracion_texto=excluded.duracion_texto,
                    formato=excluded.formato,
                    tamano_bytes=excluded.tamano_bytes,
                    incompleto=excluded.incompleto,
                    fecha_indexado=excluded.fecha_indexado
            """, (
                datos["ruta"], datos["nombre_archivo"], datos["titulo"],
                datos["artista"], datos["album"], datos["anio"], datos["genero"],
                datos["duracion_seg"], datos["duracion_texto"], datos["formato"],
                datos["tamano_bytes"], datos["incompleto"], ahora
            ))

    def actualizar_ruta_cancion(self, cancion_id: int, nueva_ruta: str):
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._conectar() as conn:
            conn.execute("""
                UPDATE canciones
                SET ruta = ?, nombre_archivo = ?, fecha_indexado = ?
                WHERE id = ?
            """, (nueva_ruta, Path(nueva_ruta).name, ahora, cancion_id))

    def buscar_canciones(
        self,
        texto: str = "",
        genero: str = "Todos",
        anio: str = "Todos",
        formato: str = "Todos",
        duracion: str = "Todas",
        carpeta: str = "Todas"
    ) -> list[dict]:
        """M4: Consulta el índice por texto y filtros combinados."""
        consulta = "SELECT * FROM canciones WHERE 1=1"
        params = []

        if texto.strip():
            patron = f"%{texto.strip()}%"
            consulta += " AND (titulo LIKE ? OR artista LIKE ? OR album LIKE ? OR nombre_archivo LIKE ?)"
            params.extend([patron, patron, patron, patron])

        if genero != "Todos":
            consulta += " AND genero = ?"
            params.append(genero)

        if anio != "Todos":
            consulta += " AND anio = ?"
            params.append(anio)

        if formato != "Todos":
            consulta += " AND formato = ?"
            params.append(formato)

        if duracion == "Corta (< 2 min)":
            consulta += " AND duracion_seg < 120"
        elif duracion == "Media (2 - 5 min)":
            consulta += " AND duracion_seg BETWEEN 120 AND 300"
        elif duracion == "Larga (> 5 min)":
            consulta += " AND duracion_seg > 300"

        if carpeta != "Todas":
            consulta += " AND ruta LIKE ?"
            params.append(f"{carpeta}%")

        consulta += " ORDER BY artista, album, titulo"
        with self._conectar() as conn:
            cur = conn.execute(consulta, params)
            return [dict(fila) for fila in cur.fetchall()]

    def obtener_cancion_por_id(self, cancion_id: int) -> dict | None:
        with self._conectar() as conn:
            cur = conn.execute("SELECT * FROM canciones WHERE id = ?", (cancion_id,))
            fila = cur.fetchone()
            return dict(fila) if fila else None

    def eliminar_registro_por_id(self, cancion_id: int):
        with self._conectar() as conn:
            conn.execute("DELETE FROM canciones WHERE id = ?", (cancion_id,))

    def obtener_valores_unicos(self, columna: str) -> list[str]:
        if columna not in {"genero", "anio", "formato"}:
            return []
        with self._conectar() as conn:
            cur = conn.execute(f"SELECT DISTINCT {columna} FROM canciones ORDER BY {columna}")
            return [fila[0] for fila in cur.fetchall() if fila[0]]

    def actualizar_indice_incremental(self) -> tuple[int, int]:
        """M3: Agrega archivos nuevos y elimina registros inexistentes."""
        eliminados = 0
        nuevos = 0

        with self._conectar() as conn:
            cur = conn.execute("SELECT id, ruta FROM canciones")
            rutas_en_bd = set()
            for fila in cur.fetchall():
                if not os.path.exists(fila["ruta"]):
                    conn.execute("DELETE FROM canciones WHERE id = ?", (fila["id"],))
                    eliminados += 1
                else:
                    rutas_en_bd.add(fila["ruta"])

        for carpeta in self.obtener_carpetas():
            if not os.path.isdir(carpeta):
                continue
            for ruta_archivo in escanear_carpeta(carpeta):
                ruta_abs = os.path.abspath(ruta_archivo)
                if ruta_abs not in rutas_en_bd:
                    self.guardar_cancion(leer_metadatos(ruta_abs))
                    nuevos += 1

        return nuevos, eliminados

    def registrar_operacion_bitacora(self, operacion: str, detalles: list[dict]):
        """M9: Guarda el estado anterior antes de aplicar cambios."""
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._conectar() as conn:
            conn.execute(
                "INSERT INTO bitacora (operacion, fecha, detalles_json, revertida) VALUES (?, ?, ?, 0)",
                (operacion, ahora, json.dumps(detalles, ensure_ascii=False))
            )

    def obtener_ultima_operacion_reversible(self) -> dict | None:
        with self._conectar() as conn:
            cur = conn.execute(
                "SELECT * FROM bitacora WHERE revertida = 0 ORDER BY id DESC LIMIT 1"
            )
            fila = cur.fetchone()
            return dict(fila) if fila else None

    def marcar_operacion_revertida(self, bitacora_id: int):
        with self._conectar() as conn:
            conn.execute("UPDATE bitacora SET revertida = 1 WHERE id = ?", (bitacora_id,))

    def obtener_estadisticas(self) -> dict:
        with self._conectar() as conn:
            total = conn.execute("SELECT COUNT(*) FROM canciones").fetchone()[0]
            incompletos = conn.execute("SELECT COUNT(*) FROM canciones WHERE incompleto = 1").fetchone()[0]
            ultima = conn.execute("SELECT MAX(fecha_indexado) FROM canciones").fetchone()[0]
            return {
                "total": total,
                "incompletos": incompletos,
                "ultima_actualizacion": ultima or "Sin indexar"
            }


# ==============================================================================
# CAPA DE LÓGICA - M1, M2, M5, M6, M7, M8 y M9
# ==============================================================================
def formatear_duracion(segundos: int) -> str:
    return f"{segundos // 60:02d}:{segundos % 60:02d}"


def formatear_tamano(bytes_val: int) -> str:
    return f"{bytes_val / (1024 * 1024):.2f} MB"


def sanitizar_nombre_archivo(texto: str) -> str:
    limpio = re.sub(r'[<>:"/\\|?*]', "_", texto).strip()
    return limpio if limpio and limpio != "Incompleto" else "Desconocido"


def escanear_carpeta(ruta_carpeta: str) -> list[str]:
    """M1: Recorre recursivamente una carpeta y devuelve rutas de audio compatibles."""
    archivos_detectados = []
    for raiz, _, archivos in os.walk(ruta_carpeta):
        for nombre in archivos:
            if Path(nombre).suffix.lower() in EXTENSIONES_SOPORTADAS:
                archivos_detectados.append(os.path.join(raiz, nombre))
    return archivos_detectados


def leer_metadatos(ruta_archivo: str) -> dict:
    """M2: Extrae metadatos incrustados y marca campos vacíos como 'Incompleto'."""
    path_obj = Path(ruta_archivo)
    formato = path_obj.suffix.lstrip(".").upper()
    tamano_bytes = os.path.getsize(ruta_archivo)

    titulo = artista = album = anio = genero = ""
    duracion_seg = 0

    if MUTAGEN_DISPONIBLE:
        try:
            audio = mutagen.File(ruta_archivo, easy=True)
            if audio is not None:
                if getattr(audio, "info", None) and getattr(audio.info, "length", None):
                    duracion_seg = int(audio.info.length)
                if audio.tags:
                    titulo = str(audio.tags.get("title", [""])[0]).strip()
                    artista = str(audio.tags.get("artist", [""])[0]).strip()
                    album = str(audio.tags.get("album", [""])[0]).strip()
                    anio = str(audio.tags.get("date", [""])[0]).strip()[:4]
                    genero = str(audio.tags.get("genre", [""])[0]).strip()
        except Exception:
            pass
    elif formato == "WAV":
        try:
            with wave.open(ruta_archivo, "rb") as wav_file:
                frames = wav_file.getnframes()
                rate = wav_file.getframerate()
                if rate > 0:
                    duracion_seg = int(frames / float(rate))
        except Exception:
            pass

    campos = {
        "titulo": titulo if titulo else "Incompleto",
        "artista": artista if artista else "Incompleto",
        "album": album if album else "Incompleto",
        "anio": anio if anio else "Incompleto",
        "genero": genero if genero else "Incompleto",
    }

    return {
        "ruta": os.path.abspath(ruta_archivo),
        "nombre_archivo": path_obj.name,
        "titulo": campos["titulo"],
        "artista": campos["artista"],
        "album": campos["album"],
        "anio": campos["anio"],
        "genero": campos["genero"],
        "duracion_seg": duracion_seg,
        "duracion_texto": formatear_duracion(duracion_seg),
        "formato": formato,
        "tamano_bytes": tamano_bytes,
        "incompleto": 1 if "Incompleto" in campos.values() else 0,
    }


def reproducir_archivo_local(ruta_archivo: str):
    """M7: Reproduce el archivo directamente desde su ubicación original sin copiarlo."""
    if not os.path.exists(ruta_archivo):
        raise FileNotFoundError(f"El archivo no existe en:\n{ruta_archivo}")
    if sys.platform.startswith("win"):
        os.startfile(ruta_archivo)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", ruta_archivo])
    else:
        subprocess.Popen(["xdg-open", ruta_archivo])


def detectar_duplicados(canciones: list[dict]) -> list[list[dict]]:
    """M8: Agrupa posibles duplicados comparando metadatos o nombre+tamaño."""
    grupos = defaultdict(list)
    for c in canciones:
        if c["titulo"] != "Incompleto" and c["artista"] != "Incompleto":
            clave = ("meta", c["titulo"].lower().strip(), c["artista"].lower().strip())
        else:
            clave = ("archivo", c["nombre_archivo"].lower().strip(), c["tamano_bytes"])
        grupos[clave].append(c)
    return [lista for lista in grupos.values() if len(lista) > 1]


def escribir_metadatos_seguro(ruta_archivo: str, etiquetas: dict):
    """
    M5 + M9: Escribe metadatos usando una copia temporal (.tmp) verificada
    antes de reemplazar el archivo original (RNF-03 y RNF-06).
    """
    if not MUTAGEN_DISPONIBLE:
        raise RuntimeError(
            "La biblioteca 'mutagen' no está instalada.\n"
            "Ejecuta 'pip install mutagen' para habilitar la escritura de metadatos en archivos."
        )

    if not os.path.exists(ruta_archivo):
        raise FileNotFoundError(f"Archivo no encontrado: {ruta_archivo}")

    ruta_tmp = f"{ruta_archivo}.tmp"
    try:
        shutil.copy2(ruta_archivo, ruta_tmp)
        audio = mutagen.File(ruta_tmp, easy=True)
        if audio is None:
            raise ValueError(f"Formato no compatible para edición de etiquetas: {ruta_archivo}")

        if audio.tags is None:
            audio.add_tags()

        mapeo = {
            "titulo": "title",
            "artista": "artist",
            "album": "album",
            "anio": "date",
            "genero": "genre",
        }
        for clave_local, clave_tag in mapeo.items():
            valor = etiquetas.get(clave_local, "").strip()
            if valor and valor != "Incompleto":
                audio.tags[clave_tag] = [valor]
            elif clave_tag in audio.tags:
                del audio.tags[clave_tag]

        audio.save()

        if not os.path.exists(ruta_tmp) or os.path.getsize(ruta_tmp) == 0:
            raise IOError("Fallo al verificar la copia temporal.")

        os.replace(ruta_tmp, ruta_archivo)
    except Exception:
        if os.path.exists(ruta_tmp):
            os.remove(ruta_tmp)
        raise


def mover_archivo_seguro(ruta_origen: str, ruta_destino: str):
    """
    M6 + M9: Copia a un archivo temporal en destino, verifica integridad
    y elimina el origen solo cuando la copia fue verificada.
    """
    os.makedirs(os.path.dirname(ruta_destino), exist_ok=True)
    ruta_tmp = f"{ruta_destino}.tmp"
    try:
        shutil.copy2(ruta_origen, ruta_tmp)
        if os.path.getsize(ruta_tmp) != os.path.getsize(ruta_origen):
            raise IOError("El tamaño de la copia temporal no coincide con el original.")
        os.replace(ruta_tmp, ruta_destino)
        if os.path.abspath(ruta_origen) != os.path.abspath(ruta_destino):
            os.remove(ruta_origen)
    except Exception:
        if os.path.exists(ruta_tmp):
            os.remove(ruta_tmp)
        raise


def construir_plan_reorganizacion(canciones: list[dict], carpeta_destino: str, plantilla: str) -> list[dict]:
    """M6: Genera vista previa antes -> después y detecta conflictos de nombre."""
    plan = []
    destinos_vistos = set()

    for c in canciones:
        ext = Path(c["ruta"]).suffix
        valores = {
            "artista": sanitizar_nombre_archivo(c["artista"]),
            "album": sanitizar_nombre_archivo(c["album"]),
            "titulo": sanitizar_nombre_archivo(c["titulo"]),
            "anio": sanitizar_nombre_archivo(c["anio"]),
            "genero": sanitizar_nombre_archivo(c["genero"]),
        }
        ruta_relativa = plantilla
        for token, val in valores.items():
            ruta_relativa = ruta_relativa.replace(f"{{{token}}}", val)

        partes = [sanitizar_nombre_archivo(p) for p in ruta_relativa.replace("\\", "/").split("/") if p.strip()]
        if not partes:
            partes = [Path(c["ruta"]).stem]

        nueva_ruta = os.path.abspath(os.path.join(carpeta_destino, *partes) + ext)
        conflicto = (
            (os.path.exists(nueva_ruta) and os.path.abspath(c["ruta"]) != nueva_ruta)
            or (nueva_ruta in destinos_vistos)
        )
        destinos_vistos.add(nueva_ruta)

        plan.append({
            "id": c["id"],
            "ruta_actual": c["ruta"],
            "ruta_nueva": nueva_ruta,
            "conflicto": conflicto,
        })

    return plan


# ==============================================================================
# CAPA DE PRESENTACIÓN - M10 (Interfaz Completa + Diálogos y Atajos RNF-07)
# ==============================================================================
class VentanaGestorMusica:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Gestor de Música Local")
        self.root.geometry("1240x700")
        self.db = GestorBaseDatos()

        self._construir_interfaz()
        self._registrar_atajos_teclado()
        self._actualizar_opciones_filtros()
        self._cargar_tabla()

    def _construir_interfaz(self):
        # 1. Barra de herramientas superior
        barra_herramientas = ttk.Frame(self.root, padding=8)
        barra_herramientas.pack(fill=tk.X)

        ttk.Button(barra_herramientas, text="+ Agregar carpeta", command=self.accion_agregar_carpeta).pack(side=tk.LEFT, padx=3)
        ttk.Button(barra_herramientas, text="Actualizar índice", command=self.accion_actualizar_indice).pack(side=tk.LEFT, padx=3)
        ttk.Button(barra_herramientas, text="Revisar duplicados", command=self.accion_revisar_duplicados).pack(side=tk.LEFT, padx=3)
        ttk.Button(barra_herramientas, text="Editar metadatos", command=self.accion_editar_metadatos).pack(side=tk.LEFT, padx=3)
        ttk.Button(barra_herramientas, text="Reorganizar archivos", command=self.accion_reorganizar_archivos).pack(side=tk.LEFT, padx=3)

        self.btn_revertir = ttk.Button(
            barra_herramientas,
            text="Revertir última operación",
            command=self.accion_revertir_ultima_operacion
        )
        self.btn_revertir.pack(side=tk.LEFT, padx=3)

        # Cuadro de búsqueda
        ttk.Label(barra_herramientas, text="Buscar:").pack(side=tk.LEFT, padx=(16, 4))
        self.var_busqueda = tk.StringVar()
        self.var_busqueda.trace_add("write", lambda *_: self._cargar_tabla())
        self.entry_busqueda = ttk.Entry(barra_herramientas, textvariable=self.var_busqueda, width=28)
        self.entry_busqueda.pack(side=tk.LEFT, padx=3)
        ttk.Button(barra_herramientas, text="Limpiar", command=self.accion_limpiar_filtros).pack(side=tk.LEFT, padx=3)

        # 2. Contenedor central de 3 paneles
        contenedor = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        contenedor.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        # Panel izquierdo: Carpetas y filtros
        panel_filtros = ttk.LabelFrame(contenedor, text="Carpetas y Filtros", padding=8, width=230)
        contenedor.add(panel_filtros, weight=1)

        ttk.Label(panel_filtros, text="Carpeta:").pack(anchor=tk.W)
        self.combo_carpeta = ttk.Combobox(panel_filtros, state="readonly")
        self.combo_carpeta.pack(fill=tk.X, pady=(2, 8))
        self.combo_carpeta.bind("<<ComboboxSelected>>", lambda _: self._cargar_tabla())

        ttk.Label(panel_filtros, text="Género:").pack(anchor=tk.W)
        self.combo_genero = ttk.Combobox(panel_filtros, state="readonly")
        self.combo_genero.pack(fill=tk.X, pady=(2, 8))
        self.combo_genero.bind("<<ComboboxSelected>>", lambda _: self._cargar_tabla())

        ttk.Label(panel_filtros, text="Año:").pack(anchor=tk.W)
        self.combo_anio = ttk.Combobox(panel_filtros, state="readonly")
        self.combo_anio.pack(fill=tk.X, pady=(2, 8))
        self.combo_anio.bind("<<ComboboxSelected>>", lambda _: self._cargar_tabla())

        ttk.Label(panel_filtros, text="Formato:").pack(anchor=tk.W)
        self.combo_formato = ttk.Combobox(panel_filtros, state="readonly")
        self.combo_formato.pack(fill=tk.X, pady=(2, 8))
        self.combo_formato.bind("<<ComboboxSelected>>", lambda _: self._cargar_tabla())

        ttk.Label(panel_filtros, text="Duración:").pack(anchor=tk.W)
        self.combo_duracion = ttk.Combobox(
            panel_filtros,
            state="readonly",
            values=["Todas", "Corta (< 2 min)", "Media (2 - 5 min)", "Larga (> 5 min)"]
        )
        self.combo_duracion.set("Todas")
        self.combo_duracion.pack(fill=tk.X, pady=(2, 8))
        self.combo_duracion.bind("<<ComboboxSelected>>", lambda _: self._cargar_tabla())

        # Panel central: Tabla de biblioteca
        panel_tabla = ttk.Frame(contenedor)
        contenedor.add(panel_tabla, weight=4)

        columnas = ("id", "titulo", "artista", "album", "anio", "genero", "duracion", "formato", "estado")
        self.tabla = ttk.Treeview(panel_tabla, columns=columnas, show="headings", selectmode="extended")

        encabezados = {
            "id": ("ID", 40),
            "titulo": ("Título", 190),
            "artista": ("Artista", 145),
            "album": ("Álbum", 145),
            "anio": ("Año", 65),
            "genero": ("Género", 100),
            "duracion": ("Duración", 70),
            "formato": ("Formato", 65),
            "estado": ("Estado", 90),
        }

        for col, (texto, ancho) in encabezados.items():
            self.tabla.heading(col, text=texto)
            self.tabla.column(col, width=ancho, anchor=tk.W if col not in ("id", "anio", "duracion", "formato") else tk.CENTER)

        self.tabla.tag_configure("incompleto", background="#FFF4E5", foreground="#8A4B08")
        self.tabla.bind("<<TreeviewSelect>>", self._al_seleccionar_fila)
        self.tabla.bind("<Double-1>", lambda _: self.accion_reproducir())

        scroll_y = ttk.Scrollbar(panel_tabla, orient=tk.VERTICAL, command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll_y.set)
        self.tabla.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        # Panel derecho: Detalles, Reproductor y Acciones rápidas
        panel_detalles = ttk.LabelFrame(contenedor, text="Detalles y Acciones", padding=10, width=260)
        contenedor.add(panel_detalles, weight=1)

        self.texto_detalles = tk.Text(panel_detalles, wrap=tk.WORD, height=16, width=30, state=tk.DISABLED, bg="#F8F9FA")
        self.texto_detalles.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        ttk.Button(panel_detalles, text="▶ Reproducir (Enter)", command=self.accion_reproducir).pack(fill=tk.X, pady=2)
        ttk.Button(panel_detalles, text="✎ Editar metadatos (Ctrl+E)", command=self.accion_editar_metadatos).pack(fill=tk.X, pady=2)
        ttk.Button(panel_detalles, text="⇄ Renombrar / Mover (Ctrl+R)", command=self.accion_reorganizar_archivos).pack(fill=tk.X, pady=2)

        # 3. Barra de estado inferior
        self.var_estado = tk.StringVar()
        ttk.Label(self.root, textvariable=self.var_estado, relief=tk.SUNKEN, anchor=tk.W, padding=(8, 4)).pack(fill=tk.X, side=tk.BOTTOM)

    def _registrar_atajos_teclado(self):
        """RNF-07: Accesibilidad completa mediante atajos de teclado."""
        self.root.bind("<Control-o>", lambda _: self.accion_agregar_carpeta())
        self.root.bind("<Control-f>", lambda _: self.entry_busqueda.focus_set())
        self.root.bind("<Control-e>", lambda _: self.accion_editar_metadatos())
        self.root.bind("<Control-r>", lambda _: self.accion_reorganizar_archivos())
        self.root.bind("<Control-z>", lambda _: self.accion_revertir_ultima_operacion())
        self.root.bind("<F5>", lambda _: self.accion_actualizar_indice())
        self.tabla.bind("<Return>", lambda _: self.accion_reproducir())

    def _actualizar_opciones_filtros(self):
        carpetas = ["Todas"] + self.db.obtener_carpetas()
        self.combo_carpeta["values"] = carpetas
        if self.combo_carpeta.get() not in carpetas:
            self.combo_carpeta.set("Todas")

        for combo, col in [(self.combo_genero, "genero"), (self.combo_anio, "anio"), (self.combo_formato, "formato")]:
            valores = ["Todos"] + self.db.obtener_valores_unicos(col)
            combo["values"] = valores
            if combo.get() not in valores:
                combo.set("Todos")

    def accion_limpiar_filtros(self):
        self.var_busqueda.set("")
        self.combo_carpeta.set("Todas")
        self.combo_genero.set("Todos")
        self.combo_anio.set("Todos")
        self.combo_formato.set("Todos")
        self.combo_duracion.set("Todas")
        self._cargar_tabla()

    def accion_agregar_carpeta(self):
        carpeta = filedialog.askdirectory(title="Selecciona una carpeta con música local")
        if not carpeta:
            return
        carpeta_abs = os.path.abspath(carpeta)
        archivos = escanear_carpeta(carpeta_abs)
        if not archivos:
            messagebox.showwarning("Sin audio compatible", "No se encontraron archivos MP3, FLAC, WAV, M4A u OGG.")
            return

        self.db.registrar_carpeta(carpeta_abs)
        for ruta in archivos:
            self.db.guardar_cancion(leer_metadatos(ruta))

        self._actualizar_opciones_filtros()
        self._cargar_tabla()
        messagebox.showinfo("Escaneo completado", f"Se indexaron {len(archivos)} archivos.")

    def accion_actualizar_indice(self):
        nuevos, eliminados = self.db.actualizar_indice_incremental()
        self._actualizar_opciones_filtros()
        self._cargar_tabla()
        messagebox.showinfo(
            "Índice actualizado",
            f"Actualización incremental completada:\n• Nuevos: {nuevos}\n• Eliminados: {eliminados}"
        )

    def _obtener_ids_seleccionados(self) -> list[int]:
        ids = []
        for item in self.tabla.selection():
            valores = self.tabla.item(item, "values")
            if valores:
                ids.append(int(valores[0]))
        return ids

    def _al_seleccionar_fila(self, _event=None):
        ids = self._obtener_ids_seleccionados()
        self.texto_detalles.configure(state=tk.NORMAL)
        self.texto_detalles.delete("1.0", tk.END)

        if len(ids) == 1:
            c = self.db.obtener_cancion_por_id(ids[0])
            if c:
                info = (
                    f"Título: {c['titulo']}\n"
                    f"Artista: {c['artista']}\n"
                    f"Álbum: {c['album']}\n"
                    f"Año: {c['anio']}\n"
                    f"Género: {c['genero']}\n"
                    f"Duración: {c['duracion_texto']}\n"
                    f"Formato: {c['formato']}\n"
                    f"Tamaño: {formatear_tamano(c['tamano_bytes'])}\n\n"
                    f"Ruta original:\n{c['ruta']}"
                )
                self.texto_detalles.insert(tk.END, info)
        elif len(ids) > 1:
            self.texto_detalles.insert(tk.END, f"{len(ids)} archivos seleccionados para edición o reorganización masiva.")
        else:
            self.texto_detalles.insert(tk.END, "Selecciona un archivo para ver sus detalles.")

        self.texto_detalles.configure(state=tk.DISABLED)

    def accion_reproducir(self):
        ids = self._obtener_ids_seleccionados()
        if not ids:
            messagebox.showinfo("Reproductor", "Selecciona una canción de la lista para reproducir.")
            return
        cancion = self.db.obtener_cancion_por_id(ids[0])
        if cancion:
            try:
                reproducir_archivo_local(cancion["ruta"])
            except Exception as e:
                messagebox.showerror("Error al reproducir", str(e))

    def accion_revisar_duplicados(self):
        todas = self.db.buscar_canciones()
        grupos = detectar_duplicados(todas)
        if not grupos:
            messagebox.showinfo("Detector de duplicados", "No se encontraron archivos duplicados.")
            return

        ventana_dup = tk.Toplevel(self.root)
        ventana_dup.title(f"Posibles duplicados encontrados ({len(grupos)} grupos)")
        ventana_dup.geometry("820x420")

        cols = ("id", "grupo", "titulo", "artista", "formato", "tamano", "ruta")
        tree_dup = ttk.Treeview(ventana_dup, columns=cols, show="headings")
        for col, txt, w in [
            ("id", "ID", 45), ("grupo", "Grupo", 60), ("titulo", "Título", 150),
            ("artista", "Artista", 120), ("formato", "Formato", 65),
            ("tamano", "Tamaño", 80), ("ruta", "Ruta completa", 270)
        ]:
            tree_dup.heading(col, text=txt)
            tree_dup.column(col, width=w)
        tree_dup.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        for idx, grupo in enumerate(grupos, start=1):
            for c in grupo:
                tree_dup.insert("", tk.END, values=(
                    c["id"], f"#{idx}", c["titulo"], c["artista"],
                    c["formato"], formatear_tamano(c["tamano_bytes"]), c["ruta"]
                ))

        def eliminar_seleccionado(borrar_disco: bool):
            sel = tree_dup.selection()
            if not sel:
                return
            vals = tree_dup.item(sel[0], "values")
            cid, ruta = int(vals[0]), vals[6]
            msg = f"¿Confirmas eliminar el archivo del disco?\n\n{ruta}" if borrar_disco else f"¿Quitar del índice?\n\n{ruta}"
            if not messagebox.askyesno("Confirmar", msg, parent=ventana_dup):
                return
            if borrar_disco and os.path.exists(ruta):
                os.remove(ruta)
            self.db.eliminar_registro_por_id(cid)
            tree_dup.delete(sel[0])
            self._cargar_tabla()

        marco_btn = ttk.Frame(ventana_dup, padding=8)
        marco_btn.pack(fill=tk.X)
        ttk.Button(marco_btn, text="Quitar del índice", command=lambda: eliminar_seleccionado(False)).pack(side=tk.LEFT, padx=4)
        ttk.Button(marco_btn, text="Eliminar del disco", command=lambda: eliminar_seleccionado(True)).pack(side=tk.LEFT, padx=4)
        ttk.Button(marco_btn, text="Cerrar", command=ventana_dup.destroy).pack(side=tk.RIGHT, padx=4)

    # --------------------------------------------------------------------------
    # M5: Diálogo de edición individual y masiva de metadatos
    # --------------------------------------------------------------------------
    def accion_editar_metadatos(self):
        ids = self._obtener_ids_seleccionados()
        if not ids:
            messagebox.showinfo("Editar metadatos", "Selecciona uno o varios archivos en la tabla.")
            return

        canciones = [self.db.obtener_cancion_por_id(cid) for cid in ids]
        canciones = [c for c in canciones if c is not None]
        es_lote = len(canciones) > 1

        dialogo = tk.Toplevel(self.root)
        dialogo.title(f"Editar metadatos ({len(canciones)} archivo{'s' if es_lote else ''})")
        dialogo.geometry("460x320")
        dialogo.transient(self.root)
        dialogo.grab_set()

        marco = ttk.Frame(dialogo, padding=14)
        marco.pack(fill=tk.BOTH, expand=True)

        if es_lote:
            ttk.Label(
                marco,
                text="Edición en lote: deja en blanco los campos que NO desees modificar.",
                foreground="#555555"
            ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 10))

        campos_vars = {}
        etiquetas_ui = [
            ("titulo", "Título:"),
            ("artista", "Artista:"),
            ("album", "Álbum:"),
            ("anio", "Año:"),
            ("genero", "Género:"),
        ]

        for idx, (clave, texto) in enumerate(etiquetas_ui, start=1):
            ttk.Label(marco, text=texto).grid(row=idx, column=0, sticky=tk.W, pady=5)
            var = tk.StringVar()
            if not es_lote:
                val_actual = canciones[0][clave]
                var.set("" if val_actual == "Incompleto" else val_actual)
            ttk.Entry(marco, textvariable=var, width=40).grid(row=idx, column=1, sticky=tk.EW, pady=5, padx=(8, 0))
            campos_vars[clave] = var

        marco.columnconfigure(1, weight=1)

        def guardar_cambios():
            if not messagebox.askyesno(
                "Confirmar modificación",
                f"¿Confirmas guardar los nuevos metadatos en {len(canciones)} archivo(s)?",
                parent=dialogo
            ):
                return

            historial = []
            errores = []

            for c in canciones:
                nuevos_datos = {}
                for clave in ["titulo", "artista", "album", "anio", "genero"]:
                    ingresado = campos_vars[clave].get().strip()
                    if es_lote:
                        nuevos_datos[clave] = ingresado if ingresado else c[clave]
                    else:
                        nuevos_datos[clave] = ingresado if ingresado else "Incompleto"

                try:
                    escribir_metadatos_seguro(c["ruta"], nuevos_datos)
                    historial.append({
                        "ruta": c["ruta"],
                        "antes": {
                            "titulo": c["titulo"],
                            "artista": c["artista"],
                            "album": c["album"],
                            "anio": c["anio"],
                            "genero": c["genero"],
                        }
                    })
                    self.db.guardar_cancion(leer_metadatos(c["ruta"]))
                except Exception as exc:
                    errores.append(f"{c['nombre_archivo']}: {exc}")

            if historial:
                self.db.registrar_operacion_bitacora("EDITAR_METADATOS", historial)

            self._actualizar_opciones_filtros()
            self._cargar_tabla()
            self._al_seleccionar_fila()
            dialogo.destroy()

            if errores:
                messagebox.showerror("Completado con errores", "\n".join(errores[:5]))
            else:
                messagebox.showinfo("Metadatos actualizados", f"Se actualizaron {len(historial)} archivo(s) correctamente.")

        botones = ttk.Frame(marco)
        botones.grid(row=7, column=0, columnspan=2, pady=(16, 0), sticky=tk.E)
        ttk.Button(botones, text="Cancelar", command=dialogo.destroy).pack(side=tk.LEFT, padx=5)
        ttk.Button(botones, text="Aplicar cambios", command=guardar_cambios).pack(side=tk.LEFT)

    # --------------------------------------------------------------------------
    # M6: Diálogo de vista previa de reorganización y renombrado
    # --------------------------------------------------------------------------
    def accion_reorganizar_archivos(self):
        ids = self._obtener_ids_seleccionados()
        if not ids:
            messagebox.showinfo("Reorganizar archivos", "Selecciona uno o varios archivos en la tabla.")
            return

        canciones = [self.db.obtener_cancion_por_id(cid) for cid in ids]
        canciones = [c for c in canciones if c is not None]

        dialogo = tk.Toplevel(self.root)
        dialogo.title("Vista previa de reorganización de archivos")
        dialogo.geometry("920x520")
        dialogo.transient(self.root)
        dialogo.grab_set()

        sup = ttk.Frame(dialogo, padding=10)
        sup.pack(fill=tk.X)

        ttk.Label(sup, text="Plantilla de carpetas y nombre:").grid(row=0, column=0, sticky=tk.W)
        var_plantilla = tk.StringVar(value="{artista}/{album}/{artista} - {titulo}")
        combo_plantilla = ttk.Combobox(
            sup,
            textvariable=var_plantilla,
            width=45,
            values=[
                "{artista}/{album}/{artista} - {titulo}",
                "{genero}/{artista}/{titulo}",
                "{artista} - {titulo}",
                "{anio} - {album}/{titulo}",
            ]
        )
        combo_plantilla.grid(row=0, column=1, sticky=tk.W, padx=6)

        ttk.Label(sup, text="Carpeta destino:").grid(row=1, column=0, sticky=tk.W, pady=(6, 0))
        carpeta_inicial = self.db.obtener_carpetas()[0] if self.db.obtener_carpetas() else os.path.dirname(canciones[0]["ruta"])
        var_destino = tk.StringVar(value=carpeta_inicial)
        ttk.Entry(sup, textvariable=var_destino, width=55).grid(row=1, column=1, sticky=tk.W, padx=6, pady=(6, 0))

        def elegir_destino():
            d = filedialog.askdirectory(parent=dialogo, title="Selecciona carpeta base de destino")
            if d:
                var_destino.set(os.path.abspath(d))
                refrescar_vista_previa()

        ttk.Button(sup, text="Examinar...", command=elegir_destino).grid(row=1, column=2, padx=4, pady=(6, 0))

        ttk.Label(sup, text="Si hay conflicto de nombre:").grid(row=2, column=0, sticky=tk.W, pady=(6, 0))
        var_conflicto = tk.StringVar(value="Omitir archivo en conflicto")
        ttk.Combobox(
            sup,
            textvariable=var_conflicto,
            state="readonly",
            width=32,
            values=["Omitir archivo en conflicto", "Conservar ambos (agregar sufijo)"]
        ).grid(row=2, column=1, sticky=tk.W, padx=6, pady=(6, 0))

        # Tabla de vista previa Antes -> Después
        cols = ("actual", "nuevo", "estado")
        tree_prev = ttk.Treeview(dialogo, columns=cols, show="headings")
        tree_prev.heading("actual", text="Ubicación y nombre actual")
        tree_prev.heading("nuevo", text="Nueva ubicación y nombre")
        tree_prev.heading("estado", text="Estado")
        tree_prev.column("actual", width=380)
        tree_prev.column("nuevo", width=390)
        tree_prev.column("estado", width=110, anchor=tk.CENTER)
        tree_prev.tag_configure("conflicto", background="#FDECEA", foreground="#991B1B")
        tree_prev.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

        var_resumen = tk.StringVar()
        ttk.Label(dialogo, textvariable=var_resumen, padding=(10, 2)).pack(anchor=tk.W)

        plan_actual = []

        def refrescar_vista_previa(*_):
            nonlocal plan_actual
            for item in tree_prev.get_children():
                tree_prev.delete(item)
            plan_actual = construir_plan_reorganizacion(canciones, var_destino.get(), var_plantilla.get())
            conflictos = 0
            for p in plan_actual:
                if p["conflicto"]:
                    conflictos += 1
                    est = "Conflicto"
                    tags = ("conflicto",)
                elif p["ruta_actual"] == p["ruta_nueva"]:
                    est = "Sin cambios"
                    tags = ()
                else:
                    est = "Listo"
                    tags = ()
                tree_prev.insert("", tk.END, values=(p["ruta_actual"], p["ruta_nueva"], est), tags=tags)

            var_resumen.set(
                f"Archivos evaluados: {len(plan_actual)} | Conflictos detectados: {conflictos} | "
                "Ningún archivo se modificará hasta confirmar."
            )

        combo_plantilla.bind("<<ComboboxSelected>>", refrescar_vista_previa)
        var_plantilla.trace_add("write", refrescar_vista_previa)
        refrescar_vista_previa()

        def ejecutar_reorganizacion():
            if not messagebox.askyesno(
                "Confirmar reorganización",
                "¿Confirmas mover y renombrar los archivos según la vista previa?",
                parent=dialogo
            ):
                return

            conservar_ambos = var_conflicto.get().startswith("Conservar")
            historial = []
            errores = []

            for p in plan_actual:
                origen = p["ruta_actual"]
                destino = p["ruta_nueva"]
                if origen == destino:
                    continue

                if p["conflicto"] or os.path.exists(destino):
                    if not conservar_ambos:
                        continue
                    base, ext = os.path.splitext(destino)
                    contador = 1
                    while os.path.exists(f"{base}_{contador}{ext}"):
                        contador += 1
                    destino = f"{base}_{contador}{ext}"

                try:
                    mover_archivo_seguro(origen, destino)
                    self.db.actualizar_ruta_cancion(p["id"], destino)
                    historial.append({
                        "id": p["id"],
                        "ruta_anterior": origen,
                        "ruta_nueva": destino
                    })
                except Exception as exc:
                    errores.append(f"{os.path.basename(origen)}: {exc}")

            if historial:
                self.db.registrar_carpeta(os.path.abspath(var_destino.get()))
                self.db.registrar_operacion_bitacora("REORGANIZAR", historial)

            self._actualizar_opciones_filtros()
            self._cargar_tabla()
            self._al_seleccionar_fila()
            dialogo.destroy()

            if errores:
                messagebox.showerror("Completado con errores", "\n".join(errores[:5]))
            else:
                messagebox.showinfo("Reorganización completada", f"Se reorganizaron {len(historial)} archivo(s) correctamente.")

        pie = ttk.Frame(dialogo, padding=10)
        pie.pack(fill=tk.X)
        ttk.Button(pie, text="Cancelar", command=dialogo.destroy).pack(side=tk.RIGHT, padx=4)
        ttk.Button(pie, text="Aplicar cambios", command=ejecutar_reorganizacion).pack(side=tk.RIGHT, padx=4)

    # --------------------------------------------------------------------------
    # M9: Reversión de la última operación registrada en bitácora
    # --------------------------------------------------------------------------
    def accion_revertir_ultima_operacion(self):
        ultima = self.db.obtener_ultima_operacion_reversible()
        if not ultima:
            messagebox.showinfo("Revertir operación", "No hay operaciones pendientes por revertir en la bitácora.")
            return

        tipo = ultima["operacion"]
        detalles = json.loads(ultima["detalles_json"])
        if not messagebox.askyesno(
            "Confirmar reversión",
            f"Se revertirá la última operación ({tipo}) del {ultima['fecha']} sobre {len(detalles)} archivo(s).\n¿Deseas continuar?"
        ):
            return

        revertidos = 0
        if tipo == "EDITAR_METADATOS":
            for item in detalles:
                if os.path.exists(item["ruta"]):
                    escribir_metadatos_seguro(item["ruta"], item["antes"])
                    self.db.guardar_cancion(leer_metadatos(item["ruta"]))
                    revertidos += 1
        elif tipo == "REORGANIZAR":
            for item in reversed(detalles):
                if os.path.exists(item["ruta_nueva"]):
                    mover_archivo_seguro(item["ruta_nueva"], item["ruta_anterior"])
                    self.db.actualizar_ruta_cancion(item["id"], item["ruta_anterior"])
                    revertidos += 1

        self.db.marcar_operacion_revertida(ultima["id"])
        self._actualizar_opciones_filtros()
        self._cargar_tabla()
        self._al_seleccionar_fila()
        messagebox.showinfo("Operación revertida", f"Se restauró el estado anterior de {revertidos} archivo(s).")

    def _cargar_tabla(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        canciones = self.db.buscar_canciones(
            texto=self.var_busqueda.get(),
            genero=self.combo_genero.get() or "Todos",
            anio=self.combo_anio.get() or "Todos",
            formato=self.combo_formato.get() or "Todos",
            duracion=self.combo_duracion.get() or "Todas",
            carpeta=self.combo_carpeta.get() or "Todas",
        )

        for c in canciones:
            estado = "Incompleto" if c["incompleto"] else "Completo"
            tags = ("incompleto",) if c["incompleto"] else ()
            self.tabla.insert(
                "", tk.END,
                values=(
                    c["id"], c["titulo"], c["artista"], c["album"],
                    c["anio"], c["genero"], c["duracion_texto"], c["formato"], estado
                ),
                tags=tags
            )

        stats = self.db.obtener_estadisticas()
        hay_reversion = self.db.obtener_ultima_operacion_reversible() is not None
        self.btn_revertir.configure(state=tk.NORMAL if hay_reversion else tk.DISABLED)

        self.var_estado.set(
            f"Mostrando: {len(canciones)} de {stats['total']} archivos   |   "
            f"Con metadatos incompletos: {stats['incompletos']}   |   "
            f"Última actualización: {stats['ultima_actualizacion']}"
        )


if __name__ == "__main__":
    ventana = tk.Tk()
    app = VentanaGestorMusica(ventana)
    ventana.mainloop()