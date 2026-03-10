```markdown
# **Documento de Diseño: El Compilador (`CompiladorLatex`)**

## 1. Rol Principal y Filosofía de Diseño

La clase `CompiladorLatex` actúa como un **"wrapper" o encapsulador** del proceso de compilación de LaTeX. Su única y exclusiva responsabilidad es tomar los datos de un proyecto y ejecutar el compilador de línea de comandos (`pdflatex` por defecto) de una manera controlada y predecible.

La filosofía detrás de este componente es la **abstracción de procesos externos**. El resto de la aplicación no necesita conocer los detalles, argumentos o posibles errores de ejecutar un subproceso del sistema operativo. Simplemente le pide al `CompiladorLatex` que compile y espera recibir el contenido de un archivo de log a cambio. Esto cumple con el **Principio de Responsabilidad Única** y mantiene el código limpio y desacoplado.

---

## 2. Lógica de la Clase

La funcionalidad se divide en dos partes principales: la inicialización, donde se prepara para la compilación, y la ejecución, donde realiza la compilación.

### 2.1. Inicialización (El "Qué" y "Dónde")

El constructor `__init__` se encarga de recopilar y almacenar toda la información necesaria para una futura compilación. No ejecuta ningún proceso, solo configura el estado del objeto.

#### En Palabras:
Al ser instanciado, el objeto `CompiladorLatex` recibe tres datos esenciales:
1.  La ruta al directorio donde debe ejecutarse la compilación (nuestro `depurador_workspace`).
2.  El nombre del archivo `.tex` principal a compilar.
3.  El nombre del comando del compilador a utilizar (ej. `pdflatex`).

Además, extrae y guarda el nombre base del archivo principal (sin la extensión `.tex`) para poder predecir el nombre del archivo de log resultante (ej. `main.log`).

#### Fragmento de Código:
```python
def __init__(self, directorio_compilacion: str, archivo_principal: str, compilador: str):
    self.directorio_compilacion = directorio_compilacion
    self.archivo_principal = archivo_principal
    self.compilador_cmd = compilador
    self.nombre_base = Path(self.archivo_principal).stem
```

#### Atributos:
* `directorio_compilacion`: La ruta al `depurador_workspace`.
* `archivo_principal`: El nombre del archivo a pasar al comando, ej: `ErroresPrueba.tex`.
* `compilador_cmd`: El comando a ejecutar, ej: `pdflatex`.
* `nombre_base`: El nombre del archivo sin extensión, ej: `ErroresPrueba`.

### 2.2. El Proceso de Compilación (La "Acción")

El método `compilar()` es el corazón de la clase y el único que ejecuta un proceso externo.

#### Lógica Esquemática:
1.  **Predecir el Log:** Construye la ruta completa donde debería aparecer el archivo `.log` después de la compilación.
2.  **Ejecutar Subproceso:** Llama a `subprocess.run()` para ejecutar el comando del compilador.
3.  **Argumentos Clave:** Pasa argumentos cruciales al comando para asegurar una ejecución autónoma:
    * `-interaction=nonstopmode`: Evita que el compilador se detenga y pida intervención manual si encuentra un error. Esto es fundamental para que el proceso no se quede "colgado".
    * `-file-line-error`: Obliga a que los mensajes de error sigan un formato estándar (`archivo:línea:error`), lo que facilita un futuro análisis automático.
    * `cwd=self.directorio_compilacion`: **El argumento más importante.** Asegura que el comando se ejecute *dentro* del workspace temporal, protegiendo el sistema de archivos del usuario y garantizando que las rutas relativas del proyecto LaTeX funcionen.
4.  **Capturar Resultado:** Una vez que el subproceso termina (ya sea por éxito, error o timeout), el método intenta leer el archivo `.log`.
5.  **Devolver Salida:** Devuelve el contenido del log como un string.

#### Fragmento de Código:
```python
def compilar(self) -> str:
    log_path = Path(self.directorio_compilacion) / f"{self.nombre_base}.log"
    try:
        subprocess.run([self.compilador_cmd, '-interaction=nonstopmode', '-file-line-error', self.archivo_principal],
                       cwd=self.directorio_compilacion, capture_output=True, text=True, encoding='utf-8', errors='ignore', timeout=60)
        return log_path.read_text(encoding='utf-8', errors='ignore') if log_path.exists() else ""
    except subprocess.TimeoutExpired:
        return "Error: Timeout de compilación."
    except Exception as e:
        return f"Error de compilación: {e}"
```

#### Manejo de Errores:
La lógica está encapsulada en un bloque `try...except` para ser robusta ante fallos:
* **`subprocess.TimeoutExpired`**: Si la compilación se atasca (ej. un bucle infinito en LaTeX), el `timeout` de 60 segundos cancela el proceso y el método devuelve un mensaje de error claro.
* **`Exception as e`**: Captura cualquier otro error relacionado con la ejecución del subproceso (ej. el comando `pdflatex` no existe en el `PATH` del sistema).
* **Log Inexistente**: Si el proceso falla tan tempranamente que no llega a crear un archivo `.log`, la expresión `log_path.read_text(...) if log_path.exists() else ""` maneja esto de forma segura, devolviendo un string vacío en lugar de lanzar una excepción `FileNotFoundError`.
```