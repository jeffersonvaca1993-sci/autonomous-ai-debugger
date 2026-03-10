#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🤖 Depurador LaTeX Autónomo con IA (Versión 12.1 - Sincronización Definitiva)
Descripción: Versión final del script monolítico. Integra todas las mejoras,
incluyendo la corrección del bug de sincronización de estado y las últimas
solicitudes de configuración de reportes.
"""

import os
import re
import subprocess
import logging
import shutil
import json
import requests
from pathlib import Path
from typing import Dict, List, Optional, Any, Set, TypedDict, Literal
from dotenv import load_dotenv
from abc import ABC, abstractmethod
from datetime import datetime

# --- Carga de GitPython de forma segura ---
try:
    import git
    GITPYTHON_DISPONIBLE = True
except ImportError:
    GITPYTHON_DISPONIBLE = False

# --- Carga de variables de entorno ---
load_dotenv(dotenv_path='config.env')
load_dotenv(dotenv_path='secrets.env')


# --- CONFIGURACIÓN DE LOGS ---
root_logger = logging.getLogger()
if root_logger.hasHandlers():
    root_logger.handlers.clear()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('depurador_autonomo.log', mode='w', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

ia_logger = logging.getLogger('ia_interactions')
if ia_logger.hasHandlers():
    ia_logger.handlers.clear()
ia_logger.setLevel(logging.DEBUG)
ia_handler = logging.FileHandler('ia_interactions.log', mode='w', encoding='utf-8')
ia_formatter = logging.Formatter('%(asctime)s - %(message)s')
ia_handler.setFormatter(ia_formatter)
ia_logger.addHandler(ia_handler)
ia_logger.propagate = False
ia_logger.info("Inicio del registro de interacciones con la IA.")


# ============================================================================
# 1. PROTOCOLOS, CONTRATOS DE DATOS Y EXCEPCIONES
# ============================================================================

class Archivo(TypedDict):
    """Representa un único archivo con su ruta, contenido y una descripción opcional."""
    ruta: str
    contenido: str
    descripcion: Optional[str]

ConjuntoDeArchivos = List[Archivo]

class ContextoEstrategia(TypedDict):
    """Define la forma del diccionario de contexto para la estrategia."""
    iteracion: int
    archivo_principal: Archivo
    log_principal: Optional[Archivo]
    log_anterior: Optional[str]
    archivos_adicionales: Optional[ConjuntoDeArchivos]
    notas_adicionales: Optional[str]

TipoDeAccion = Literal[
    "modificar_bloque", "crear_archivo", "borrar_archivo",
    "finalizar_con_exito", "finalizar_con_fallo"
]
TipoDeEvaluacion = Literal[
    "PROGRESO", "REGRESION", "ESTANCAMIENTO", "PRIMERA_ITERACION"
]

class Accion(TypedDict):
    """Define la estructura de una única acción ejecutable del plan."""
    tipo_accion: TipoDeAccion
    explicacion: str
    archivo: Optional[str]
    linea_inicio: Optional[int]
    linea_fin: Optional[int]
    nuevo_contenido: Optional[str]
    motivo: Optional[str]

class Plan(TypedDict):
    """Define la estructura completa de la respuesta de la IA."""
    evaluacion: TipoDeEvaluacion
    acciones: List[Accion]
    nota_resumen_ia: Optional[str]

class DependenciasFaltantesError(Exception):
    """Excepción personalizada para cuando faltan archivos .tex referenciados."""
    pass


# ============================================================================
# 2. ABSTRACCIÓN DE CLIENTES DE IA
# ============================================================================

class ClienteIA(ABC):
    """Define la interfaz y el algoritmo plantilla para todos los clientes de IA."""
    def __init__(self, clave_api: str, max_log_size: int):
        if not clave_api:
            raise ValueError("Se requiere una clave de API para inicializar el cliente.")
        self.clave_api = clave_api
        self.max_log_size = max_log_size
        self.logger = logging.getLogger(__name__)
        self.ia_logger = logging.getLogger('ia_interactions')

    def obtener_plan_holistico(self, contexto: ContextoEstrategia) -> Optional[Plan]:
        self.logger.info(f"Iniciando estrategia holística con cliente: {self.__class__.__name__}")
        prompt = self._construir_prompt_holistico(contexto)
        self.ia_logger.info(f"--- INICIO PROMPT (Iteración {contexto['iteracion']}) ---\n" + prompt + "\n--- FIN PROMPT ---")
        try:
            respuesta_cruda_texto = self._llamar_api_especifica(prompt)
            if respuesta_cruda_texto:
                return self._procesar_respuesta_json(respuesta_cruda_texto, contexto['iteracion'])
        except requests.exceptions.RequestException as e:
            status_code = e.response.status_code if e.response else "N/A"
            self.logger.error(f"--- ERROR API (Request) ---\n    Exception: {type(e).__name__}, Status Code: {status_code}")
        return None

    @abstractmethod
    def _llamar_api_especifica(self, prompt: str) -> Optional[str]:
        pass

    def _construir_prompt_holistico(self, contexto: ContextoEstrategia) -> str:
        iteracion = contexto['iteracion']
        
        log_actual = contexto.get('log_principal', {}).get('contenido', '') or "La compilación no generó un archivo de log."
        if len(log_actual) > self.max_log_size:
            log_actual = f"... (log truncado para mantener los últimos {self.max_log_size} caracteres) ...\n{log_actual[-self.max_log_size:]}"

        log_anterior = contexto.get('log_anterior', '') or "N/A"
        if len(log_anterior) > self.max_log_size:
            log_anterior = f"... (log truncado para mantener los últimos {self.max_log_size} caracteres) ...\n{log_anterior[-self.max_log_size:]}"
        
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

        if iteracion == 1:
            prompt_intro = "Eres un sistema experto y autónomo de depuración de LaTeX. Tu función es analizar un proyecto y generar un plan de acciones para repararlo.\n\n"
            prompt_contexto = (f"**ENTRADA QUE RECIBIRÁS:**\n"
                             f"1. **Log de Compilación Inicial:**\n```log\n{log_actual}\n```\n"
                             f"{format_file_content('CÓDIGO FUENTE ACTUAL (CON LÍNEAS NUMERADAS)', archivos_actuales_dict)}\n")
            
            prompt_tarea = (
                "**TU TAREA:**\n"
                "Analiza el log y el CÓDIGO FUENTE con números de línea. Tu objetivo es identificar TODOS los errores que puedas y generar un plan de acciones para corregirlos. Si no encuentras ningún error, debes finalizar el proceso.\n\n"
                "**REGLAS CRÍTICAS DE SALIDA:**\n"
                "1. **Independencia de Acciones:** Todas las acciones deben basarse exclusivamente en la numeración de líneas del código fuente original.\n"
                "2. **Contenido Limpio:** El campo `nuevo_contenido` debe contener únicamente el texto del código, sin los números de línea.\n"
                "3. **Formato Estricto:** Tu respuesta DEBE ser un único objeto JSON con las claves: `evaluacion`, `acciones`, y `nota_resumen_ia`.\n"
                "4. **Evaluación Inicial:** El valor de `evaluacion` DEBE ser siempre **\"PRIMERA_ITERACION\"**.\n\n"
                "**ACCIONES PERMITIDAS Y SU DESCRIPCIÓN:**\n"
                "1.  **`modificar_bloque`**: Para reemplazar, insertar o eliminar código.\n"
                "    - **Formato:** `{\"tipo_accion\": \"modificar_bloque\", \"archivo\": \"...\", \"linea_inicio\": 10, \"linea_fin\": 12, \"nuevo_contenido\": \"...\", \"explicacion\": \"...\"}`\n\n"
                "2.  **`NO_REQUIERE_ACCION`**: Se usa únicamente si el análisis inicial no revela ningún error.\n"
                "    - **Formato:** `{\"tipo_accion\": \"NO_REQUIERE_ACCION\", \"motivo\": \"Análisis inicial no encontró errores en el código o en el log.\"}`\n\n"
                "**EJEMPLO DE SALIDA SI SE ENCUENTRAN ERRORES:**\n"
                "```json\n"
                "{\n"
                '  "evaluacion": "PRIMERA_ITERACION",\n'
                '  "acciones": [\n'
                '    {\n'
                '      "tipo_accion": "modificar_bloque",\n'
                '      "archivo": "ruta/del/archivo.tex",\n'
                '      "linea_inicio": 29,\n'
                '      "linea_fin": 29,\n'
                '      "nuevo_contenido": "// Código corregido.",\n'
                '      "explicacion": "// Explicación técnica del cambio."\n'
                '    }\n'
                '  ],\n'
                '  "nota_resumen_ia": "Análisis inicial. Se proponen X correcciones para los errores encontrados."\n'
                "}\n"
                "```\n\n"
                "**EJEMPLO DE SALIDA SI NO SE ENCUENTRAN ERRORES:**\n"
                "```json\n"
                "{\n"
                '  "evaluacion": "PRIMERA_ITERACION",\n'
                '  "acciones": [\n'
                '    {\n'
                '        "tipo_accion": "NO_REQUIERE_ACCION",\n'
                '        "motivo": "Análisis inicial no encontró errores en el código o en el log."\n'
                '    }\n'
                '  ],\n'
                '  "nota_resumen_ia": "El proyecto parece estar correcto desde el inicio. No se requieren acciones de modificación."\n'
                "}\n"
                "```\n\n"
                "Ahora, analiza la información proporcionada y genera tu respuesta JSON completa."
            )
            return prompt_intro + prompt_contexto + prompt_tarea

        else: # Para iteraciones 2 en adelante
            prompt_intro = "Eres un sistema de depuración por etapas. Tu misión consta de dos pasos: primero, evaluar el resultado del último cambio; segundo, actuar según esa evaluación. Sigue los siguientes pasos en orden.\n\n"
            prompt_contexto = (f"**ENTRADA QUE RECIBIRÁS:**\n"
                             f"1. **Log Anterior (del último estado bueno):**\n```log\n{log_anterior}\n```\n"
                             f"2. **Log Actual (del intento fallido):**\n```log\n{log_actual}\n```\n"
                             f"{format_file_content('CÓDIGO FUENTE ACTUAL (CON LÍNEAS NUMERADAS)', archivos_actuales_dict)}\n")

            prompt_tarea_seguimiento = (
                "**TU MISIÓN:**\n"
                "Eres un sistema de depuración por etapas. Tu misión consta de dos pasos: primero, evaluar el resultado del último cambio; segundo, actuar según esa evaluación. Sigue los siguientes pasos en orden.\n\n"
                "--- PASO 1: ANÁLISIS Y EVALUACIÓN ---\n"
                "Compara el 'Log Anterior' con el 'Log Actual' y elige **una** de las siguientes tres opciones para el campo `evaluacion`.\n\n"
                "- **\"PROGRESO\"**: Elige esta opción si el error principal anterior desapareció.\n"
                "- **\"REGRESION\"**: Elige esta opción si aparecieron errores nuevos y más graves.\n"
                "- **\"ESTANCAMIENTO\"**: Elige esta opción si el 'Log Actual' muestra exactamente el mismo error crítico que el 'Log Anterior'.\n\n"
                "--- PASO 2: DECISIÓN Y PLAN DE ACCIÓN ---\n"
                "Ahora, basándote en la `evaluacion` que elegiste en el Paso 1, sigue **una** de las siguientes dos rutas:\n\n"
                "  **A) Si la evaluación fue \"PROGRESO\":**\n"
                "     Analiza el 'CÓDIGO FUENTE ACTUAL' y el 'Log Actual'.\n"
                "     - **Si el 'Log Actual' ya NO contiene errores**, tu plan debe ser una única acción `NO_REQUIERE_ACCION` con un motivo de éxito.\n"
                "     - **Si el 'Log Actual' aún contiene errores**, genera un nuevo plan de acciones con `modificar_bloque` para corregirlos.\n\n"
                "  **B) Si la evaluación fue \"REGRESION\" o \"ESTANCAMIENTO\":**\n"
                "     Tu plan debe consistir en **una única acción `NO_REQUIERE_ACCION`**, explicando el motivo del bloqueo en el campo `motivo`.\n\n"
                "--- ACCIONES PERMITIDAS Y SU DESCRIPCIÓN ---\n"
                "1.  **`modificar_bloque`**: Para reemplazar, insertar o eliminar código.\n"
                "    - **Formato:** `{\"tipo_accion\": \"modificar_bloque\", \"archivo\": \"...\", \"linea_inicio\": 10, \"linea_fin\": 12, \"nuevo_contenido\": \"...\", \"explicacion\": \"...\"}`\n"
                "2.  **`NO_REQUIERE_ACCION`**: Para indicar que el proceso se detiene, ya sea por éxito, estancamiento o regresión. El campo `motivo` debe explicar la razón.\n"
                "    - **Formato:** `{\"tipo_accion\": \"NO_REQUIERE_ACCION\", \"motivo\": \"Explicación detallada de por qué no se actúa.\"}`\n\n"
                "--- ESTRUCTURA Y EJEMPLOS DE RESPUESTA JSON ---\n"
                "**Ejemplo de Salida para un escenario de \"PROGRESO\" que aún requiere trabajo:**\n"
                "```json\n"
                "{\n"
                '  "evaluacion": "PROGRESO",\n'
                '  "acciones": [\n'
                '    {\n'
                '      "tipo_accion": "modificar_bloque",\n'
                '      "archivo": "ruta/del/archivo.tex",\n'
                '      "linea_inicio": 52,\n'
                '      "linea_fin": 52,\n'
                '      "nuevo_contenido": "// Código corregido.",\n'
                '      "explicacion": "// Explicación del cambio."\n'
                '    }\n'
                '  ],\n'
                '  "nota_resumen_ia": "Evaluación: PROGRESO. Se propone una nueva acción para el siguiente error."\n'
                "}\n"
                "```\n\n"
                "**Ejemplo de Salida para un escenario de \"ESTANCAMIENTO\":**\n"
                "```json\n"
                "{\n"
                '  "evaluacion": "ESTANCAMIENTO",\n'
                '  "acciones": [\n'
                '    {\n'
                '        "tipo_accion": "NO_REQUIERE_ACCION",\n'
                '        "motivo": "Evaluación: ESTANCAMIENTO. El error crítico \\"X\\" persiste. Se detiene para revisión manual."\n'
                '    }\n'
                '  ],\n'
                '  "nota_resumen_ia": "Evaluación: ESTANCAMIENTO. Se requiere revisión."\n'
                "}\n"
                "```\n\n"
                "Ahora, sigue los pasos y genera tu respuesta JSON completa."
            )
            return prompt_intro + prompt_contexto + prompt_tarea_seguimiento

    def _procesar_respuesta_json(self, respuesta_texto: str, iteracion_actual: int) -> Optional[Plan]:
        self.ia_logger.info(f"--- RESPUESTA RECIBIDA ---\n{respuesta_texto}")
        json_text = ""
        try:
            json_match = re.search(r'```json\s*(\{[\s\S]+?\})\s*```', respuesta_texto, re.DOTALL)
            if not json_match:
                self.logger.error(f"--- ERROR API (Formato Inválido): No se encontró un bloque de código JSON en la respuesta.\nTexto recibido: {respuesta_texto}")
                return None
            
            json_text = json_match.group(1)
            plan_crudo = json.loads(json_text)

            for accion in plan_crudo.get("acciones", []):
                if accion.get("tipo_accion") == "NO_REQUIERE_ACCION":
                    accion["tipo_accion"] = "finalizar_con_exito"

            if "evaluacion" not in plan_crudo or "acciones" not in plan_crudo:
                self.logger.error(f"--- ERROR API (Contrato Roto): La respuesta JSON no contiene 'evaluacion' o 'acciones'.\nRespuesta: {plan_crudo}")
                return None
            
            if not isinstance(plan_crudo["acciones"], list):
                self.logger.error(f"--- ERROR API (Contrato Roto): La clave 'acciones' no es una lista.\nRespuesta: {plan_crudo}")
                return None

            return Plan(
                evaluacion=plan_crudo["evaluacion"],
                acciones=plan_crudo["acciones"],
                nota_resumen_ia=plan_crudo.get("nota_resumen_ia")
            )
            
        except json.JSONDecodeError as e:
            self.logger.error(f"--- ERROR API (Procesamiento JSON): {type(e).__name__} - {e}\nTexto JSON problemático: {json_text}")
            return None
        except Exception as e:
            self.logger.error(f"--- ERROR INESPERADO en _procesar_respuesta_json: {type(e).__name__} - {e}")
            return None


class ClienteGemini(ClienteIA):
    """Implementación específica para interactuar con la API de Google Gemini."""
    def __init__(self, clave_api: str, nombre_modelo: str, max_log_size: int):
        super().__init__(clave_api, max_log_size)
        self.nombre_modelo = nombre_modelo
        self.api_url_base = f"https://generativelanguage.googleapis.com/v1beta/models/{self.nombre_modelo}:generateContent"

    def _llamar_api_especifica(self, prompt: str) -> Optional[str]:
        url_con_clave = f"{self.api_url_base}?key={self.clave_api}"
        cuerpo_json = {"contents": [{"parts": [{"text": prompt}]}]}
        response = requests.post(url_con_clave, headers={"Content-Type": "application/json"}, json=cuerpo_json, timeout=180)
        if not response.ok:
            self.logger.error(f"Error en la llamada a Gemini. URL (redactada): {self.api_url_base}?key=[REDACTED]")
        response.raise_for_status()
        return response.json()['candidates'][0]['content']['parts'][0]['text']


# ============================================================================
# 3. MÓDULOS DE SOPORTE
# ============================================================================

class Configuracion:
    """Carga y gestiona la configuración desde variables de entorno."""
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash-latest")
        self.archivo_principal = os.getenv("ARCHIVO_PRINCIPAL", "main.tex")
        self.compilador = os.getenv("LATEX_COMPILER", "pdflatex")
        self.max_iteraciones = int(os.getenv("MAX_ITERACIONES", "5"))
        self.max_log_size = int(os.getenv("MAX_LOG_SIZE", "3000"))

class GestorWorkspace:
    """Gestiona el workspace, valida la integridad del proyecto y aplica cambios."""
    def __init__(self, archivo_principal_original: Path, directorio_trabajo: Path):
        self.directorio_trabajo = directorio_trabajo
        self.archivo_principal_original = archivo_principal_original
        self.workspace_path = self.directorio_trabajo / "depurador_workspace"
        self.archivos_en_workspace: Dict[str, Path] = {}

    def _encontrar_todos_los_tex(self) -> tuple[set[Path], set[str]]:
        a_explorar = {self.archivo_principal_original.resolve()}
        explorados, encontrados, faltantes = set(), set(), set()
        while a_explorar:
            actual = a_explorar.pop()
            if actual in explorados or not actual.exists(): continue
            explorados.add(actual); encontrados.add(actual)
            try:
                contenido = actual.read_text(encoding='utf-8', errors='ignore')
                for match in re.finditer(r'\\(?:input|include)\{([^}]+)\}', contenido):
                    nombre_hijo = match.group(1)
                    if not nombre_hijo.endswith('.tex'): nombre_hijo += '.tex'
                    ruta_hijo = (actual.parent / nombre_hijo).resolve()
                    if ruta_hijo.exists():
                        if ruta_hijo not in explorados: a_explorar.add(ruta_hijo)
                    else:
                        ruta_relativa_faltante = str(Path(nombre_hijo))
                        if ruta_relativa_faltante not in faltantes:
                            logger.warning(f"⚠️ Dependencia FALTANTE: '{nombre_hijo}' (referenciado por '{actual.name}') no se encuentra.")
                            faltantes.add(ruta_relativa_faltante)
            except Exception as e:
                logger.error(f"❌ No se pudo procesar '{actual.name}' para buscar dependencias: {e}")
        return encontrados, faltantes

    def crear_y_poblar(self) -> Path:
        logger.info("--- Validando dependencias del proyecto LaTeX ---")
        archivos_a_copiar, archivos_faltantes = self._encontrar_todos_los_tex()
        if archivos_faltantes:
            mensaje_error = "Dependencias rotas encontradas (archivos .tex no encontrados):\n" + "\n".join(f"  - {a}" for a in archivos_faltantes)
            raise DependenciasFaltantesError(mensaje_error)

        logger.info("✅ Todas las dependencias del proyecto están presentes.")
        logger.info("--- Creando Workspace Temporal Aislado ---")
        if self.workspace_path.exists(): shutil.rmtree(self.workspace_path)
        self.workspace_path.mkdir(parents=True, exist_ok=True)
        for path_original in archivos_a_copiar:
            ruta_relativa = path_original.relative_to(self.archivo_principal_original.parent)
            path_destino = self.workspace_path / ruta_relativa
            path_destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path_original, path_destino)
            self.archivos_en_workspace[str(ruta_relativa)] = path_destino
        logger.info(f"Archivos del proyecto copiados al workspace: {len(self.archivos_en_workspace)}")
        return self.workspace_path / self.archivo_principal_original.name

    def obtener_contenido_actual(self) -> Dict[str, str]:
        contenido = {}
        for ruta_rel, ruta_abs in self.archivos_en_workspace.items():
            try:
                contenido[ruta_rel] = ruta_abs.read_text(encoding='utf-8', errors='ignore')
            except Exception as e:
                logger.error(f"❌ No se pudo leer el archivo del workspace: {ruta_rel} - {e}")
                contenido[ruta_rel] = f"Error al leer el archivo: {e}"
        return contenido

    def restaurar_workspace_desde_contenido(self, contenidos: Dict[str, str]):
        logger.info("... ⏪ Realizando rollback al último estado de progreso conocido...")
        for ruta_rel, contenido in contenidos.items():
            if ruta_rel in self.archivos_en_workspace:
                try:
                    self.archivos_en_workspace[ruta_rel].write_text(contenido, encoding='utf-8')
                except Exception as e:
                    logger.error(f"❌ Error al restaurar el archivo '{ruta_rel}': {e}")

    def aplicar_modificacion_bloque(self, archivo_rel: str, linea_inicio: int, linea_fin: int, nuevo_contenido: str) -> bool:
        archivo_a_modificar = None
        for ruta_key in self.archivos_en_workspace.keys():
            if ruta_key.endswith(Path(archivo_rel).name):
                archivo_a_modificar = ruta_key
                break
        
        if not archivo_a_modificar:
            logger.error(f"Error al modificar: Archivo '{archivo_rel}' no existe en el workspace.")
            return False

        ruta_abs = self.archivos_en_workspace[archivo_a_modificar]
        try:
            lineas = ruta_abs.read_text(encoding='utf-8').splitlines(keepends=True)
            idx_inicio, idx_fin = linea_inicio - 1, linea_fin - 1
            if not (0 <= idx_inicio < len(lineas) and 0 <= idx_fin < len(lineas)):
                logger.warning(f"Rango de líneas inválido ({linea_inicio}-{linea_fin}) para '{archivo_a_modificar}'. La IA puede haber contado mal. Se omite la acción.")
                return False
            nuevas_lineas = nuevo_contenido.splitlines(keepends=True)
            if nuevas_lineas and not nuevas_lineas[-1].endswith('\n'): nuevas_lineas[-1] += '\n'
            lineas[idx_inicio : idx_fin + 1] = nuevas_lineas
            ruta_abs.write_text(''.join(lineas), encoding='utf-8')
            return True
        except Exception as e:
            logger.error(f"Error al aplicar modificación en {archivo_a_modificar}: {e}")
            return False

    def destruir(self):
        if self.workspace_path.exists():
            logger.info(f"--- 🧹 Destruyendo Workspace Temporal: {self.workspace_path} ---")
            shutil.rmtree(self.workspace_path)


class CompiladorLatex:
    """Compila el proyecto LaTeX."""
    def __init__(self, directorio_compilacion: str, archivo_principal: str, compilador: str):
        self.directorio_compilacion = directorio_compilacion
        self.archivo_principal = archivo_principal
        self.compilador_cmd = compilador
        self.nombre_base = Path(self.archivo_principal).stem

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


# ============================================================================
# 4. ORQUESTADOR PRINCIPAL
# ============================================================================

class DepuradorAutonomo:
    """Orquesta el ciclo de depuración completo, gestionando versiones y rollbacks."""
    def __init__(self):
        self.config = Configuracion()
        self.directorio_trabajo = Path.cwd()
        if not self.config.gemini_api_key:
            raise ValueError("La clave GEMINI_API_KEY no se encontró en el entorno.")
        self.cliente_ia: ClienteIA = ClienteGemini(
            clave_api=self.config.gemini_api_key, 
            nombre_modelo=self.config.gemini_model,
            max_log_size=self.config.max_log_size
        )
        self.corrections_log: List[Dict[str, Any]] = []
        self.ultimo_contenido_exitoso: Dict[str, str] = {}

    def _log_correccion(self, log_entry: Dict[str, Any]):
        numero_correccion = len(self.corrections_log) + 1
        logger.info(f"✅ Corrección #{numero_correccion} registrada para '{log_entry.get('archivo')}'.")
        self.corrections_log.append({"numero": numero_correccion, **log_entry})

    def _procesar_plan(self, plan: Plan, gestor_workspace: GestorWorkspace) -> bool:
        cambios_realizados = False
        if not plan.get('acciones'): return False
        
        contenido_ws_antes = gestor_workspace.obtener_contenido_actual()

        for accion in plan['acciones']:
            if accion["tipo_accion"] == "modificar_bloque":
                logger.info(f"🔧 Aplicando cambio: {accion.get('explicacion')}")
                
                archivo_rel = None
                for ruta_key in contenido_ws_antes.keys():
                    if ruta_key.endswith(Path(accion['archivo']).name):
                        archivo_rel = ruta_key
                        break
                if not archivo_rel: continue

                lineas_originales = contenido_ws_antes[archivo_rel].splitlines()
                l_inicio, l_fin = accion['linea_inicio'] - 1, accion['linea_fin'] - 1
                codigo_original = "\n".join(lineas_originales[l_inicio : l_fin + 1])

                exito = gestor_workspace.aplicar_modificacion_bloque(
                    accion['archivo'], accion['linea_inicio'],
                    accion['linea_fin'], accion['nuevo_contenido']
                )

                if exito:
                    log_entry = {
                        "proveedor": self.cliente_ia.__class__.__name__,
                        "codigo_original": codigo_original,
                        "codigo_corregido": accion['nuevo_contenido'],
                        **accion
                    }
                    self._log_correccion(log_entry)
                    cambios_realizados = True
        return cambios_realizados

    def _guardar_resultados_exitosos(self, gestor_workspace: 'GestorWorkspace'):
        """Copia el contenido del workspace a una carpeta de resultados permanente."""
        ruta_resultados = self.directorio_trabajo / "resultados_depuracion"
        logger.info(f"--- 💾 Guardando la versión exitosa en: {ruta_resultados} ---")
        
        if ruta_resultados.exists():
            shutil.rmtree(ruta_resultados)
        
        try:
            shutil.copytree(gestor_workspace.workspace_path, ruta_resultados)
            logger.info("✅ ¡Resultados guardados exitosamente!")
        except Exception as e:
            logger.error(f"❌ No se pudieron guardar los resultados. Error: {e}")
            
    def _escribir_reporte_correcciones(self):
        """Genera un reporte markdown con el historial de correcciones."""
        if not self.corrections_log:
            logger.info("No se realizaron correcciones, no se generará reporte.")
            return

        nombre_reporte = "reporte_correcciones.md"
        logger.info(f"📄 Creando o sobrescribiendo el reporte de correcciones: {nombre_reporte}")

        contenido_reporte = f"# Reporte de Correcciones - {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
        contenido_reporte += "Este documento detalla todas las modificaciones de código aplicadas exitosamente por el depurador autónomo.\n\n"

        for log in self.corrections_log:
            contenido_reporte += f"---\n\n### ✅ Corrección #{log['numero']}\n\n"
            lineas = f"{log['linea_inicio']}" if log['linea_inicio'] == log['linea_fin'] else f"{log['linea_inicio']}-{log['linea_fin']}"
            contenido_reporte += f"* **Archivo:** `{log['archivo']}`\n"
            contenido_reporte += f"* **Líneas Modificadas:** {lineas}\n"
            contenido_reporte += f"* **Proveedor de Solución:** `{log['proveedor']}`\n\n"
            contenido_reporte += f"#### Explicación de la IA:\n> {log.get('explicacion', 'No proporcionada.')}\n\n"
            contenido_reporte += f"#### Cambios Aplicados:\n```diff\n"
            
            for line in log['codigo_original'].splitlines():
                contenido_reporte += f"- {line}\n"
            for line in log['codigo_corregido'].splitlines():
                contenido_reporte += f"+ {line}\n"
            
            contenido_reporte += "```\n\n"
            
        try:
            with open(self.directorio_trabajo / nombre_reporte, 'w', encoding='utf-8') as f:
                f.write(contenido_reporte)
            logger.info(f"✅ Reporte guardado: {nombre_reporte}")
        except Exception as e:
            logger.error(f"❌ No se pudo escribir el reporte de correcciones: {e}")


    def depurar_hasta_exito(self):
        archivo_principal_original = self.directorio_trabajo / self.config.archivo_principal
        if not archivo_principal_original.exists():
            logger.error(f"❌ El archivo principal '{self.config.archivo_principal}' no existe en la ruta especificada.")
            return

        gestor_workspace = GestorWorkspace(archivo_principal_original, archivo_principal_original.parent)
        
        try:
            ruta_principal_ws = gestor_workspace.crear_y_poblar()
            self.ultimo_contenido_exitoso = gestor_workspace.obtener_contenido_actual()
        except DependenciasFaltantesError as e:
            logger.critical(f"No se puede continuar.\n{e}")
            return

        compilador = CompiladorLatex(str(gestor_workspace.workspace_path), ruta_principal_ws.name, self.config.compilador)
        log_anterior, log_actual = "", compilador.compilar()
        log_actual = compilador.compilar()

        for i in range(1, self.config.max_iteraciones + 1):
            logger.info(f"\n--- 🌀 INICIO ITERACIÓN DE DEPURACIÓN {i}/{self.config.max_iteraciones} 🌀 ---")

            contenido_a_enviar = self.ultimo_contenido_exitoso
            archivos_para_ia: ConjuntoDeArchivos = [Archivo(ruta=r, contenido=c, descripcion=None) for r, c in contenido_a_enviar.items()]
            archivo_principal_rel_path = Path(self.config.archivo_principal).name
            archivo_principal_ctx = next((f for f in archivos_para_ia if f['ruta'] == archivo_principal_rel_path), None)
            archivos_adicionales_ctx = [f for f in archivos_para_ia if f['ruta'] != archivo_principal_rel_path]
            
            contexto = ContextoEstrategia(iteracion=i, archivo_principal=archivo_principal_ctx,
                                          log_principal=Archivo(ruta="compilacion.log", contenido=log_actual, descripcion=None),
                                          log_anterior=log_anterior, archivos_adicionales=archivos_adicionales_ctx,
                                          notas_adicionales=None)

            plan = self.cliente_ia.obtener_plan_holistico(contexto)

            if not plan:
                logger.error("🚫 IA no proporcionó un plan válido o que cumpla el contrato. Abortando."); break
            
            cambios_realizados = self._procesar_plan(plan, gestor_workspace)
            evaluacion = plan.get("evaluacion")

            if any(a.get("tipo_accion") == "finalizar_con_exito" for a in plan['acciones']):
                motivo_fin = plan['acciones'][0].get('motivo', 'No especificado')
                if evaluacion == "PROGRESO" or evaluacion == "PRIMERA_ITERACION":
                     logger.info(f"✅🎉 Éxito en la depuración. Motivo de la IA: {motivo_fin}")
                     break
                else: # Estancamiento o Regresión con orden de no actuar
                     logger.error(f"❌ La IA reporta '{evaluacion}' y detiene el proceso. Motivo: {motivo_fin}. Abortando.")
                     break

            if any(a.get("tipo_accion") == "finalizar_con_fallo" for a in plan['acciones']):
                logger.error(f"🚫 La IA ha finalizado con fallo. Motivo: {plan['acciones'][0].get('motivo', 'No especificado')}")
                break

            if not cambios_realizados:
                logger.error("🚫 El plan indicaba PROGRESO, pero no contenía acciones aplicables. Abortando."); break
            
            log_anterior = log_actual
            log_actual = compilador.compilar()
            
            if (evaluacion == "PROGRESO") or (evaluacion == "PRIMERA_ITERACION" and cambios_realizados):
                logger.info(f"✅ Estado mejorado (Evaluación: {evaluacion}). Guardando nuevo snapshot de código.")
                self.ultimo_contenido_exitoso = gestor_workspace.obtener_contenido_actual()

        else:
            logger.warning(f"🚫 Proceso finalizado tras alcanzar el máximo de {self.config.max_iteraciones} iteraciones.")
            gestor_workspace.restaurar_workspace_desde_contenido(self.ultimo_contenido_exitoso)

        self._guardar_resultados_exitosos(gestor_workspace)
        self._escribir_reporte_correcciones()
        
        logger.info("--- 📦 El workspace temporal se ha mantenido para depuración en la ruta: " + str(gestor_workspace.workspace_path))
        # gestor_workspace.destruir()


# ============================================================================
# 5. PUNTO DE ENTRADA
# ============================================================================

if __name__ == "__main__":
    try:
        depurador = DepuradorAutonomo()
        depurador.depurar_hasta_exito()
    except (ValueError, DependenciasFaltantesError) as e:
        logger.critical(f"❌ ERROR CONTROLADO: {e}")
    except Exception as e:
        logger.critical(f"❌ Ocurrió un error fatal no controlado: {e}", exc_info=True)
    finally:
        logger.info("\n🎉 Proceso completado.")