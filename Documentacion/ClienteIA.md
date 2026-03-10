Claro, he tomado el documento y lo he mejorado para aumentar su claridad, profesionalismo y alineación con los principios de nuestra arquitectura.

Los cambios se centran en refinar la estructura, mejorar la legibilidad con un formato más explícito y conectar las decisiones de diseño con la filosofía que hemos establecido.

---

# **Documentación de Arquitectura: El Sistema de Clientes de IA**

**Estado:** Definido | **Componente:** `ClienteIA` y sus derivados | **Fecha:** 2025-06-12

## 1. Resumen Ejecutivo

Este documento describe la arquitectura del sistema de **Clientes de IA** para el proyecto Depurador LaTeX. El objetivo principal de este diseño es crear una base de código modular, extensible y fácil de mantener que permita interactuar con múltiples proveedores de Modelos de Lenguaje Grandes (LLM) de forma intercambiable.

La solución adoptada se basa en el **Patrón de Diseño de Método Plantilla (Template Method Pattern)**, utilizando una clase base abstracta (`ClienteIA`) para definir un algoritmo común y clases hijas (`ClienteGemini`) para implementar los detalles específicos de cada proveedor. Esta arquitectura garantiza una alta cohesión, un bajo acoplamiento y una clara separación de responsabilidades, pilares de nuestra filosofía de diseño.

---

## 2. El Problema Arquitectónico: Soportar Múltiples IAs

El requisito fundamental es que el sistema no debe depender de un único proveedor de IA. Debe ser capaz de incorporar nuevos proveedores en el futuro (OpenAI, Anthropic, etc.) con un esfuerzo mínimo y sin modificar el código existente. Esto presenta varios desafíos:

* **Diferencias en las APIs:** Cada proveedor tiene su propia URL, formato de solicitud JSON, método de autenticación y estructura de respuesta.
* **Lógica Común vs. Específica:** Parte del proceso es siempre igual (construir el prompt, procesar el JSON de salida), mientras que otra parte es siempre diferente (la llamada de red específica a la API).
* **Riesgo de Duplicación de Código:** Una solución ingenua llevaría a violar el principio **DRY (Don't Repeat Yourself)**, resultando en un mantenimiento insostenible.
* **Necesidad de una Interfaz Unificada:** El Orquestador no debe necesitar saber con qué IA específica está hablando. Debe poder tratar a todos los clientes de la misma manera a través de un contrato único.

---

## 3. La Solución Adoptada: Patrón de Método Plantilla

Para resolver estos desafíos, hemos implementado el **Patrón de Método Plantilla**. Este patrón consiste en:

1.  Una **clase base abstracta** (`ClienteIA`) que define el "esqueleto" del algoritmo en un método público y concreto.
2.  Este algoritmo está compuesto por varios pasos. Los pasos **comunes** se implementan directamente en la clase base.
3.  Los pasos que **varían** se declaran como métodos `abstractos`, obligando a las clases hijas a proporcionar su propia implementación.

### 3.1. Estructura de las Clases

#### `ClienteIA` (La Clase Madre / Plantilla)

Define el algoritmo, la lógica común y el contrato para todas las clases hijas. Es un servicio **sin estado (stateless)**.

* **Atributos:**
    * `clave_api: str`
    * `max_log_size: int`
* **Método Público Principal (`obtener_plan_holistico`):**
    * Este es el **Método Plantilla**. Es el único método que el Orquestador llama. Orquesta la secuencia de pasos:
        1.  Llama a `_construir_prompt_holistico()`. *(Lógica común)*
        2.  Llama al método `_llamar_api_especifica()`. *(Delega a la clase hija)*
        3.  Llama a `_procesar_respuesta_json()`. *(Lógica común)*
        4.  Devuelve el `Plan` resultante o `None`.
* **Métodos Protegidos (Comunes):**
    * `_construir_prompt_holistico()`: Responsable de toda la ingeniería de prompts.
    * `_procesar_respuesta_json()`: Responsable de la validación estricta y traducción de la respuesta de la IA.
* **Método Abstracto (Requerido por las hijas):**
    * `_llamar_api_especifica()`: Debe ser implementado por cada clase hija para manejar la comunicación de red específica de su API.

#### `ClienteGemini` (La Clase Hija / Implementación)

Hereda de `ClienteIA` y su única responsabilidad es rellenar los "huecos" del algoritmo.

* **Atributos Adicionales:**
    * `nombre_modelo: str`
    * `api_url_base: str`
* **Implementación Obligatoria:**
    * `_llamar_api_especifica()`: Contiene la lógica única para construir el cuerpo del JSON de Gemini, realizar la llamada `requests.post` a su URL específica y extraer el texto de la respuesta.

---

## 4. Registro de Decisiones Arquitectónicas (El "Porqué")

La arquitectura final es el resultado de un proceso iterativo. Las siguientes alternativas fueron discutidas y rechazadas, y sus motivos están documentados en `DecisionesRechazadas.md`.

* **Rechazo de la "Clase Dios" (if/else):** Se descartó una única clase con un `if/elif` por proveedor porque viola el **Principio Abierto/Cerrado**, haciendo la clase difícil de mantener y riesgosa de modificar.
* **Rechazo de Clases Hijas con Lógica Duplicada:** Se descartó que cada cliente implementara todo el flujo por su cuenta, ya que violaría el principio **DRY** al copiar la lógica de construcción de prompts y procesamiento de JSON en cada clase.
* **Rechazo de Clientes "con Estado" (stateful):** Se decidió que la gestión del estado y el flujo pertenece al **Orquestador**. Los clientes deben ser servicios **sin estado (stateless)** que reciben datos, procesan y devuelven un resultado, garantizando un comportamiento predecible.

La solución final con el **Patrón de Método Plantilla** fue elegida porque resuelve todas estas debilidades de forma elegante.

---

## 5. Diagrama de Flujo Lógico

En lugar de un bloque de código, el siguiente diagrama representa el flujo de ejecución dentro del método plantilla `obtener_plan_holistico(contexto)`:

```
[Orquestador]
     │
     └── Llama a cliente.obtener_plan_holistico(contexto)
         │
         ▼
[ClienteIA: obtener_plan_holistico]
     │
     ├── 1. Llama a self._construir_prompt_holistico(contexto)  --> [Lógica Común: Genera Prompt]
     │    │
     │    ▼
     │
     ├── 2. Llama a self._llamar_api_especifica(prompt)  --> [Lógica Específica: ClienteGemini]
     │    │                                                  (Realiza llamada de red a la API de Gemini)
     │    ▼                                                  (Devuelve texto de respuesta)
     │
     ├── 3. Llama a self._procesar_respuesta_json(respuesta) --> [Lógica Común: Valida y traduce JSON]
     │    │
     │    ▼
     │
     └── 4. Devuelve el objeto `Plan` (o `None`)
         │
         ▼
[Orquestador] (Recibe el resultado)
```