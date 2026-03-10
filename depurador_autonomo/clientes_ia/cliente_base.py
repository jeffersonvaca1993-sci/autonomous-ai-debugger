from ..protocolos import *
from abc import ABC, abstractmethod
import logging
import requests
import json
import re
from typing import Optional, Dict, Tuple, Union

class ClienteIA(ABC):
    """Defines the interface and template algorithm for all AI clients."""
    def __init__(self, clave_api: str, max_log_size: int):
        if not clave_api:
            raise ValueError("An API key is required to initialize the client.")
        self.clave_api = clave_api
        self.max_log_size = max_log_size
        self.logger = logging.getLogger(__name__)
        self.ia_logger = logging.getLogger('ia_interactions')
        self.ultimo_plan_aplicado: Optional[Plan] = None
        self.historial_depuracion: Optional[str] = None

    def obtener_plan_holistico(self, contexto: ContextoEstrategia) -> Optional[Union[Tuple[Plan, int], ErrorCliente]]:
        self.logger.info(f"Starting holistic strategy with client: {self.__class__.__name__}")
        prompt = self._construir_prompt_holistico(contexto)
        self.ia_logger.info(f"--- START PROMPT (Iteration {contexto['iteracion']}) ---\n" + prompt + "\n--- END PROMPT ---")
        try:
            respuesta_cruda_texto = self._llamar_api_especifica(prompt)
            if respuesta_cruda_texto:
                plan = self._procesar_respuesta_json(respuesta_cruda_texto, contexto['iteracion'])
                if plan:
                    # Caso de éxito
                    return (plan, 1)
                else:
                    # Error al procesar la respuesta de la IA (JSON malformado, etc.)
                    return ErrorCliente(tipo_error="ERROR_PROCESAMIENTO_JSON", detalle="La respuesta de la IA no pudo ser procesada.")
        except requests.exceptions.RequestException as e:
            # Error de red o de la API del proveedor
            status_code = e.response.status_code if e.response else "N/A"
            detalle_error = f"Exception: {type(e).__name__}, Status Code: {status_code}"
            self.logger.error(f"--- ERROR API (Request) ---\n    {detalle_error}")
            return ErrorCliente(tipo_error="ERROR_API", detalle=detalle_error)
        
        # Caso por defecto si algo inesperado ocurre
        return None

    @abstractmethod
    def _llamar_api_especifica(self, prompt: str) -> Optional[str]:
        pass

    def _construir_prompt_holistico(self, contexto: ContextoEstrategia) -> str:
        """
        Builds the prompt for the AI based on the context of the current iteration
        using a robust, block-based construction with comprehensive examples.
        """
        # --- BLOQUES DE CONSTRUCCIÓN DE PROMPTS ---

        # Bloques de reglas y formato
        REGLAS_COMUNES_CUERPO = """
2.  **Regla de Referencia de Líneas (CRÍTICO):** TODAS las acciones deben usar `linea_inicio` y `linea_fin` que correspondan EXACTAMENTE al **Código Fuente Actual** original.
3.  **Regla de Modificación de Entornos (CRÍTICO):** Si un error está DENTRO de un entorno, prioriza modificar solo el contenido interno. Sin embargo, si la corrección afecta a la línea `\\begin` o `\\end`, o si la ubicación del error es ambigua, **DEBES ser generoso y expandir tu selección al bloque completo del entorno (`\\begin` a `\\end` inclusive)**. Un cambio grande y seguro es mejor que uno pequeño y arriesgado.
4.  **Regla de Escape de Caracteres (CRÍTICO):** En `nuevo_contenido`, TODAS las barras invertidas (`\\`) deben ser escapadas como dobles barras (`\\\\`).
5.  **Acciones Válidas:** `modificar_bloque`, `NO_REQUIERE_ACCION`."""
        INSTRUCCION_FINAL = """
--- INSTRUCCIÓN FINAL: REVISA Y GENERA ---
1.  **Revisa:** Antes de responder, revisa mentalmente el JSON que vas a escribir.
2.  **Verifica:** Confirma que cumple con CADA UNA de las reglas del "Mandato de Salida".
3.  **Genera:** Proporciona únicamente el objeto JSON finalizado, sin texto introductorio."""
        REGLA_CLAVES_ITERACION_1 = "1.  **Claves Permitidas:** El JSON raíz solo puede contener: `evaluacion`, `acciones`, y `nota_resumen_ia`. Para esta primera iteración, `evaluacion` DEBE ser **\"PRIMERA_ITERACION\"**."
        REGLA_CLAVES_SEGUIMIENTO = "1.  **Claves Permitidas:** El JSON raíz solo puede contener: `evaluacion`, `justificacion_evaluacion`, `acciones`, y `nota_resumen_ia`. `evaluacion` DEBE ser una de las tres cadenas del PASO 1."

        # Bloques de Framework y Tareas
        FRAMEWORK_ANALISIS_1 = """--- FRAMEWORK DE ANÁLISIS ---
Sigue esta jerarquía estricta. Aborda los problemas del nivel más alto que encuentres.
1.  **Prioridad Máxima: Errores Estructurales:** Busca entornos `\\begin{...}` sin su `\\end{...}` correspondiente (o viceversa).
2.  **Prioridad Media: Errores Críticos del Log:** Si la estructura es correcta, analiza el log en busca de errores que detienen la compilación (ej. `! Undefined control sequence`).
3.  **Prioridad Baja: Advertencias (Warnings):** Si no hay errores críticos, busca advertencias (`LaTeX Warning:`).
4.  **Caso Final: Sin Errores:** Si el log está limpio, tu plan debe ser una única acción `NO_REQUIERE_ACCION`."""
        FRAMEWORK_ANALISIS_2 = """--- FRAMEWORK DE ANÁLISIS ---
Sigue este proceso en dos pasos secuenciales:
**PASO 1: Evalúa el Resultado.**
Compara los logs y elige UNA opción para tu evaluación: "PROGRESO", "REGRESION", o "ESTANCAMIENTO".
**PASO 2: Decide la Acción.**
* **Si es "PROGRESO"**: Analiza el log y código actuales para encontrar el siguiente problema, usando la jerarquía estricta: 1. Errores Estructurales -> 2. Errores Críticos -> 3. Warnings -> 4. Éxito (`NO_REQUIERE_ACCION`).
* **Si es "REGRESION" o "ESTANCAMIENTO"**: Tu plan debe ser una única acción `NO_REQUIERE_ACCION`."""

        # Bloques de Ejemplos
        ACCIONES_Y_EJEMPLOS_ITERACION_1 = """--- ACCIONES PERMITIDAS Y EJEMPLOS ILUSTRATIVOS ---

1.  **`modificar_bloque`**: Para reemplazar, insertar o comentar código.

    * **Ejemplo 1: Corrección de un error simple (Comando no definido).**
        ```json
        {
          "evaluacion": "PRIMERA_ITERACION",
          "acciones": [
            {
              "tipo_accion": "modificar_bloque",
              "archivo": "preambulo.tex",
              "linea_inicio": 7,
              "linea_fin": 7,
              "nuevo_contenido": "\\\\usepackage{graphicx}",
              "explicacion": "El log muestra el error 'Undefined control sequence: \\\\includegraphics'. Se añade el paquete 'graphicx' que define este comando."
            }
          ],
          "nota_resumen_ia": "Análisis inicial. El error principal es un comando no definido. Se propone añadir el paquete faltante."
        }
        ```

    * **Ejemplo 2: Reemplazo de un bloque de N a M líneas (Caso ilustrativo).**
        * *Nota: Esta acción reemplaza 2 líneas del archivo original con 3 líneas nuevas, demostrando la flexibilidad del comando.*
        ```json
        {
          "evaluacion": "PRIMERA_ITERACION",
          "acciones": [
            {
              "tipo_accion": "modificar_bloque",
              "archivo": "seccion/intro.tex",
              "linea_inicio": 22,
              "linea_fin": 23,
              "nuevo_contenido": "\\\\begin{itemize}\\\\n  \\\\item Primer punto corregido.\\\\n\\\\end{itemize}",
              "explicacion": "Se reemplazan 2 líneas que contenían un entorno de lista mal escrito por un bloque de 3 líneas con la estructura correcta."
            }
          ],
          "nota_resumen_ia": "Análisis inicial. Se detectó un entorno mal formado que causaba múltiples errores. Se propone reemplazar el bloque completo."
        }
        ```

2.  **`NO_REQUIERE_ACCION`**: Si el proyecto está perfecto desde el inicio.

    * **Ejemplo 3: El archivo no tiene errores (Caso límite).**
        ```json
        {
          "evaluacion": "PRIMERA_ITERACION",
          "acciones": [
            {
              "tipo_accion": "NO_REQUIERE_ACCION",
              "motivo": "Análisis inicial completado. El proyecto está limpio y el log de compilación no muestra errores ni advertencias."
            }
          ],
          "nota_resumen_ia": "Análisis inicial finalizado. No se requieren acciones."
        }
        ```"""
        EJEMPLOS_SEGUIMIENTO = """--- EJEMPLOS DE RESPUESTAS JSON COMPLETAS ---

1.  **Ejemplo de "PROGRESO" (Aún quedan advertencias por resolver).**
    ```json
    {
      "evaluacion": "PROGRESO",
      "justificacion_evaluacion": "El error crítico 'Undefined control sequence' fue resuelto. El nuevo log ya no muestra errores, pero sí una advertencia 'LaTeX Font Warning'.",
      "acciones": [
        {
          "tipo_accion": "modificar_bloque",
          "archivo": "main.tex",
          "linea_inicio": 5,
          "linea_fin": 5,
          "nuevo_contenido": "{\\\\scshape Mi Título Corregido}",
          "explicacion": "Para resolver la advertencia de fuente ('Font Warning'), se envuelve el comando de small caps en un grupo para limitar su alcance y usar una combinación de fuentes segura."
        }
      ],
      "nota_resumen_ia": "Progreso. Error crítico solucionado. Se procede a corregir la advertencia de fuente restante."
    }
    ```

2.  **Ejemplo de "PROGRESO" (Tarea completada con éxito).**
    ```json
    {
      "evaluacion": "PROGRESO",
      "justificacion_evaluacion": "La última corrección eliminó la advertencia final sobre fuentes. El 'Log Actual' está completamente limpio.",
      "acciones": [
        {
          "tipo_accion": "NO_REQUIERE_ACCION",
          "motivo": "¡Tarea completada exitosamente! La secuencia de correcciones ha resultado en un log limpio sin errores ni advertencias."
        }
      ],
      "nota_resumen_ia": "Progreso finalizado. El sistema ha depurado el proyecto por completo."
    }
    ```

3.  **Ejemplo de "ESTANCAMIENTO" (Caso límite de bucle).**
    ```json
    {
      "evaluacion": "ESTANCAMIENTO",
      "justificacion_evaluacion": "El error crítico 'Misplaced alignment tab character &' en la línea 50 persiste sin cambios a pesar de la modificación anterior. El log actual y el anterior son idénticos.",
      "acciones": [
        {
            "tipo_accion": "NO_REQUIERE_ACCION",
            "motivo": "Evaluación: ESTANCAMIENTO. El intento de corrección no tuvo efecto. Se detiene el proceso para evitar un bucle infinito."
        }
      ],
      "nota_resumen_ia": "Estancamiento detectado. Deteniendo el proceso."
    }
    ```

4.  **Ejemplo de "REGRESION" (Caso límite de fallo).**
    ```json
    {
      "evaluacion": "REGRESION",
      "justificacion_evaluacion": "La corrección anterior para 'Undefined command' introdujo un nuevo error crítico: 'Missing \\\\end{document}'. El estado del proyecto ha empeorado.",
      "acciones": [
        {
            "tipo_accion": "NO_REQUIERE_ACCION",
            "motivo": "Regresión detectada. La última modificación introdujo un error más grave. Se detiene el proceso para que el orquestador pueda intervenir."
        }
      ],
      "nota_resumen_ia": "Regresión crítica detectada. Deteniendo el proceso."
    }
    ```
    
5.  **Ejemplo de "PROGRESO" con una reestructuración compleja (N a M líneas).**
    ```json
    {
      "evaluacion": "PROGRESO",
      "justificacion_evaluacion": "El error anterior de paquete faltante fue resuelto. El nuevo log indica un error de 'entorno no definido' en la sección de biografía.",
      "acciones": [
        {
          "tipo_accion": "modificar_bloque",
          "archivo": "cuerpo/biografia.tex",
          "linea_inicio": 15,
          "linea_fin": 16,
          "nuevo_contenido": "Una lista de logros incluye:\\\\n\\\\begin{enumerate}\\\\n  \\\\item Primer logro.\\\\n  \\\\item Segundo logro.\\\\n\\\\end{enumerate}",
          "explicacion": "Se reemplazan 2 líneas que contenían un entorno personalizado incorrecto ('logros') por un bloque de 5 líneas usando el entorno estándar 'enumerate' para corregir el error."
        }
      ],
      "nota_resumen_ia": "Progreso. Se solucionó el error de paquete. Ahora se aborda un error de entorno no definido, reemplazando un bloque de 2 líneas por uno de 5."
    }
    ```"""

        # --- Preparación del Contexto (Común a ambas fases) ---
        iteracion = contexto['iteracion']
        log_actual = contexto.get('log_principal', {}).get('contenido', '') or "La compilación no generó un archivo de log."
        if len(log_actual) > self.max_log_size:
            log_actual = f"... (log truncado para mantener los últimos {self.max_log_size} caracteres) ...\n{log_actual[-self.max_log_size:]}"

        archivos_actuales_dict = {}
        if contexto.get('archivo_principal'):
             archivos_actuales_dict[contexto['archivo_principal']['ruta']] = contexto['archivo_principal']['contenido']
        if contexto.get('archivos_adicionales'):
            for archivo in contexto['archivos_adicionales']:
                archivos_actuales_dict[archivo['ruta']] = archivo['contenido']

        def format_file_content(title: str, files_dict: Dict[str, str]) -> str:
            content = f"\n--- {title} ---\n"
            for name, file_content in files_dict.items():
                content += f"\n--- INICIO {name} ---\n"
                lineas_numeradas = [f"{i+1}: {line}" for i, line in enumerate(file_content.splitlines())]
                content += "\n".join(lineas_numeradas)
                content += f"\n--- FIN {name} ---\n"
            return content
        
        formatted_source_code = format_file_content('CÓDIGO FUENTE ACTUAL (con líneas numeradas)', archivos_actuales_dict)
        
        # --- Ensamblaje Final del Prompt ---
        if iteracion == 1:
            prompt_intro = "Eres un sistema experto y autónomo de depuración de LaTeX. Tu única misión es analizar la información proporcionada y generar un plan de corrección en formato JSON."
            contexto_depuracion = f"--- CONTEXTO DE DEPURACIÓN ---\n1.  **Log de Compilación Actual:**\n    ```log\n    {log_actual}\n    ```\n2.  **Código Fuente Actual (con líneas numeradas):**\n    {formatted_source_code}"
            mandato_salida = f"--- MANDATO DE SALIDA: FORMATO Y REGLAS INQUEBRANTABLES ---\n{REGLA_CLAVES_ITERACION_1}{REGLAS_COMUNES_CUERPO}"
            
            return f"{prompt_intro}\n\n{contexto_depuracion}\n\n{FRAMEWORK_ANALISIS_1}\n\n{mandato_salida}\n\n{ACCIONES_Y_EJEMPLOS_ITERACION_1}\n\n{INSTRUCCION_FINAL}"
        else:
            log_anterior = contexto.get('log_anterior', '') or "N/A"
            if len(log_anterior) > self.max_log_size:
                log_anterior = f"... (log truncado para mantener los últimos {self.max_log_size} caracteres) ...\n{log_anterior[-self.max_log_size:]}"
            
            prompt_intro = "Eres un sistema de depuración por etapas. Tu misión es evaluar el resultado del último cambio y actuar según esa evaluación."
            contexto_depuracion = f"--- CONTEXTO DE DEPURACIÓN ---\n1.  **Log de Compilación Anterior:**\n    ```log\n    {log_anterior}\n    ```\n2.  **Log de Compilación Actual:**\n    ```log\n    {log_actual}\n    ```\n3.  **Código Fuente Actual (con líneas numeradas):**\n    {formatted_source_code}"
            mandato_salida = f"--- MANDATO DE SALIDA: FORMATO Y REGLAS INQUEBRANTABLES ---\n{REGLA_CLAVES_SEGUIMIENTO}{REGLAS_COMUNES_CUERPO}"

            return f"{prompt_intro}\n\n{contexto_depuracion}\n\n{FRAMEWORK_ANALISIS_2}\n\n{mandato_salida}\n\n{EJEMPLOS_SEGUIMIENTO}\n\n{INSTRUCCION_FINAL}"

    def _procesar_respuesta_json(self, respuesta_texto: str, iteracion_actual: int) -> Optional[Plan]:
        self.ia_logger.info(f"--- RESPUESTA RECIBida ---\n{respuesta_texto}")
        json_text = ""
        try:
            # Búsqueda más robusta: prioriza el bloque JSON delimitado por ```json
            json_match_fenced = re.search(r'```json\s*(\{[\s\S]+?\})\s*```', respuesta_texto, re.DOTALL)
            if json_match_fenced:
                json_text = json_match_fenced.group(1)
            else:
                # Fallback: buscar un objeto JSON "suelto", menos robusto pero útil
                json_match_loose = re.search(r'\{[\s\S]+\}', respuesta_texto)
                if not json_match_loose:
                    self.logger.error(f"--- ERROR API (Formato Inválido): No se encontró un objeto JSON en la respuesta.\nTexto recibido: {respuesta_texto}")
                    return None
                json_text = json_match_loose.group(0)

            plan_crudo = json.loads(json_text)
            
            if "evaluacion" not in plan_crudo or "acciones" not in plan_crudo:
                self.logger.error(f"--- ERROR API (Contrato Roto): La respuesta JSON no contiene 'evaluacion' o 'acciones'.\nRespuesta: {plan_crudo}")
                return None
            
            if not isinstance(plan_crudo["acciones"], list):
                self.logger.error(f"--- ERROR API (Contrato Roto): La clave 'acciones' no es una lista.\nRespuesta: {plan_crudo}")
                return None

            return Plan(
                evaluacion=plan_crudo["evaluacion"],
                justificacion_evaluacion=plan_crudo.get("justificacion_evaluacion"),
                acciones=plan_crudo["acciones"],
                nota_resumen_ia=plan_crudo.get("nota_resumen_ia")
            )
            
        except json.JSONDecodeError as e:
            self.logger.error(f"--- ERROR API (Procesamiento JSON): {type(e).__name__} - {e}\nTexto JSON problemático: {json_text}")
            return None
        except Exception as e:
            self.logger.error(f"--- ERROR INESPERADO en _procesar_respuesta_json: {type(e).__name__} - {e}")
            return None