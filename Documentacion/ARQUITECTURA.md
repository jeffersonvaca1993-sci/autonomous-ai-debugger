De acuerdo. Entendido.

El `PlanMaestro.md` evoluciona. Deja de ser solo nuestro documento de diseño interno para convertirse en la **puerta de entrada para un usuario experto o desarrollador** que desee entender, modificar o ampliar la funcionalidad del sistema. Debe ser completo, claro y servir como una guía de arquitectura y extensibilidad.

Aquí tienes una nueva redacción del `PlanMaestro.md` con ese objetivo en mente.

---
# **Arquitectura y Guía de Extensibilidad**

**Estado:** Estable (Post-Fase 1) | **Versión:** 4.0 | **Propósito:** Guía técnica central

## 1. Propósito de este Documento

Este documento es el punto de partida técnico para cualquier desarrollador que desee comprender, modificar o extender la funcionalidad del **Depurador LaTeX Autónomo con IA**. Actúa como una vista de alto nivel de la arquitectura, los principios de diseño y los contratos de datos que gobiernan el sistema.

Para análisis más profundos de cada componente, este documento sirve como un índice que referencia a los documentos de diseño específicos ubicados en la carpeta `/documentacion`.

## 2. Filosofía de Diseño y Principios Arquitectónicos

Para mantener la calidad y la coherencia del código, cualquier contribución debe adherirse a los siguientes principios fundamentales:

* **Separación de Intereses:** Cada componente (clase/módulo) debe tener una única y bien definida responsabilidad. El Orquestador dirige, el Gestor de Archivos maneja ficheros, el Cliente de IA se comunica.
* **Comunicación por Contratos Estrictos:** Toda la interacción entre componentes se realiza a través de los `TypedDicts` definidos en `protocolos.py`. Estos contratos no son opcionales.
* **Operación en Entorno Aislado:** Las operaciones que modifican archivos o ejecutan procesos externos deben ocurrir dentro del `depurador_workspace` para garantizar la seguridad de los archivos del usuario.
* **Clientes de IA sin Estado (Stateless):** Los clientes de IA son servicios transaccionales. Reciben un contexto, devuelven un plan y no guardan ningún estado de la interacción. La gestión del estado es responsabilidad exclusiva del Orquestador.
* **Ingeniería de Prompts Defensiva:** No se confía en que la IA infiera el comportamiento deseado. Los prompts deben ser explícitos, detallados y restrictivos para guiar a la IA hacia una salida predecible y válida.

## 3. Arquitectura de Componentes: Un Vistazo General

El sistema se basa en un conjunto de componentes desacoplados que interactúan a través de interfaces bien definidas.

* **`DepuradorAutonomo` (El Orquestador):** El cerebro del sistema. Contiene el bucle de depuración principal y la lógica de estado (Rollback/Reintento).
    * *Para un análisis detallado de su lógica, consulte `documentacion/Orquestador.md`.*
* **`ClienteIA` y sus derivados (La Capa de Comunicación):** Abstracción para la comunicación con LLMs. Su diseño, basado en el Patrón de Método Plantilla, es clave para la extensibilidad del sistema.
    * *Para entender el patrón de diseño, consulte `documentacion/ClienteIA.md`.*
* **`GestorWorkspace` (El Especialista en Archivos):** Encapsula todas las operaciones de I/O, incluyendo la creación del workspace, el análisis de dependencias y la aplicación de parches.
    * *Para detalles sobre su implementación, consulte `documentacion/GestorWorkspace.md`.*
* **`CompiladorLatex` (La Interfaz de Compilación):** Un wrapper simple y robusto para ejecutar el compilador LaTeX como un subproceso.
    * *Para detalles sobre los argumentos y el manejo de errores, consulte `documentacion/Compilador.md`.*
* **`Configuracion` (El Gestor de Configuración):** Carga y proporciona todos los parámetros de los archivos `.toml`, desacoplando la configuración de la lógica de la aplicación.
    * *Para una lista de todas las variables de entorno, consulte `documentacion/Configuracion.md`.*

---
## 4. Cómo Extender el Sistema (Guía para Contribuidores)

La arquitectura actual fue diseñada pensando en la extensibilidad. A continuación se detallan los procedimientos para las ampliaciones más comunes.

### 4.1. Añadir un Nuevo Proveedor de IA (ej. OpenAI)

Esta es la extensión más prevista y la razón principal del diseño actual.
1.  **Crear el Cliente:** En la carpeta `depurador_autonomo/clientes_ia/`, crea un nuevo archivo (ej. `cliente_openai.py`).
2.  **Implementar la Interfaz:** Dentro del nuevo archivo, crea una clase (ej. `ClienteOpenAI`) que herede de `ClienteIA`.
3.  **Desarrollar la Lógica Específica:** La única obligación es implementar el método `_llamar_api_especifica()`, que contendrá la lógica de red (`requests.post`), la construcción del cuerpo del JSON y el manejo de la autenticación específicos para la API de OpenAI.
4.  **Actualizar la Configuración:** Añade la nueva configuración del proveedor en `config.toml` y sus claves en `secrets.toml`.
5.  **Integrar en el Orquestador:** Modifica el constructor de `DepuradorAutonomo` en `main.py` para que reconozca el nuevo proveedor en la lógica de selección.

### 4.2. Añadir una Nueva Estrategia de IA (ej. "Quirúrgica")

1.  **Definir el Método:** Añade un nuevo método abstracto a la clase `ClienteIA` en `cliente_base.py` (ej. `obtener_plan_quirurgico()`).
2.  **Implementar el Método:** Proporciona la implementación concreta de este nuevo método en todas las clases hijas (`ClienteGemini`, `ClienteOpenAI`, etc.).
3.  **Actualizar el Orquestador:** En `DepuradorAutonomo`, modifica la lógica de selección de estrategias para que pueda llamar a este nuevo método basándose en un parámetro de `config.toml`.

---
## 5. Referencia Rápida de Protocolos

* **`Archivo`**: Representa un archivo con su ruta y contenido.
* **`ContextoEstrategia`**: El paquete de información que se envía a la IA en cada iteración.
* **`Accion`**: Una única instrucción ejecutable propuesta por la IA (ej. `modificar_bloque`).
* **`Plan`**: La respuesta completa y validada de la IA, conteniendo una `evaluacion` y una lista de `acciones`.
* **`TipoDeEvaluacion`**: El juicio de la IA sobre la última iteración (`PRIMERA_ITERACION`, `PROGRESO`, `REGRESION`, `ESTANCAMIENTO`).
* **`TipoDeAccion`**: Las operaciones permitidas (`modificar_bloque`, `finalizar_con_exito`, `finalizar_con_fallo`).

---
## 6. Estructura del Proyecto (Índice de Documentación)

```
/Depurador_LaTeX_IA/
│
├── 📂 depurador_autonomo/      # PAQUETE DE APLICACIÓN: Contiene todo el código fuente de Python.
│   ├── 📂 clientes_ia/         # Sub-paquete para los diferentes clientes de IA.
│   │   ...
│   ├── 📜 __init__.py
│   ├── 📜 main.py             # Lógica del Orquestador (DepuradorAutonomo).
│   ├── 📜 protocolos.py        # Contratos de datos (TypedDicts).
│   └── ...                   # Resto de los módulos .py
│
├── 📂 documentacion/         # DOCUMENTACIÓN: Todos los documentos de diseño y arquitectura.
│   ├── 📜 Orquestador.md                           # Detalla la lógica del DepuradorAutonomo.
│   ├── 📜 GestorWorkspace.md                       # Detalla el manejo de archivos y el workspace.
│   ├── 📜 ClienteIA.md                             # Explica el patrón de diseño para los clientes de IA.
│   ├── 📜 Compilador.md                            # Documenta el wrapper del compilador LaTeX.
│   ├── 📜 Configuracion.md                         # Describe todas las variables de configuración.
│   ├── 📜 Registro_de_decisiones_arquitectónicas.md  # Log de ideas consideradas y rechazadas.
│   └── 📜 IdeasFuturas.md                          # Repositorio de ideas para la escalabilidad futura.
│
├── 📂 logs_y_reportes/       # ARTEFACTOS DE EJECUCIÓN: Para depuración y análisis.
│
├── 📂 proyecto_latex/         # ENTRADA: El proyecto LaTeX original del usuario.
│
├── 📂 resultados_depuracion/   # SALIDA: El producto final y limpio para el usuario.
│
├── 📜 PlanMaestro.md         # (Este documento)
├── 📜 lanzador.py            # PREPARADOR: Script para verificar entorno.
├── 📜 run.bat                # LANZADOR (Windows): Acceso directo.
├── 📜 config.toml            # Archivo de configuración de comportamiento.
└── 📜 secrets.toml            # Archivo con las claves de API.
```