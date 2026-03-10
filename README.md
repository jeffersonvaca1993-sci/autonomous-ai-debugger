
# Depurador LaTeX Autónomo con IA




Una herramienta de línea de comandos que utiliza Modelos de Lenguaje Grandes (LLM) para analizar, diagnosticar y corregir errores en proyectos LaTeX de forma iterativa y automática.
> [!IMPORTANT]
> ⚠️ **Estado del Proyecto: Prueba de Concepto (PoC) / Architecture Sandbox**
> Este repositorio no está diseñado como un producto final (Drop-in replacement) para producción inmediata. Funciona como un Laboratorio de Arquitectura donde se diseñaron y validaron paradigmas de ingeniería para sistemas de IA compuestos (Compound AI Systems).

## Características Principales

* **Corrección Autónoma:** Identifica y aplica correcciones a errores comunes de LaTeX.
* **Lógica Resiliente:** Incluye una estrategia de "Rollback y Reintento" para recuperarse de correcciones fallidas.
* **Configurable:** Permite ajustar parámetros clave como el modelo de IA, el número de iteraciones y más.
* **Reportes Detallados:** Genera logs y reportes en Markdown de todas las acciones realizadas para una total transparencia y trazabilidad.
* **Seguro:** Opera en un workspace temporal para nunca modificar tus archivos originales.

---

## Guía de Inicio Rápido

Sigue estos 3 sencillos pasos para empezar a depurar tu proyecto.

### Paso 1: Coloca tu Proyecto

Mueve **todos** los archivos de tu proyecto LaTeX (archivos `.tex`, imágenes, etc.) a la carpeta `proyecto_latex/`.

/Depurador_LaTeX_IA/
│
└─── 📂 proyecto_latex/
├── 📄 tu_documento_principal.tex
├── 📄 capitulo1.tex
└── 🖼️ imagen.png


### Paso 2: Configura la Ejecución

Necesitas configurar dos archivos en la raíz del proyecto:

1.  **`secrets.toml`**:
    * Abre este archivo y añade tu clave de API en la sección correspondiente.
    * Ejemplo: `clave = "sk-..."`

2.  **`config.toml`**:
    * Abre este archivo. La única línea que **debes** modificar es `archivo_principal`.
    * Asegúrate de que apunte al nombre de tu archivo `.tex` principal dentro de la carpeta `proyecto_latex`.

    ```toml
    # Ejemplo de configuración en config.toml
    [parametros_globales]
    archivo_principal = "tu_documento_principal.tex" 
    # ... resto de la configuración ...
    ```

### Paso 3: Ejecuta el Lanzador

Haz doble clic en el archivo `run.bat` (para Windows) o, si estás en macOS/Linux, abre una terminal y ejecuta:

```sh
python lanzador.py
El programa se encargará de verificar las dependencias y comenzará el proceso de depuración.

¿Dónde Encuentro los Resultados?
Una vez que el proceso finalice, encontrarás dos carpetas nuevas en el directorio raíz:

📁 resultados_depuracion/: Aquí encontrarás una copia limpia de tu proyecto LaTeX ya corregido y listo para usar, incluyendo el PDF final si la compilación fue exitosa. Este es tu producto final.

📁 logs_y_reportes/: Esta carpeta contiene todos los artefactos de la ejecución para que puedas revisar el proceso. Es ideal para la depuración y para entender qué cambios se realizaron.

depurador_autonomo.log: El log detallado de cada paso.
ia_interactions.log: Los prompts y respuestas exactas de la IA.
reporte_correcciones.md: Un resumen en formato legible de todos los cambios de código aplicados.