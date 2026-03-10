
# **Documento de Diseño: El Gestor de Workspace (`GestorWorkspace`)**

## Rol Principal

La clase `GestorWorkspace` es el **especialista en el sistema de archivos** de la aplicación. Su responsabilidad fundamental es abstraer y gestionar todas las interacciones directas con los archivos del proyecto, actuando como una barrera de seguridad entre la lógica de la aplicación y los archivos originales del usuario. Su función principal es crear un entorno temporal y aislado (`workspace`) donde todas las operaciones de modificación y compilación puedan realizarse de forma segura.

---

## 1. Atributos Principales (Estado Interno)

* **`directorio_trabajo`**: Un objeto `Path` que apunta al directorio padre del proyecto del usuario (ej. `.../proyecto_latex/`). Sirve como la ruta base para resolver la ubicación de los archivos.
* **`archivo_principal_original`**: Un objeto `Path` que contiene la ruta absoluta al archivo `.tex` principal del usuario. Es el punto de partida para el análisis de dependencias.
* **`workspace_path`**: Un objeto `Path` que apunta a la carpeta temporal `depurador_workspace` que el gestor crea. Todas las operaciones se realizan dentro de este directorio.
* **`archivos_en_workspace`**: Un diccionario que es el mapa maestro del workspace. Las claves son las rutas relativas de los archivos (ej. `ErroresPrueba.tex`, `seccion1/capitulo1.tex`) y los valores son los objetos `Path` absolutos a esos archivos dentro del `workspace_path`.

---

## 2. Lógica de Inicialización (`crear_y_poblar`)

Este es el método de inicialización principal que el Orquestador llama al principio de la ejecución. Orquesta la creación del entorno de trabajo seguro en una secuencia de pasos bien definida.

### 2.1. Búsqueda Recursiva de Dependencias (`_encontrar_todos_los_tex`)

* **Algoritmo:** El proceso comienza con el `archivo_principal_original`. El método lee su contenido y busca directivas `\input{...}` o `\include{...}` usando expresiones regulares.
* **Recursividad:** Por cada dependencia encontrada, resuelve su ruta y la añade a una cola de archivos por explorar. El proceso se repite hasta que no quedan más dependencias por analizar. Un conjunto de `explorados` previene que se procesen archivos múltiples veces o se caiga en bucles de inclusión infinitos.
* **Manejo de Errores:** Si una directiva `\input` apunta a un archivo que no existe en el disco, el gestor lo detecta, lo añade a una lista de `faltantes`, y al final del análisis, si esta lista no está vacía, levanta una excepción `DependenciasFaltantesError`. Esto detiene el programa de forma controlada y notifica al usuario del problema exacto.

### 2.2. Creación del Entorno Aislado

* Para garantizar un estado limpio en cada ejecución, el método primero comprueba si existe una carpeta `depurador_workspace` de una ejecución anterior y, si es así, la elimina por completo con `shutil.rmtree`.
* Luego, crea una nueva carpeta `depurador_workspace` vacía.

### 2.3. Población del Workspace

* El método itera sobre la lista de todos los archivos `.tex` dependientes encontrados en el paso 2.1.
* Para cada archivo, calcula su ruta relativa con respecto a la carpeta del proyecto. Esto es crucial para **preservar la estructura de subdirectorios** del proyecto original.
* Copia cada archivo a su ubicación correspondiente dentro del `depurador_workspace`.
* Mientras realiza la copia, puebla el diccionario `self.archivos_en_workspace`, creando el mapa entre las rutas relativas y las nuevas rutas absolutas dentro del workspace.

---

## 3. Métodos de Interacción y Modificación

Estos son los métodos que el Orquestador utiliza para manipular el estado del workspace durante el bucle de depuración.

* **`aplicar_modificacion_bloque()`**
    * **Propósito:** Aplica una única acción `modificar_bloque` del plan de la IA.
    * **Lógica:** Recibe una ruta de archivo, líneas de inicio y fin, y el nuevo contenido. Lee el archivo correspondiente del workspace en una lista de líneas, reemplaza el rango de líneas especificado con el nuevo contenido, y reescribe el archivo.
    * **Robustez:**
        1.  **Normalización de Ruta:** Es capaz de encontrar el archivo correcto incluso si la IA proporciona la ruta completa (`proyecto_latex/archivo.tex`) o solo el nombre base (`archivo.tex`).
        2.  **Validación de Rango:** Antes de intentar modificar, comprueba si `linea_inicio` y `linea_fin` son índices válidos para el archivo. Si la IA proporciona un número de línea que no existe, el método registra una advertencia y omite la acción, previniendo un error `IndexError`.

* **`obtener_contenido_actual()`**
    * **Propósito:** Crear un "snapshot" completo del estado actual de todos los archivos dentro del workspace.
    * **Lógica:** Itera sobre el diccionario `self.archivos_en_workspace`, lee el contenido de cada archivo y lo devuelve en un nuevo diccionario que mapea `ruta_relativa -> contenido_string`. Este snapshot es el que utiliza el Orquestador para actualizar su variable `ultimo_contenido_exitoso`.

* **`restaurar_workspace_desde_contenido()`**
    * **Propósito:** Ejecutar la estrategia de "Rollback" en caso de `REGRESION`.
    * **Lógica:** Recibe un diccionario de "snapshot" (típicamente, `ultimo_contenido_exitoso`). Itera sobre este diccionario y sobrescribe cada archivo en el workspace con el contenido proporcionado, devolviendo el entorno al último estado bueno conocido.

* **`destruir()`**
    * **Propósito:** Limpieza final.
    * **Lógica:** Elimina de forma segura toda la carpeta `depurador_workspace` y su contenido. En la versión actual, su llamada está comentada para facilitar la depuración manual post-ejecución.