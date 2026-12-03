# Gestor de Música Local

**Proyecto Integrador Final — Fundamentos de Computación**

- **Profesor:** Ubaldo Narváez Montoya
- **Grupo:** Primer cuatrimestre, Grupo B
- **Integrantes del equipo:**
  - Hernández Morales Fredy Alejandro
  - Inurreta Rodríguez Sayid Miguel
  - López Heredia Mariana Donaji

---

## 1. Introducción

El presente repositorio contiene el desarrollo y la documentación del proyecto integrador **Gestor de Música Local**, realizado para la asignatura *Fundamentos de Computación*. El sistema consiste en una aplicación de escritorio diseñada para organizar, consultar, corregir y reproducir archivos de audio almacenados localmente en el equipo del usuario, sin depender de conexión a internet ni de plataformas de streaming.

El desarrollo siguió las etapas del ciclo de vida del software: el análisis del problema y la definición de requerimientos (Actividad 11), el diseño arquitectónico y la planificación de actividades (Actividad 12), y la implementación colaborativa mediante control de versiones con Git y GitHub (Actividad 14).

---

## 2. Descripción de la problemática

En la actualidad, aunque existen herramientas especializadas para organizar fotografías, videos y documentos de texto, existe una falta de soluciones ligeras enfocadas en la gestión de colecciones personales de audio. Administrar carpetas con cientos o miles de canciones desde el explorador de archivos convencional resulta lento y desordenado debido a tres problemas principales:

1. **Desorganización y dificultad de búsqueda:** Los archivos suelen estar dispersos en múltiples carpetas con nombres inconsistentes, sin filtros por género, año, formato o duración.
2. **Metadatos incompletos o erróneos:** Muchos archivos descargados o respaldados carecen de etiquetas internas (título, artista, álbum, año o género), lo que dificulta su clasificación.
3. **Dependencia y volatilidad del streaming:** Las plataformas en línea pueden retirar canciones o catálogos completos sin previo aviso. Quienes descargan y conservan sus propios archivos necesitan mantener el control total sobre su copia local sin funciones innecesarias como redes sociales, algoritmos de recomendación o sincronización en la nube.

---

## 3. Objetivo del proyecto

Desarrollar una aplicación de escritorio gratuita, ligera y sin conexión a internet que permita a los usuarios escanear, indexar, buscar, editar metadatos, reorganizar y reproducir sus archivos de música local de forma rápida y segura, garantizando en todo momento la integridad de los archivos mediante vistas previas, confirmaciones explícitas y reversión de cambios.

---

## 4. Identificación de usuarios y necesidades

La solución está dirigida a usuarios que descargan, respaldan o producen sus propios archivos de audio y desean administrarlos directamente en su computadora. Se identifican dos perfiles principales:

- **Coleccionista de música digital:** Personas que conservan bibliotecas extensas acumuladas durante años en distintos formatos (`MP3`, `FLAC`, `WAV`, `M4A`, `OGG`). Necesitan detectar archivos con metadatos faltantes, eliminar duplicados y estandarizar los nombres de sus carpetas y canciones sin riesgo de perder información.
- **DJs y productores musicales:** Usuarios que trabajan con pistas, grabaciones o efectos de sonido locales y requieren localizar archivos en pocos segundos mediante filtros exactos por género, año, formato o duración, reproduciéndolos directamente desde su ruta original.

---

## 5. Requerimientos funcionales

| ID | Requerimiento | Descripción y resultado esperado |
| :--- | :--- | :--- |
| **RF-01** | Escaneo de carpetas locales | El sistema permite seleccionar una o varias carpetas del equipo y recorrerlas recursivamente para detectar archivos de audio compatibles (`MP3`, `FLAC`, `WAV`, `M4A` y `OGG`) sin modificarlos. |
| **RF-02** | Lectura de metadatos | El sistema extrae los metadatos incrustados en cada archivo (título, artista, álbum, año, género, duración y formato) y marca los campos vacíos como `Incompleto`. |
| **RF-03** | Búsqueda y filtrado | El sistema permite buscar por texto (título, artista o álbum) y filtrar por género, año, formato o duración, mostrando en pocos segundos únicamente los registros que cumplen los criterios. |
| **RF-04** | Edición de metadatos | El sistema permite modificar los metadatos de uno o varios archivos seleccionados a la vez, guardando los cambios en el archivo únicamente tras la confirmación explícita del usuario. |
| **RF-05** | Renombrado y reorganización de archivos | El sistema permite renombrar archivos y moverlos a una estructura de carpetas definida mediante una plantilla basada en metadatos, mostrando una vista previa (*antes → después*) y ejecutando cambios solo con confirmación. |
| **RF-06** | Reproducción de archivos locales | El sistema reproduce cualquier archivo del índice directamente desde su ubicación original en el equipo, sin copiarlo ni alterarlo. |
| **RF-07** | Actualización del índice | El sistema detecta archivos nuevos, eliminados o movidos en las carpetas registradas cuando el usuario lo solicita, actualizando el índice local sin volver a escanear toda la biblioteca desde cero. |
| **RF-08** | Detección de duplicados | El sistema agrupa posibles archivos duplicados comparando metadatos, nombre y tamaño para que el usuario decida cuáles conservar. |
| **RF-09** | Bitácora y reversión de cambios | El sistema registra el estado anterior de cada archivo antes de editarlo o moverlo, trabaja mediante copias temporales y permite revertir la última operación realizada. |

---

## 6. Requerimientos no funcionales

| ID | Categoría | Descripción y criterio de medición |
| :--- | :--- | :--- |
| **RNF-01** | Rendimiento en indexación | Escanear e indexar una biblioteca de audio en un máximo de 5 minutos en un equipo de gama media (validado mediante prueba cronometrada). |
| **RNF-02** | Rendimiento de búsqueda | Mostrar resultados de búsqueda y filtros en menos de 2 segundos sobre el índice local (validado con el tiempo promedio en 20 búsquedas distintas). |
| **RNF-03** | Seguridad e integridad | No modificar, mover ni eliminar ningún archivo sin confirmación explícita del usuario, ni realizar conexiones de red salientes (0 archivos alterados sin permiso y 0 conexiones externas). |
| **RNF-04** | Usabilidad | Un usuario nuevo debe poder escanear una carpeta y buscar una canción sin consultar manuales en un máximo de 3 minutos. |
| **RNF-05** | Compatibilidad | Funcionar en Windows 10 o superior y reconocer los formatos `MP3`, `FLAC`, `WAV`, `M4A` y `OGG` (probado con al menos 10 archivos por formato). |
| **RNF-06** | Fiabilidad y recuperación | Ante un cierre inesperado durante una edición o reorganización, no dejar archivos corruptos ni a medias gracias al uso de copias temporales verificadas antes de reemplazar el original. |
| **RNF-07** | Accesibilidad | Permitir el uso completo de la interfaz mediante navegación y atajos de teclado, manteniendo un contraste legible entre texto y fondo. |

---

## 7. Alcance y limitaciones

### Alcance del proyecto
El sistema es una aplicación de escritorio para Windows 10 o superior enfocada exclusivamente en la gestión local de archivos de audio (`MP3`, `FLAC`, `WAV`, `M4A` y `OGG`). Permite indexar carpetas locales, visualizar y editar metadatos de forma individual o masiva, buscar y filtrar la colección, detectar duplicados, reorganizar archivos mediante plantillas con vista previa, reproducir pistas desde su ubicación original y revertir la última operación. Funciona 100 % sin conexión a internet y carece de funciones sociales, recomendaciones o servicios en la nube.

### Delimitación de la solución
La solución abarca la localización, clasificación, corrección de etiquetas y organización segura de archivos de audio ya existentes en el equipo del usuario. No pretende sustituir a un reproductor multimedia avanzado con ecualización ni operar como plataforma de descarga o streaming.

### Limitaciones
- **Técnicas:** Al operar sin conexión a internet, el sistema no autocompleta metadatos desde bases de datos en línea; depende de la información incrustada en los archivos. La detección de duplicados se basa en metadatos y tamaño de archivo, por lo que copias con distinta tasa de bits o codificación pueden requerir revisión manual.
- **Económicas:** El desarrollo utiliza únicamente lenguajes, bibliotecas y herramientas gratuitas o de código abierto, sin presupuesto para licencias comerciales.
- **De tiempo:** Acotado al calendario del primer cuatrimestre, priorizando las funcionalidades centrales de escaneo, consulta, edición segura y reorganización.
- **De recursos:** Equipo de tres desarrolladores en etapa inicial de formación, con pruebas ejecutadas en equipos locales con Windows 10/11.

---

## 8. Descripción general de la solución

### 8.1 Tipo de software y arquitectura por capas
Se desarrolló una aplicación de escritorio monousuario y sin conexión, estructurada en tres capas lógicas para separar la interfaz gráfica del procesamiento y del almacenamiento:

1. **Capa de Presentación (`M10`):** Interfaz gráfica de escritorio con barra de herramientas, cuadro de búsqueda, panel lateral de carpetas y filtros, tabla principal de la biblioteca, panel de detalles, controles de reproducción, barra de estado y diálogos modales de edición, vista previa y duplicados.
2. **Capa de Lógica (`M1` a `M9`):** Nueve módulos independientes encargados del escaneo, lectura de etiquetas, consultas, edición segura, reorganización, reproducción, detección de duplicados y bitácora.
3. **Capa de Datos:** Base de datos local en **SQLite** (`biblioteca_musica.db`) que almacena las carpetas registradas, el índice de canciones y la bitácora de operaciones para reversión, interactuando con el sistema de archivos de Windows bajo escritura atómica con archivos temporales (`.tmp`).

### 8.2 Módulos implementados

| ID | Módulo | Función principal | Requerimientos |
| :--- | :--- | :--- | :--- |
| **M1** | Escáner de carpetas | Recorre recursivamente las carpetas seleccionadas y detecta archivos `MP3`, `FLAC`, `WAV`, `M4A` y `OGG`. | RF-01, RNF-05 |
| **M2** | Lector de metadatos | Extrae título, artista, álbum, año, género, duración y formato; marca los campos vacíos como `Incompleto`. | RF-02 |
| **M3** | Gestor del índice | Guarda el índice en SQLite y realiza actualizaciones incrementales (altas, bajas y cambios) sin reescanear toda la biblioteca. | RF-01, RF-02, RF-07 |
| **M4** | Buscador y filtros | Filtra el índice en tiempo real por texto libre, carpeta, género, año, formato y rango de duración. | RF-03, RNF-02 |
| **M5** | Editor de metadatos | Modifica etiquetas en uno o varios archivos de forma simultánea previa confirmación del usuario. | RF-04 |
| **M6** | Organizador de archivos | Construye rutas y nombres a partir de plantillas, muestra vista previa *antes → después* y resuelve conflictos antes de mover archivos. | RF-05 |
| **M7** | Reproductor de audio | Abre y reproduce el archivo seleccionado directamente desde su ruta original sin duplicarlo. | RF-06 |
| **M8** | Detector de duplicados | Agrupa canciones con metadatos o tamaño idéntico para revisión y depuración controlada. | RF-08 |
| **M9** | Bitácora y reversión | Registra el estado previo en SQLite, ejecuta cambios sobre copias temporales (`.tmp`) y permite deshacer la última operación. | RF-09, RNF-03, RNF-06 |
| **M10** | Interfaz gráfica | Integra todas las vistas, diálogos de confirmación, barra de estado y atajos de teclado. | RNF-04, RNF-07 |

### 8.3 Funcionalidades desarrolladas y estado del proyecto
- **Implementadas al 100 %:** Escaneo recursivo de carpetas, lectura de metadatos con detección de campos incompletos, indexación local en SQLite, actualización incremental del índice, búsqueda y filtros combinados, panel de detalles, reproducción local directa, detección de duplicados, edición individual y masiva de metadatos, reorganización por plantillas con vista previa y resolución de conflictos, bitácora con escritura temporal segura y reversión de la última operación, así como atajos de teclado.
- **Posibles mejoras futuras:** Extracción y previsualización visual de carátulas incrustadas en el panel lateral y reproductor integrado con barra de progreso propia dentro de la misma ventana.

---

## 9. Organización de actividades y responsabilidades

El trabajo de desarrollo y control de versiones se dividió en tres bloques funcionales equivalentes, asignados a cada integrante en su propia rama de GitHub e integrados a `main` mediante **Pull Requests**:

| Integrante | Rama en GitHub | Módulos asignados | Responsabilidades principales |
| :--- | :--- | :--- | :--- |
| **Hernández Morales Fredy Alejandro** | `feature/fredy-base-escaner` | `M1`, `M2`, `M3` (base), `M10` (base) | Arquitectura inicial del proyecto, creación del esquema SQLite, escáner de carpetas, lector de metadatos con detección de campos incompletos y ventana principal con tabla de biblioteca. |
| **Inurreta Rodríguez Sayid Miguel** | `feature/sayid-busqueda-reproduccion` | `M3` (incremental), `M4`, `M7`, `M8`, `M10` (filtros/detalles) | Buscador por texto y filtros múltiples, actualización incremental del índice, reproductor de audio local, detector de duplicados y panel de detalles del archivo. |
| **López Heredia Mariana Donaji** | `feature/mariana-edicion-bitacora` | `M5`, `M6`, `M9`, `M10` (diálogos/atajos) | Motor de escritura segura con copias temporales y bitácora de reversión, editor masivo de metadatos, organizador de archivos por plantillas con vista previa y atajos de teclado. |

---

## 10. Tecnologías utilizadas

Durante la implementación se ajustó la interfaz gráfica de PySide6 a **Tkinter** (incluido de forma nativa en Python 3) manteniendo intacta la arquitectura de 10 módulos diseñada en la Actividad 12, con el fin de garantizar portabilidad inmediata y cero conflictos de instalación en equipos con Windows 10/11:

| Componente | Tecnología / Biblioteca | Función en el proyecto |
| :--- | :--- | :--- |
| **Lenguaje de programación** | Python 3.10+ | Implementación completa de la lógica del sistema y la interfaz. |
| **Interfaz gráfica** | `tkinter` / `ttk` (Python estándar) | Ventana principal, tablas, filtros, diálogos modales y atajos de teclado. |
| **Base de datos local** | `sqlite3` (Python estándar) | Almacenamiento persistente del índice de canciones, carpetas y bitácora de reversión. |
| **Lectura y escritura de metadatos** | `mutagen` (con respaldo nativo en Python) | Lectura y escritura de etiquetas en archivos `MP3`, `FLAC`, `WAV`, `M4A` y `OGG`. |
| **Gestión de archivos y seguridad** | `os`, `shutil`, `pathlib`, `re`, `json` | Recorrido de directorios, sanitización de rutas y reemplazo atómico con copias `.tmp`. |
| **Reproducción de audio** | Sistema nativo de Windows (`os.startfile`) | Reproducción directa desde la ruta original sin alterar ni duplicar el archivo. |
| **Control de versiones** | Git y GitHub | Trabajo colaborativo mediante ramas individuales, commits incrementales y Pull Requests. |

### Ejecución del proyecto

1. Clonar el repositorio:
   ```bash
   git clone [https://github.com/USUARIO/gestor-musica-local.git](https://github.com/USUARIO/gestor-musica-local.git)
   cd gestor-musica-local
   ```
2. *(Opcional, recomendado para lectura/escritura completa de etiquetas ID3/FLAC/M4A/OGG)* Instalar `mutagen`:
   ```bash
   pip install mutagen
   ```
3. Ejecutar la aplicación:
   ```bash
   python gestor_musica.py
   ```

---

## 11. Conclusión

El desarrollo del **Gestor de Música Local** permitió aplicar de manera práctica el ciclo completo de desarrollo de software: desde el levantamiento de requerimientos y la delimitación del alcance hasta el diseño modular y la codificación colaborativa. Al centrarse exclusivamente en la gestión local sin conexión, la aplicación resuelve de forma directa la desorganización de colecciones personales de audio y protege los archivos del usuario mediante vistas previas, copias temporales y reversión de cambios. Asimismo, el uso de Git y GitHub con ramas individuales y Pull Requests facilitó la integración ordenada de las aportaciones de los tres integrantes del equipo.