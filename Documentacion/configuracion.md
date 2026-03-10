# **Documento de Diseño: El Gestor de Configuración (`Configuracion`)**

## 1. Rol Principal y Filosofía de Diseño

La clase `Configuracion` es el **punto de entrada centralizado para todos los parámetros externos** que controlan el comportamiento de la aplicación. Su única responsabilidad es leer las variables de entorno de los archivos `.env` y almacenarlas como atributos de fácil acceso para el resto de los componentes.

La filosofía detrás de este componente es la **separación estricta entre el código y la configuración**. Gracias a esta clase, la lógica de la aplicación no necesita saber de dónde provienen los parámetros (un archivo, el sistema operativo, etc.). Esto permite que el sistema sea más flexible, seguro (al aislar los secretos en `secrets.env`) y fácil de mantener, ya que los ajustes se pueden realizar sin modificar el código fuente.

---

## 2. Lógica de la Clase

Toda la lógica de este componente reside en su método constructor, `__init__`. Cuando el Orquestador crea una instancia de `Configuracion`, este objeto lee inmediatamente los archivos `config.env` y `secrets.env` y carga sus valores en los atributos de la instancia.

### Fragmento de Código:
```python
class Configuracion:
    """Carga y gestiona la configuración desde variables de entorno."""
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash-latest")
        self.archivo_principal = os.getenv("ARCHIVO_PRINCIPAL", "main.tex")
        self.compilador = os.getenv("LATEX_COMPILER", "pdflatex")
        self.max_iteraciones = int(os.getenv("MAX_ITERACIONES", "5"))
        self.max_log_size = int(os.getenv("MAX_LOG_SIZE", "3000"))
```

---

## 3. Descripción Detallada de Parámetros

A continuación se detallan todas las variables de entorno que el sistema reconoce.

### 3.1. Archivo: `secrets.env` (Credenciales y Secretos)

* **`GEMINI_API_KEY`**
    * **Descripción:** La clave de API personal para autenticarse con los servicios de IA de Google. Es el único secreto requerido.
    * **Tipo:** `string`
    * **Valor por Defecto:** Ninguno. El programa fallará si no se proporciona.

### 3.2. Archivo: `config.env` (Parámetros de Comportamiento)

* **`ARCHIVO_PRINCIPAL`**
    * **Descripción:** La ruta relativa desde la raíz del proyecto hasta el archivo `.tex` principal que se desea depurar. Debe incluir la carpeta del proyecto.
    * **Tipo:** `string`
    * **Ejemplo:** `proyecto_latex/documento.tex`
    * **Valor por Defecto:** `main.tex`

* **`GEMINI_MODEL`**
    * **Descripción:** El identificador del modelo específico de Gemini que se utilizará para las consultas.
    * **Tipo:** `string`
    * **Valor por Defecto:** `gemini-1.5-flash-latest`

* **`LATEX_COMPILER`**
    * **Descripción:** El nombre del comando del compilador de LaTeX que se ejecutará. Debe estar disponible en el PATH del sistema.
    * **Tipo:** `string`
    * **Valor por Defecto:** `pdflatex`

* **`MAX_ITERACIONES`**
    * **Descripción:** El número máximo de ciclos de depuración (y por tanto, de llamadas a la IA) que el orquestador ejecutará antes de detenerse automáticamente.
    * **Tipo:** `int`
    * **Valor por Defecto:** `5`

* **`MAX_LOG_SIZE`**
    * **Descripción:** El tamaño máximo en caracteres que tendrán los archivos de log (`.log`) antes de ser truncados para enviarlos a la IA. Se conservan los caracteres finales, que suelen contener los errores más recientes.
    * **Tipo:** `int`
    * **Valor por Defecto:** `3000`