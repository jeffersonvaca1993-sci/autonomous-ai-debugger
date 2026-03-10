"""
Módulo autocontenido para la compilación de proyectos LaTeX.

Este módulo proporciona la clase `CompiladorLatex`, que encapsula la lógica
para invocar a un compilador de LaTeX (como pdflatex) en un subproceso,
manejar timeouts y capturar el contenido del archivo de log resultante.
"""

import subprocess
from pathlib import Path
from .protocolos import *
from pathlib import Path


class CompiladorLatex:
    """Compila el proyecto LaTeX."""
    def __init__(self, directorio_compilacion: str, archivo_principal: str, compilador: str):
        self.directorio_compilacion = directorio_compilacion
        self.archivo_principal = archivo_principal
        self.compilador_cmd = compilador
        self.nombre_base = Path(self.archivo_principal).stem

    def compilar(self) -> str:
        """
        Ejecuta el proceso de compilación de LaTeX y devuelve el contenido del log.
        """
        log_path = Path(self.directorio_compilacion) / f"{self.nombre_base}.log"
        try:
            subprocess.run(
                [self.compilador_cmd, '-interaction=nonstopmode', '-file-line-error', self.archivo_principal],
                cwd=self.directorio_compilacion,
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='ignore',
                timeout=60
            )
            return log_path.read_text(encoding='utf-8', errors='ignore') if log_path.exists() else ""
        except subprocess.TimeoutExpired:
            return "Error: Timeout de compilación."
        except Exception as e:
            return f"Error de compilación: {e}" 