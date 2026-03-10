"""Módulo para la clase GestorWorkspace, que maneja el entorno de trabajo."""
import re
import shutil
import logging
from pathlib import Path
from typing import Dict, Set, Optional, Tuple

from .protocolos import * 

logger = logging.getLogger(__name__)

class GestorWorkspace:
    """Gestiona el workspace, valida la integridad del proyecto y aplica cambios."""
    def __init__(self, archivo_principal_original: Path, directorio_trabajo: Path):
        self.directorio_trabajo = directorio_trabajo
        self.archivo_principal_original = archivo_principal_original
        self.workspace_path = self.directorio_trabajo / "logs_y_reportes" / "depurador_workspace"
        self.archivos_en_workspace: Dict[str, Path] = {}

    def _encontrar_todos_los_tex(self) -> tuple[Set[Path], Set[str]]:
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

    def aplicar_modificacion_bloque(self, archivo_rel: str, linea_inicio: int, linea_fin: int, nuevo_contenido: str) -> Optional[Tuple[str, str]]:
        archivo_a_modificar = None
        for ruta_key in self.archivos_en_workspace.keys():
            if ruta_key.endswith(Path(archivo_rel).name):
                archivo_a_modificar = ruta_key
                break
        
        if not archivo_a_modificar:
            logger.error(f"Error al modificar: Archivo '{archivo_rel}' no existe en el workspace.")
            return None

        ruta_abs = self.archivos_en_workspace[archivo_a_modificar]
        try:
            lineas = ruta_abs.read_text(encoding='utf-8').splitlines(keepends=True)
            idx_inicio, idx_fin = linea_inicio - 1, linea_fin - 1

            if not (0 <= idx_inicio < len(lineas) and 0 <= idx_fin < len(lineas)):
                logger.warning(f"Rango de líneas inválido ({linea_inicio}-{linea_fin}) para '{archivo_a_modificar}'. La IA puede haber contado mal. Se omite la acción.")
                return None
            
            # 1. Captura el bloque de código original ANTES de cualquier cambio.
            codigo_original_bloque = ''.join(lineas[idx_inicio : idx_fin + 1])

            # 2. Construye el contenido esperado completo en memoria
            nuevas_lineas = nuevo_contenido.splitlines(keepends=True)
            if nuevas_lineas and not nuevas_lineas[-1].endswith('\n'): nuevas_lineas[-1] += '\n'
            
            lineas[idx_inicio : idx_fin + 1] = nuevas_lineas
            contenido_esperado = ''.join(lineas)
            
            # 3. Escribe el archivo
            ruta_abs.write_text(contenido_esperado, encoding='utf-8')
            
            # 4. Vuelve a leer el archivo del disco para verificar
            contenido_verificado_disco = ruta_abs.read_text(encoding='utf-8')

            # 5. Compara y devuelve el resultado empaquetado
            if contenido_esperado == contenido_verificado_disco:
                logger.info(f"✅ Verificación post-escritura exitosa para '{archivo_a_modificar}'.")
                return (codigo_original_bloque, nuevo_contenido)
            else:
                logger.critical(f"❌ ¡ERROR CRÍTICO DE VERIFICACIÓN! El contenido de '{archivo_a_modificar}' en disco no coincide con lo que se intentó escribir.")
                return None
                
        except Exception as e:
            logger.error(f"Error al aplicar modificación en {archivo_a_modificar}: {e}")
            return None

    def destruir(self):
        if self.workspace_path.exists():
            logger.info(f"--- 🧹 Destruyendo Workspace Temporal: {self.workspace_path} ---")
            shutil.rmtree(self.workspace_path)

