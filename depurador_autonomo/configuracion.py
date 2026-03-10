"""Módulo para la clase Configuracion, que carga los archivos .toml."""
import logging
import toml
from typing import Dict

logger = logging.getLogger(__name__)


class Configuracion:
    """Carga y valida la configuración desde los archivos TOML."""
    def __init__(self):
        self.config = self._cargar_archivo_toml('config.toml', critico=True)
        self.secrets = self._cargar_archivo_toml('secrets.toml', critico=False)

    def _cargar_archivo_toml(self, nombre_archivo: str, critico: bool) -> Dict:
        """Carga un archivo TOML y maneja errores de forma explícita."""
        try:
            with open(nombre_archivo, 'r', encoding='utf-8') as f:
                return toml.load(f)
        except FileNotFoundError:
            if critico:
                raise ValueError(f"El archivo de configuración esencial '{nombre_archivo}' no se encontró.")
            logger.warning(f"No se encontró el archivo opcional '{nombre_archivo}'. Se continuará sin él.")
            return {}
        except Exception as e:
            # Captura errores de sintaxis en el archivo TOML
            error_msg = (
                f"Error de sintaxis en el archivo '{nombre_archivo}'. El programa no puede continuar sin una configuración válida.\n"
                f"Por favor, revisa que el archivo no tenga claves con valores vacíos (como 'clave = ') o errores de formato.\n"
                f"  Detalle técnico del error: {e}"
            )
            raise ValueError(error_msg)
