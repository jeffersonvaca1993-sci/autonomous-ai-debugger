# **Plan de Trabajo: Modularización **

**Objetivo:** Refactorizar el script monolítico `depurador_latex_ia.py` en la arquitectura de archivos modular definida en el `PlanMaestro.md`, con el fin de mejorar la mantenibilidad, legibilidad y escalabilidad del proyecto.

**Metodología:** Procederemos en un orden lógico, creando primero los módulos más fundamentales y con menos dependencias. Para cada paso, se moverá el código relevante desde el script monolítico al nuevo archivo y se añadirán las importaciones necesarias.

---

### **Paso 1: Establecer los Contratos (`protocolos.py`)**

Este es el archivo más importante porque define la "API interna" de nuestra aplicación. Casi todos los demás módulos dependerán de él, por lo que debe ser el primero en crearse.

* **Acción:** Crear un nuevo archivo llamado `protocolos.py`.
* **Contenido a Mover (desde `depurador_latex_ia.py`):**
    * Todas las definiciones de `TypedDict`: `Archivo`, `ConjuntoDeArchivos`, `ContextoEstrategia`, `Accion`, `Plan`.
    * Todas las definiciones de `Literal`: `TipoDeAccion`, `TipoDeEvaluacion`.
    * La definición de la excepción personalizada: `DependenciasFaltantesError`.
* **Justificación:** Este módulo no tendrá dependencias externas (excepto `typing`), y servirá como el contrato fundamental que todos los demás componentes deben respetar.

Plan de Acción Propuesto
En resumen, mi opinión es que debemos adoptar tu propuesta sin dudarlo. El plan para hacerlo sería:

Diseñar un nuevo archivo lanzador.py que se convertirá en el punto de entrada principal para el usuario.
Definir las responsabilidades de lanzador.py:
Contendrá funciones para cada paso de la preparación: verificar_python(), verificar_dependencias(), verificar_configuracion(), etc.
Si todas las comprobaciones son exitosas, importará la clase DepuradorAutonomo desde nuestro script principal (main.py en el futuro) y comenzará la ejecución.
Simplificar run.bat para que su única tarea sea ejecutar python lanzador.py.
Este es el camino correcto hacia una aplicación más profesional, portable y preparada para el futuro.

### **Paso 2: Crear el Paquete de Clientes de IA (`clientes_ia/`)**

A continuación, aislaremos toda la lógica relacionada con la comunicación con la IA en su propio paquete.

* **Acción:**
    1.  Crear una nueva carpeta llamada `clientes_ia`.
    2.  Dentro de `clientes_ia/`, crear un archivo vacío llamado `__init__.py`.
    3.  Crear el archivo `clientes_ia/cliente_base.py`.
    4.  Crear el archivo `clientes_ia/cliente_gemini.py`.
* **Contenido para `cliente_base.py`:**
    * Mover la definición de la clase base abstracta `ClienteIA`.
    * Añadir las importaciones necesarias, principalmente desde nuestro nuevo `protocolos.py` (ej. `from protocolos import Plan, ContextoEstrategia`).
* **Contenido para `cliente_gemini.py`:**
    * Mover la definición de la clase `ClienteGemini`.
    * Añadir las importaciones necesarias (ej. `from .cliente_base import ClienteIA`, `from protocolos import Plan`).

### **Paso 3: Modularizar los Componentes de Soporte**

Ahora moveremos las clases "especialistas" que tienen una responsabilidad única y bien definida.

* **Acción:**
    1.  Crear el archivo `gestor_archivos.py`.
    2.  Crear el archivo `compilador.py`.
    3.  Crear el archivo `configuracion.py` (este es el hogar lógico para la clase `Configuracion`).
* **Contenido para `gestor_archivos.py`:**
    * Mover la clase `GestorWorkspace`.
    * Añadir importaciones como `pathlib`, `shutil`, y `from protocolos import DependenciasFaltantesError`.
* **Contenido para `compilador.py`:**
    * Mover la clase `CompiladorLatex`.
    * Añadir importaciones como `pathlib` y `subprocess`.
* **Contenido para `configuracion.py`:**
    * Mover la clase `Configuracion`.
    * Añadir importaciones como `os` y `dotenv`.

### **Paso 4: Ensamblar el Orquestador (`main.py`)**

Este es el último y más importante paso, donde unimos todas las piezas.

* **Acción:** Crear el archivo `main.py`.
* **Contenido a Mover:**
    * Toda la lógica de configuración de `logging` (la moveremos aquí por ahora para que sea central).
    * La clase `DepuradorAutonomo`.
    * El bloque de ejecución principal: `if __name__ == "__main__":`.
* **Lógica de Ensamblaje:**
    * El archivo `main.py` **no contendrá** la definición de ninguna de las clases que hemos movido.
    * En su lugar, la sección superior del archivo estará dedicada a **importar** todos los módulos y clases que hemos creado:
        ```python
        # Ejemplo de importaciones en main.py
        from documentacion.protocolos import Plan, Accion, DependenciasFaltantesError
        from documentacion.configuracion import Configuracion
        from documentacion.gestor_archivos import GestorWorkspace
        from documentacion.compilador import CompiladorLatex
        from documentacion.clientes_ia.cliente_gemini import ClienteGemini
        # ... y otros módulos estándar como logging, os, etc.
        ```
* **Resultado:** El script original `depurador_latex_ia.py` quedará obsoleto y podrá ser eliminado. `main.py` se convertirá en el nuevo punto de entrada, actuando como un verdadero orquestador que utiliza los servicios de los demás módulos.

Al seguir este plan, la transición será estructurada y podremos verificar la integridad del sistema en cada paso.



### ** Estructura de Archivos Objetivo**

La estructura final, tras la modularización, será la siguiente:

/Depurador\_LaTeX\_IA/
|
|-- 📂 proyecto\_latex/
|   |-- (Aquí el usuario coloca TODO su proyecto)
|
|-- 📂 resultados\_depuracion/
|   |-- (Aquí se guardarán los resultados)
|
|-- 📜 main.py
|-- 📜 protocolos.py
|-- 📜 gestor\_archivos.py
|-- 📜 compilador.py
|-- 📂 clientes\_ia/
|   |-- \_\_init\_\_.py         (Vacío, por seguridad)
|   |-- cliente\_base.py     (Contiene la clase madre ClienteIA)
|   |-- cliente\_gemini.py
|   |-- cliente\_openai.py   (Futuro)
|
|-- 📜 run.bat
|-- 📜 config.env
|-- 📜 secrets.env
|-- 📜 .gitignore
|-- 📜 README.md
