
# **Registro de Decisiones Arquitectónicas**

**Propósito:** Este documento sirve como un registro histórico del "porqué" de nuestra arquitectura. Para cada decisión de diseño importante, se documenta la solución adoptada, su justificación y las alternativas que fueron consideradas y descartadas.

---

### Decisión Adoptada: El Orquestador Ordena las Acciones para una Ejecución Segura

* **Decisión:** El método `_procesar_plan` del Orquestador asume la responsabilidad de ordenar internamente todas las acciones `modificar_bloque` por su `linea_inicio` en orden descendente antes de ejecutarlas.
* **Justificación:** Esta estrategia garantiza una ejecución segura y predecible de planes complejos con múltiples modificaciones. Al modificar el final del archivo primero, nos aseguramos de que los números de línea para las acciones que afectan al principio del archivo permanezcan válidos, eliminando el "bug de corrimiento de líneas". La robustez reside en nuestro código.
* **Alternativa Rechazada:** Forzar a la IA a ordenar las acciones en el prompt.
* **Motivo del Rechazo:** Se consideró un "atajo" que pone una carga innecesaria en la IA y contradice la filosofía de que la responsabilidad de la seguridad debe recaer en nuestro propio sistema.

---

### Decisión Adoptada: Vocabulario de IA Estricto y Semánticamente Claro

* **Decisión:** Se utiliza un vocabulario estricto y sin superposiciones para el campo `evaluacion` y `tipo_accion`. La acción `NO_REQUIERE_ACCION` (traducida a `finalizar_con_exito`) se reserva para indicar un estado final, mientras que `ESTANCAMIENTO` se usa exclusivamente para un error que no cambia entre iteraciones.
* **Justificación:** Evita contradicciones semánticas, lo que conduce a un comportamiento más predecible de la IA y a logs mucho más claros y fáciles de depurar. Permite al Orquestador tomar decisiones inequívocas basadas en señales claras.
* **Alternativa Rechazada:** Usar el estado "ESTANCAMIENTO" para indicar también un log sin errores.
* **Motivo del Rechazo:** Esta propuesta hubiera llevado a que el sistema tratara un éxito como un fallo y haría la depuración de los logs muy confusa.

---

### Decisión Adoptada: Operación en un Workspace Aislado y Temporal

* **Decisión:** Todas las operaciones de modificación de archivos y compilación se realizan en una carpeta temporal `depurador_workspace`, que se crea al inicio de la ejecución.
* **Justificación:** Este es un principio de seguridad fundamental. Garantiza que los archivos originales del usuario nunca sean modificados o corrompidos directamente. Al final del proceso, solo la versión exitosa se copia a `resultados_depuracion`.
* **Alternativa Rechazada:** Modificación de archivos "in-situ".
* **Motivo del Rechazo:** Se consideró una opción extremadamente peligrosa por el riesgo de pérdida o corrupción de datos del usuario.

---

### Decisión Adoptada: Gestión de Estado Centralizada en el Orquestador

* **Decisión:** El Orquestador (`DepuradorAutonomo`) es el único responsable de mantener el estado de la sesión de depuración, utilizando la variable `ultimo_contenido_exitoso` para realizar rollbacks.
* **Justificación:** Centralizar la gestión del estado en el componente de más alto nivel simplifica el diseño de los demás componentes, que pueden operar de forma "sin estado" (stateless).
* **Alternativa Rechazada:** Modificar el protocolo de comunicación para que la IA gestione el estado.
* **Motivo del Rechazo:** Aumentaba innecesariamente el tamaño y la complejidad de los prompts. La gestión de estado es una responsabilidad de la lógica interna de nuestra aplicación, no de la IA.

---

### Decisión Adoptada: Clientes de IA "Sin Estado" (Stateless)

* **Decisión:** Los clientes de IA (como `ClienteGemini`) se diseñan como servicios sin estado. Toda la información que necesitan para una operación (`ContextoEstrategia`) se pasa explícitamente en cada llamada al método.
* **Justificación:** Este diseño hace que el comportamiento de los clientes sea predecible, repetible y fácil de probar de forma aislada. Su respuesta depende únicamente de la entrada actual, no de un historial oculto.
* **Alternativa Rechazada:** Clientes de IA "con estado" que almacenaran información de interacciones pasadas.
* **Motivo del Rechazo:** Un diseño con estado es más propenso a errores y más difícil de depurar, ya que su comportamiento puede variar dependiendo de las llamadas anteriores.

---

### Decisión Adoptada: Jerarquía de Documentación Modular Equilibrada

* **Decisión:** La documentación del proyecto se organiza en una jerarquía de dos niveles: un `PlanMaestro.md` raíz que sirve como índice y visión general, y una carpeta `/docs` que contiene documentos detallados y autocontenidos para cada componente principal.
* **Justificación:** Resuelve el problema de "degradación del contexto" de la IA al permitirnos trabajar con archivos pequeños y enfocados, sin incurrir en el alto costo de mantenimiento y el riesgo de "Fragmentación Conceptual" de una jerarquía más profunda.
* **Alternativa Rechazada:** Una jerarquía de documentación profunda de 3 o más niveles.
* **Motivo del Rechazo:** Se consideró una sobre-ingeniería para la escala actual del proyecto.

---
### Decisión Adoptada: Lanzador Multiplataforma (Python)

* **Decisión:** La lógica de arranque y verificación del entorno se mueve de un script `.bat` específico de la plataforma a un script `lanzador.py` universal.
* **Justificación:** Un lanzador en Python hace la aplicación totalmente portable (Windows, macOS, Linux), mejora el manejo de errores en el arranque, centraliza toda la lógica de preparación y es un prerrequisito para futuras interfaces gráficas.
* **Alternativa Rechazada:** Continuar usando scripts de shell específicos de la plataforma (ej. `.bat`).
* **Motivo del Rechazo:** Esta opción limita la portabilidad de la aplicación y ofrece un manejo de errores y una lógica de configuración menos robustos.

---

### Decisión Adoptada: Configuración Estructurada (TOML) para Flexibilidad y Control

* **Decisión:** Se migra el sistema de configuración de archivos `.env` a una estructura más robusta y legible usando el formato TOML. Se crearán dos archivos: `config.toml` para los parámetros de la aplicación y `secrets.toml` para las claves de API. La configuración incluirá nuevos parámetros para un control granular, como límites de llamadas a la IA, intentos de compilación y una lista de `metodos_Elegidos` por el usuario.
* **Justificación:** Esta decisión se toma para superar las limitaciones de los archivos `.env`. TOML fue elegido sobre JSON y YAML por ofrecer el mejor equilibrio entre:
    * **Legibilidad Humana:** Soporta comentarios nativos (`#`) y una sintaxis clara.
    * **Robustez:** Es un formato de datos formal, lo que elimina la ambigüedad y permite un parsing fiable.
    * **Soporte Nativo:** La librería `tomllib` está incluida en la librería estándar de Python (3.11+).
    * **Escalabilidad:** La estructura anidada es ideal para gestionar múltiples proveedores de IA.
* **Alternativa Rechazada:** Continuar usando archivos `.env` o implementar un sistema de comentarios personalizado en `JSON`.
* **Motivo del Rechazo:** El formato `.env` es inadecuado para la configuración estructurada que ahora requerimos. Un sistema de comentarios en JSON sería un "workaround" no estándar. TOML nos proporciona una solución nativa y profesional.