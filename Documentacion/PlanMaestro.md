# **Plan Maestro v5.0: Fase 3 - Mejora de Funcionalidades**

**Estado:** Inicio de Fase 3 | **Fecha:** 2025-06-14 | **Propietario:** Arquitecto de Software

## 1. Estado Actual del Proyecto

Las Fases 1 (Prototipo Monolítico) y 2 (Modularización Física) se dan por **COMPLETADAS**. El proyecto cuenta ahora con una base de código limpia, organizada en un paquete de Python (`depurador_autonomo/`), y una arquitectura de componentes desacoplados.

La descripción detallada de la arquitectura final, los componentes, los protocolos de comunicación y las decisiones de diseño se encuentra en el documento principal de diseño: **`documentacion/ARQUITECTURA.md`**.

## 2. Resumen de Arquitectura y Principios Clave

Para cualquier nueva funcionalidad, se deben respetar los siguientes principios y componentes establecidos:

* **Principios Clave:**
    * **Separación de Intereses:** Cada módulo tiene una responsabilidad única.
    * **Comunicación por Contratos:** La interacción se rige por los `TypedDicts` en `protocolos.py`.
    * **Operación en Entorno Aislado:** Todas las operaciones se realizan de forma segura en el `depurador_workspace`.
    * **Clientes de IA sin Estado:** Los clientes son servicios transaccionales que no almacenan estado.

* **Componentes Principales:**
    * **Orquestador (`main.py`):** Dirige el flujo de trabajo general.
    * **GestorWorkspace (`gestor_archivos.py`):** Gestiona todas las operaciones de ficheros.
    * **ClienteIA (`clientes_ia/`):** Abstrae la comunicación con las APIs de LLM.
    * **CompiladorLatex (`compilador.py`):** Encapsula la ejecución del compilador LaTeX.

*Para más detalles, consulte `documentacion/ARQUITECTURA.md`.*

---

## 3. Hoja de Ruta para Fase 3: Mejora de Funcionalidades

El objetivo de esta fase es expandir y refinar las capacidades de depuración del sistema. El plan de trabajo priorizado es el siguiente:

### **Tarea 1 (Prioridad Alta): Refinamiento de la Estrategia "Holística"**

* **Objetivo:** Realizar una profunda **ingeniería de prompts** para el método holístico existente. El objetivo es mejorar la precisión de la IA, reducir la probabilidad de que genere planes defectuosos y asegurar que maneje una gama más amplia de errores de LaTeX de forma más eficiente.

### **Tarea 2 (Prioridad Media): Implementación de la Estrategia "Quirúrgica"**

* **Objetivo:** Desarrollar e integrar la estrategia de análisis enfocado que conceptualizamos en `IdeasFuturas.md`.
* **Sub-tareas:**
    1.  Diseñar e implementar el **`Particionador` de contexto**, que será capaz de aislar bloques específicos de código (`\begin{...}`, párrafos, etc.).
    2.  Añadir un nuevo método a la interfaz `ClienteIA` (ej. `obtener_plan_quirurgico`) que utilice el particionador para enviar solo el fragmento de código relevante a la IA.
    3.  Actualizar el Orquestador para que pueda seleccionar y ejecutar esta nueva estrategia.

### **Tarea 3 (Prioridad Baja): Expansión y Pruebas**

* **Objetivo:** Una vez mejoradas las estrategias de IA, se procederá con la expansión y validación del sistema.
* **Sub-tareas:**
    * Implementar un nuevo cliente de IA (ej. `ClienteOpenAI`) para validar la extensibilidad de la arquitectura.
    * Realizar una fase de pruebas exhaustivas con proyectos LaTeX complejos y del mundo real.