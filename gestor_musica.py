"""
Gestor de Música Local - Fase 1 (Núcleo de datos, escáner e interfaz base)
Autor Fase 1: Hernández Morales Fredy Alejandro
Módulos implementados: M1 (Escáner), M2 (Lector de metadatos), M3 (Índice SQLite), M10 (UI base)
"""

import os
import wave
import sqlite3
from datetime import datetime
from pathlib import Path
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
# CAPA DE DATOS (SQLite Local) - M3
# ==============================================================================
class GestorBaseDatos:
    """Administra el almacenamiento local en SQLite sin conexión externa."""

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

    def registrar_carpeta(self, ruta_carpeta: str):
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._conectar() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO carpetas (ruta, fecha_agregado) VALUES (?, ?)",
                (ruta_carpeta, ahora)
            )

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

    def obtener_todas_canciones(self) -> list:
        with self._conectar() as conn:
            cur = conn.execute("SELECT * FROM canciones ORDER BY artista, album, titulo")
            return [dict(fila) for fila in cur.fetchall()]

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
# CAPA DE LÓGICA - M1 (Escáner) y M2 (Lector de metadatos)
# ==============================================================================
def formatear_duracion(segundos: int) -> str:
    minutos = segundos // 60
    seg = segundos % 60
    return f"{minutos:02d}:{seg:02d}"


def escanear_carpeta(ruta_carpeta: str) -> list[str]:
    """M1: Recorre recursivamente una carpeta y devuelve rutas de audio compatibles."""
    archivos_detectados = []
    for raiz, _, archivos in os.walk(ruta_carpeta):
        for nombre in archivos:
            ext = Path(nombre).suffix.lower()
            if ext in EXTENSIONES_SOPORTADAS:
                archivos_detectados.append(os.path.join(raiz, nombre))
    return archivos_detectados


def leer_metadatos(ruta_archivo: str) -> dict:
    """M2: Extrae metadatos incrustados y marca campos vacíos como 'Incompleto'."""
    path_obj = Path(ruta_archivo)
    formato = path_obj.suffix.lstrip(".").upper()
    tamano_bytes = os.path.getsize(ruta_archivo)

    titulo = ""
    artista = ""
    album = ""
    anio = ""
    genero = ""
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

    tiene_incompletos = 1 if "Incompleto" in campos.values() else 0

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
        "incompleto": tiene_incompletos,
    }


# ==============================================================================
# CAPA DE PRESENTACIÓN - M10 (Interfaz Principal Base)
# ==============================================================================
class VentanaGestorMusica:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Gestor de Música Local (Fase 1 - Escáner e Índice)")
        self.root.geometry("1080x620")
        self.db = GestorBaseDatos()

        self._construir_interfaz()
        self._cargar_tabla()

    def _construir_interfaz(self):
        # Barra de herramientas superior
        barra_herramientas = ttk.Frame(self.root, padding=8)
        barra_herramientas.pack(fill=tk.X)

        ttk.Button(
            barra_herramientas,
            text="+ Agregar carpeta",
            command=self.accion_agregar_carpeta
        ).pack(side=tk.LEFT, padx=4)

        # Botones reservados para Fases 2 y 3
        ttk.Button(barra_herramientas, text="Actualizar índice (Fase 2)", state=tk.DISABLED).pack(side=tk.LEFT, padx=4)
        ttk.Button(barra_herramientas, text="Revisar duplicados (Fase 2)", state=tk.DISABLED).pack(side=tk.LEFT, padx=4)
        ttk.Button(barra_herramientas, text="Editar metadatos (Fase 3)", state=tk.DISABLED).pack(side=tk.LEFT, padx=4)
        ttk.Button(barra_herramientas, text="Reorganizar (Fase 3)", state=tk.DISABLED).pack(side=tk.LEFT, padx=4)
        ttk.Button(barra_herramientas, text="Revertir (Fase 3)", state=tk.DISABLED).pack(side=tk.LEFT, padx=4)

        # Tabla principal de biblioteca
        marco_tabla = ttk.Frame(self.root, padding=(8, 0, 8, 8))
        marco_tabla.pack(fill=tk.BOTH, expand=True)

        columnas = ("id", "titulo", "artista", "album", "anio", "genero", "duracion", "formato", "estado")
        self.tabla = ttk.Treeview(marco_tabla, columns=columnas, show="headings", selectmode="extended")

        encabezados = {
            "id": ("ID", 45),
            "titulo": ("Título", 210),
            "artista": ("Artista", 160),
            "album": ("Álbum", 160),
            "anio": ("Año", 75),
            "genero": ("Género", 110),
            "duracion": ("Duración", 75),
            "formato": ("Formato", 75),
            "estado": ("Metadatos", 100),
        }

        for col, (texto, ancho) in encabezados.items():
            self.tabla.heading(col, text=texto)
            self.tabla.column(col, width=ancho, anchor=tk.W if col not in ("id", "anio", "duracion", "formato") else tk.CENTER)

        self.tabla.tag_configure("incompleto", background="#FFF4E5", foreground="#8A4B08")

        scroll_y = ttk.Scrollbar(marco_tabla, orient=tk.VERTICAL, command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll_y.set)

        self.tabla.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        # Barra de estado inferior
        self.var_estado = tk.StringVar()
        barra_estado = ttk.Label(self.root, textvariable=self.var_estado, relief=tk.SUNKEN, anchor=tk.W, padding=(8, 4))
        barra_estado.pack(fill=tk.X, side=tk.BOTTOM)

    def accion_agregar_carpeta(self):
        carpeta = filedialog.askdirectory(title="Selecciona una carpeta con música local")
        if not carpeta:
            return

        carpeta_abs = os.path.abspath(carpeta)
        archivos = escanear_carpeta(carpeta_abs)

        if not archivos:
            messagebox.showwarning(
                "Sin archivos compatibles",
                "No se encontraron archivos MP3, FLAC, WAV, M4A u OGG en la carpeta seleccionada."
            )
            return

        self.db.registrar_carpeta(carpeta_abs)
        for ruta in archivos:
            metadatos = leer_metadatos(ruta)
            self.db.guardar_cancion(metadatos)

        self._cargar_tabla()
        messagebox.showinfo("Escaneo completado", f"Se indexaron {len(archivos)} archivos de audio correctamente.")

    def _cargar_tabla(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        canciones = self.db.obtener_todas_canciones()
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
        nota_mutagen = "" if MUTAGEN_DISPONIBLE else " | Aviso: instala 'mutagen' para lectura completa de etiquetas"
        self.var_estado.set(
            f"Archivos indexados: {stats['total']}   |   "
            f"Con metadatos incompletos: {stats['incompletos']}   |   "
            f"Última actualización: {stats['ultima_actualizacion']}{nota_mutagen}"
        )


if __name__ == "__main__":
    ventana = tk.Tk()
    app = VentanaGestorMusica(ventana)
    ventana.mainloop()