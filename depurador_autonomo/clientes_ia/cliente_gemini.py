from ..protocolos import *
from .cliente_base import ClienteIA
import requests
from typing import Optional, Tuple, Union
import logging
import re
import requests
from abc import ABC, abstractmethod
from typing import Optional

logger = logging.getLogger(__name__)

class ClienteGemini(ClienteIA):
    """Implementación específica para interactuar con la API de Google Gemini."""
    def __init__(self, clave_api: str, nombre_modelo: str, max_log_size: int):
        super().__init__(clave_api, max_log_size)
        self.nombre_modelo = nombre_modelo
        self.api_url_base = f"https://generativelanguage.googleapis.com/v1beta/models/{self.nombre_modelo}:generateContent"

    def obtener_plan_holistico_avanzado(self, contexto: ContextoEstrategia) -> Optional[Union[Tuple[Plan, int], ErrorCliente]]:
        """
        Estrategia holística avanzada y aislada para Gemini.
        Clonada de la clase base para permitir optimizaciones futuras.
        """
        self.logger.info(f"Starting ADVANCED holistic strategy with client: {self.__class__.__name__}")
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

    def _llamar_api_especifica(self, prompt: str) -> Optional[str]:
        url_con_clave = f"{self.api_url_base}?key={self.clave_api}"
        cuerpo_json = {"contents": [{"parts": [{"text": prompt}]}]}
        response = requests.post(url_con_clave, headers={"Content-Type": "application/json"}, json=cuerpo_json, timeout=180)
        if not response.ok:
            self.logger.error(f"Error en la llamada a Gemini. URL (redactada): {self.api_url_base}?key=[REDACTED]")
        response.raise_for_status()
        return response.json()['candidates'][0]['content']['parts'][0]['text']


class ClienteOpenAI(ClienteIA):
    """Implementación de marcador de posición para OpenAI."""
    def __init__(self, clave_api: str, nombre_modelo: str, max_log_size: int):
        super().__init__(clave_api, max_log_size)
        self.nombre_modelo = nombre_modelo

    def _llamar_api_especifica(self, prompt: str) -> Optional[str]:
        self.logger.warning(f"El cliente para OpenAI ({self.nombre_modelo}) no está implementado. Saltando.")
        return None

class ClienteAnthropic(ClienteIA):
    """Implementación de marcador de posición para Anthropic."""
    def __init__(self, clave_api: str, nombre_modelo: str, max_log_size: int):
        super().__init__(clave_api, max_log_size)
        self.nombre_modelo = nombre_modelo

    def _llamar_api_especifica(self, prompt: str) -> Optional[str]:
        self.logger.warning(f"El cliente para Anthropic ({self.nombre_modelo}) no está implementado. Saltando.")
        return None