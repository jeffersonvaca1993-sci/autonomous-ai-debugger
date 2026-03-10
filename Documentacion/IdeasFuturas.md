
# **Repositorio de Ideas Futuras y Mejoras Arquitectónicas**

**Propósito:** Este documento no es una lista de tareas pendientes, sino un horizonte estratégico. Contiene conceptos, funcionalidades y mejoras que no se implementarán en la fase actual, pero cuyo potencial ha influido en las decisiones de la arquitectura presente para asegurar la escalabilidad y adaptabilidad del proyecto a largo plazo.

---

### Idea: Soporte para Múltiples Proveedores de IA

* **Descripción:** La capacidad de integrar fácilmente y cambiar entre diferentes modelos de lenguaje de gran tamaño (LLMs) de distintos proveedores, como los modelos GPT de OpenAI o Claude de Anthropic, además del ya implementado `ClienteGemini`.
* **Objetivo Arquitectónico:**
    * **Evitar la dependencia de un solo proveedor (Vendor Lock-in):** Asegura que el proyecto no quede obsoleto si un proveedor cambia sus precios, políticas de API o si su tecnología es superada.
    * **Aprovechar la especialización:** Permite utilizar el mejor modelo para la tarea correcta.
    * **Resiliencia:** Si la API de un proveedor falla, el sistema podría cambiar a otra.
* **Impacto en el Diseño Actual:**
    * El diseño actual **ya está preparado para esta idea**. La creación de la clase base abstracta `ClienteIA` fue una decisión arquitectónica deliberada para este fin. Para añadir un nuevo proveedor, solo se necesitaría crear una nueva clase (ej. `ClienteOpenAI`) que herede de `ClienteIA` e implemente el método `_llamar_api_especifica`.
* **Estado:** Validada Conceptualmente.

---

### Idea: Estrategia de IA Dual: Holística vs. Quirúrgica

* **Descripción:** Para maximizar la flexibilidad, el sistema soportará múltiples estrategias de IA, seleccionables desde el archivo `.env`.
    * **Estrategia Genérica (Holística):** Es la estrategia base actual. Analiza el log completo y todo el código fuente para proponer un plan de acción, que puede contener múltiples correcciones. Es compatible con cualquier modelo de IA potente.
    * **Estrategia Específica (Quirúrgica):** Una estrategia futura que usará un `Particionador` para un análisis más detallado. Enviará a la IA un contexto mucho más pequeño y enfocado (solo el bloque erróneo), esperando una única acción de corrección.
* **Objetivo Arquitectónico:**
    * **Flexibilidad:** Permitir al usuario elegir entre un análisis completo o uno rápido y enfocado.
    * **Eficiencia:** La estrategia quirúrgica busca ser más rápida, reducir costos de API y ser más precisa al reducir el "ruido" en el contexto.
* **Impacto en el Diseño Actual:**
    * Requeriría una evolución del Orquestador para que pueda seleccionar y ejecutar diferentes "estrategias" de depuración.
    * Es dependiente de la implementación de la idea del "Particionador de Contexto".
* **Estado:** Diseño Conceptual.

---

### Idea: El Particionador de Contexto (`particionador.py`)

* **Descripción:** La estrategia holística, aunque potente, puede ser costosa e imprecisa al enviar un contexto masivo. Un particionador permite un enfoque "quirúrgico", identificando el bloque exacto del error (un párrafo, una tabla, una ecuación) y enviando solo ese fragmento a la IA. El particionador será una clase cuya función principal (`rebanar`) tomará el contenido de un archivo `.tex` y devolverá una lista estructurada de bloques siguiendo un "Algoritmo de Rebanado Maestro" por capas:
    1.  **Corte Global:** Primero, separa el **preámbulo** (todo antes de `\begin{document}`) del **cuerpo** del documento. El preámbulo se considera un bloque único.
    2.  **Partición por Secciones:** El cuerpo se divide en bloques más grandes delimitados por comandos de seccionamiento (`\section`, `\subsection`, etc.).
    3.  **Extracción de Entornos Atómicos:** Dentro de cada bloque de sección, el algoritmo itera para "extraer" bloques bien definidos y tratarlos como indivisibles. El orden de prioridad es:
        * a. Todos los pares `\begin{...}`...`\end{...}`. El análisis debe ser capaz de manejar entornos anidados (usando un contador o una pila).
        * b. Todos los bloques matemáticos explícitos como `$$...$$` y `\[...\]`.
    4.  **Partición de Párrafos:** El texto que queda dentro de cada sección después de haber extraído los entornos "atómicos" se divide en bloques de tipo "párrafo" usando las líneas en blanco como delimitadores.
    5.  **Detección Implícita de Errores:** Si un `\begin` no tiene su `\end` correspondiente, fallará la extracción en el paso 3 y quedará como parte de un bloque de "párrafo" anómalo, sirviendo como señal para identificar la ubicación probable del error.
* **Objetivo Arquitectónico:**
    * **Reducción de Costos y Latencia:** Disminuye drásticamente el número de tokens enviados a la API.
    * **Aumento de la Precisión:** Al darle a la IA un contexto pequeño y relevante, se reduce la posibilidad de que se confunda o genere correcciones en lugares equivocados.
* **Impacto en el Diseño Actual:**
    * Sería un componente completamente nuevo, probablemente una clase `Particionador` en un futuro archivo `particionador.py`.
    * El Orquestador (`DepuradorAutonomo`) necesitaría ser modificado para invocar a este componente antes de construir el prompt para la estrategia "Quirúrgica".
* **Estado:** Diseño Conceptual Detallado.

---

### Idea: Verificación de "Archivos Huérfanos"

* **Descripción:** Implementar una comprobación en el `GestorWorkspace` para identificar archivos `.tex` en la carpeta `proyecto_latex` que no son referenciados por el archivo principal o sus dependencias.
* **Objetivo Arquitectónico:**
    * **Mejorar la experiencia de usuario:** Ayuda al usuario a limpiar proyectos desordenados.
    * **Reducir la confusión:** Evita que el usuario piense que un archivo está siendo analizado cuando en realidad es ignorado.
* **Impacto en el Diseño Actual:**
    * La lógica estaría completamente encapsulada dentro del `GestorWorkspace`. No afectaría a otros componentes.
* **Estado:** En Consideración.

---

### Idea: Interfaz de Usuario Gráfica (GUI)

* **Descripción:** Desarrollar una interfaz gráfica de usuario de escritorio que permita a los usuarios interactuar con el depurador de una forma más visual y amigable.
* **Objetivo Arquitectónico:**
    * **Accesibilidad:** Abrir el uso de la herramienta a un público más amplio.
    * **Usabilidad Mejorada:** Permitiría seleccionar carpetas, ver el progreso en tiempo real y visualizar los cambios de forma interactiva.
* **Impacto en el Diseño Actual:**
    * La **Fase 2: Modularización Física** es un prerrequisito indispensable para esta idea. Una vez modularizado, la GUI actuaría como un nuevo "punto de entrada" que importaría y llamaría a las funciones y clases de nuestros módulos.
* **Estado:** Visión a Largo Plazo.

# Propuesta Arquitectónica: Estrategia de Diagnóstico por Etapas

## 1. Resumen Ejecutivo

Esta propuesta detalla una estrategia de depuración avanzada, denominada "Estrategia de Diagnóstico por Etapas" o "Estrategia Bifurcada". El objetivo es reemplazar la dependencia de un único prompt holístico complejo por una secuencia de llamadas a la IA controladas algorítmicamente. Cada llamada utiliza un "micro-prompt" para validar una única faceta del proyecto LaTeX, siguiendo un orden de prioridad estricto.

Este enfoque traslada la carga del razonamiento jerárquico desde la IA hacia el código Python del cliente (`ClienteIA`), resultando en un proceso de diagnóstico más fiable, controlado y robusto.

## 2. Flujo de Ejecución Detallado

La lógica residiría dentro de un nuevo método, `obtener_plan_bifurcado`, en la clase `ClienteIA` y sus implementaciones. El flujo se ejecutaría en las siguientes etapas secuenciales:

### Etapa 1: Verificación de Integridad Fundamental

* **Objetivo:** Validar la existencia de la estructura más básica de un documento LaTeX: el entorno `document`.
* **Proceso:**
    1.  Se envía un **micro-prompt** a la IA:
        > "Analiza el siguiente código. ¿Contiene tanto `\begin{document}` como `\end{document}`? Responde únicamente con 'SI' o 'NO'."
    2.  Se realiza la primera llamada a la API.
* **Resultados Posibles:**
    * **Si la respuesta es "NO"**: Se considera un error crítico. Se realiza una segunda llamada a la API con un prompt enfocado: *"El documento carece de `\begin{document}` o `\end{document}`. Genera una acción `modificar_bloque` para corregir esta omisión."*. El plan resultante se devuelve inmediatamente, finalizando el proceso de la estrategia.
    * **Si la respuesta es "SI"**: La integridad fundamental está confirmada. Se procede a la Etapa 2.

### Etapa 2: Verificación de Coherencia de Entornos

* **Objetivo:** Asegurar que todos los demás entornos (`itemize`, `abstract`, `figure`, etc.) estén correctamente anidados y cerrados.
* **Proceso (sólo si la Etapa 1 fue exitosa):**
    1.  Se envía un segundo **micro-prompt**:
        > "Analiza el siguiente código. Ignorando el entorno 'document', ¿todos los demás entornos `\begin{...}` tienen un correspondiente y correctamente anidado `\end{...}`? Responde únicamente con 'SI' o 'NO'."
    2.  Se realiza otra llamada a la API.
* **Resultados Posibles:**
    * **Si la respuesta es "NO"**: Se ha detectado un error estructural. Se invoca un prompt para generar un plan de corrección específico para este tipo de error y se devuelve el plan, finalizando el proceso.
    * **Si la respuesta es "SI"**: La estructura general del documento es coherente. Se procede a la Etapa 3.

### Etapa 3: Análisis Holístico de Errores (Fallback)

* **Objetivo:** Analizar el log de compilación para encontrar errores de sintaxis, comandos no definidos, advertencias, etc.
* **Proceso (sólo si las Etapas 1 y 2 fueron exitosas):**
    1.  Se invoca el **prompt holístico** que ya hemos diseñado y refinado, cuyo objetivo principal es analizar el archivo `.log`.
    2.  Se realiza la llamada final a la API.
* **Resultado:** El plan generado por esta etapa, que puede contener múltiples acciones `modificar_bloque` o una acción `NO_REQUIERE_ACCION`, se devuelve como el resultado final de la estrategia.

## 3. Lógica de Conteo de Llamadas

Dentro del método `obtener_plan_bifurcado`, se mantendría un contador local para rastrear las llamadas a la API realizadas en cada etapa.

```
llamadas_realizadas_en_etapa = 0
# ...
respuesta = self._llamar_api_especifica(prompt_etapa_1)
llamadas_realizadas_en_etapa += 1
# ...
if condicion_de_fallo:
    respuesta_correccion = self._llamar_api_especifica(prompt_correccion)
    llamadas_realizadas_en_etapa += 1
    # ...
    return (plan_generado, llamadas_realizadas_en_etapa)
```
El método siempre devolvería la tupla `(Plan, int)`, informando al orquestador del "costo" total de esa transacción de depuración.

## 4. Análisis Comparativo

#### Ventajas

* **Fiabilidad y Control:** Se reduce la probabilidad de que la IA ignore un error de alta prioridad. El flujo es controlado por nuestro código, no por la interpretación de la IA de un texto largo.
* **Claridad de Intención:** El código se vuelve más legible y la lógica de depuración es explícita.
* **Eficiencia de Tokens:** Para errores estructurales simples, el proceso termina rápidamente con prompts y respuestas muy cortas, ahorrando costos.

#### Desventajas

* **Mayor Latencia:** En el peor de los casos (un documento estructuralmente perfecto pero con un error en el log), esta estrategia realizará más llamadas a la API que el enfoque holístico, lo que podría incrementar el tiempo de respuesta total.