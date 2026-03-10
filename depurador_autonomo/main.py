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
import requests
from pathlib import Path
from typing import Dict, List, Optional, Any, Set, TypedDict, Literal
from abc import ABC, abstractmethod
from datetime import datetime
from .compilador import CompiladorLatex
from .protocolos import *
from .gestor_archivos import GestorWorkspace
from .clientes_ia.cliente_gemini import ClienteGemini, ClienteOpenAI, ClienteAnthropic
from .clientes_ia.cliente_base import ClienteIA 
from .configuracion import Configuracion
import json


# --- Carga de GitPython de forma segura ---
try:
    import git
    GITPYTHON_DISPONIBLE = True
except ImportError:
    GITPYTHON_DISPONIBLE = False

# --- No se cargan variables de entorno, se usa TOML ---

# --- CONFIGURACIÓN DE LOGS ---
root_logger = logging.getLogger()
if root_logger.hasHandlers():
    root_logger.handlers.clear()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs_y_reportes/depurador_autonomo.md', mode='w', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

ia_logger = logging.getLogger('ia_interactions')
if ia_logger.hasHandlers():
    ia_logger.handlers.clear()
ia_logger.setLevel(logging.DEBUG)
ia_handler = logging.FileHandler('logs_y_reportes/ia_interactions.md', mode='w', encoding='utf-8')
ia_formatter = logging.Formatter('%(asctime)s - %(message)s')
ia_handler.setFormatter(ia_formatter)
ia_logger.addHandler(ia_handler)
ia_logger.propagate = False
ia_logger.info("Inicio del registro de interacciones con la IA.")



class DepuradorAutonomo:
    """Orquesta el ciclo de depuración completo, gestionando versiones y rollbacks."""
    def __init__(self):
        config_loader = Configuracion()
        self.config = config_loader.config
        self.secrets = config_loader.secrets
        self.directorio_trabajo = Path.cwd()
        self.cliente_ia: Optional[ClienteIA] = None
        self.current_provider_name: Optional[str] = None
        
        # --- NUEVAS CONFIGURACIONES Y CONTADORES ---
        self.orden_proveedores = self.config['seleccion_ia'].get('orden_automatico', [])
        self.max_llamadas_globales = self.config['limites'].get('max_llamadas_globales', 10)
        self.contador_llamadas_api = 0
        # --- NUEVO: Límites por proveedor ---
        self.contador_llamadas_proveedor_actual = 0
        self.max_llamadas_proveedor_actual = 5 # Valor por defecto

        # --- NUEVA CONFIGURACIÓN DE ESTRATEGIAS Y PROVEEDORES ---
        self.metodos_elegidos: List[str] = [] # Se inicializa vacío, se carga dinámicamente
        self.proveedor_actual_idx = 0
        self.metodo_actual_idx = 0

        # Usar la configuración general para el resto de los parámetros
        self.archivo_principal_cfg = self.config['general']['archivo_principal']
        self.compilador_cfg = self.config['general']['compilador']
        self.max_iteraciones_cfg = self.config['general']['max_iteraciones']
        self.max_log_size_cfg = self.config['general']['max_log_size']

        self.corrections_log: List[Dict[str, Any]] = []
        self.ultimo_contenido_exitoso: Dict[str, str] = {}

    def _inicializar_cliente_ia(self, proveedores_a_intentar: List[str]) -> bool:
        """
        Intenta inicializar un cliente de IA a partir de una lista de proveedores.
        Devuelve True si tiene éxito, False en caso contrario.
        """
        CLIENTE_MAP = {
            "gemini": ClienteGemini,
            "openai": ClienteOpenAI,
            "anthropic": ClienteAnthropic
        }

        for provider_name in proveedores_a_intentar:
            if provider_name not in self.config.get('proveedores', {}):
                logger.warning(f"Configuración para el proveedor '{provider_name}' no encontrada en config.toml. Saltando.")
                continue

            provider_config = self.config['proveedores'][provider_name]
            secret_key_name = provider_config['clave_secreto']
            api_key = self.secrets.get(secret_key_name, {}).get('clave')

            if api_key:
                ClienteClase = CLIENTE_MAP.get(provider_name)
                if ClienteClase:
                    logger.info(f"Intentando inicializar cliente para '{provider_name}'.")
                    self.cliente_ia = ClienteClase(
                        clave_api=api_key,
                        nombre_modelo=provider_config['nombre_modelo'],
                        max_log_size=self.config['general']['max_log_size']
                    )
                    # --- CORRECCIÓN CLAVE ---
                    # Cargar las estrategias y límites específicos del proveedor
                    self.metodos_elegidos = provider_config.get('metodos_Elegidos', ["holistico"])
                    self.max_llamadas_proveedor_actual = provider_config.get('Maximosllamados', 5)
                    self.contador_llamadas_proveedor_actual = 0 # Reiniciar contador
                    self.current_provider_name = provider_name
                    logger.info(f"✅ Cliente '{provider_name}' inicializado. Estrategias: {self.metodos_elegidos}. Límite de llamadas: {self.max_llamadas_proveedor_actual}")
                    return True
                else:
                    logger.warning(f"No se encontró una clase de cliente para '{provider_name}'. Saltando.")
            else:
                logger.warning(f"ADVERTENCIA: No se encontró la clave de API '{secret_key_name}' en secrets.toml. Se saltará el proveedor '{provider_name}'.")
        
        self.cliente_ia = None
        self.current_provider_name = None
        return False

    def _intentar_failover_proveedor(self) -> bool:
        """
        Intenta cambiar al siguiente proveedor de IA de la lista de orden.
        Si tiene éxito, reinicia el índice de estrategias para el nuevo proveedor.
        Devuelve True si el cambio fue exitoso, False si no hay más proveedores.
        """
        logger.warning(f"🚨 Intentando failover a un nuevo proveedor...")
        
        self.proveedor_actual_idx += 1
        if self.proveedor_actual_idx < len(self.orden_proveedores):
            siguiente_proveedor = self.orden_proveedores[self.proveedor_actual_idx]
            logger.info(f"Cambiando al proveedor: '{siguiente_proveedor}'.")
            
            # Reiniciar el índice de métodos para el nuevo proveedor
            self.metodo_actual_idx = 0
            
            # Intentar inicializar solo el siguiente proveedor
            if self._inicializar_cliente_ia([siguiente_proveedor]):
                return True
        
        logger.error("🚫 No quedan más proveedores en la lista de failover.")
        return False

    def _intentar_siguiente_estrategia(self) -> bool:
        """
        Intenta cambiar a la siguiente estrategia para el proveedor actual.
        Devuelve True si hay una nueva estrategia, False si se agotaron.
        """
        logger.warning(f"La estrategia actual '{self.metodos_elegidos[self.metodo_actual_idx]}' ha resultado en estancamiento. Intentando cambiar de estrategia.")
        
        self.metodo_actual_idx += 1
        if self.metodo_actual_idx < len(self.metodos_elegidos):
            siguiente_metodo = self.metodos_elegidos[self.metodo_actual_idx]
            logger.info(f"✅ Cambiando a la siguiente estrategia: '{siguiente_metodo}'.")
            return True
        else:
            logger.warning(f"🚫 Se agotaron las estrategias para el proveedor '{self.current_provider_name}'.")
            return False

    def _obtener_siguiente_plan(self, contexto: ContextoEstrategia) -> Optional[Plan]:
        """
        Intenta obtener un plan de la IA. Gestiona reintentos por formato JSON.
        Devuelve un Plan si tiene éxito, o None si falla (error de API, JSON persistente, límite de llamadas).
        """
        if not self.cliente_ia:
            logger.error("No hay un cliente de IA inicializado para obtener un plan.")
            return None

        # --- Verificación de Límites (Global y por Proveedor) ---
        if self.contador_llamadas_api >= self.max_llamadas_globales:
            logger.error(f"🚫 Límite global de {self.max_llamadas_globales} llamadas a la API alcanzado. Abortando.")
            return None
        if self.contador_llamadas_proveedor_actual >= self.max_llamadas_proveedor_actual:
            logger.warning(f"🚨 Límite de {self.max_llamadas_proveedor_actual} llamadas alcanzado para el proveedor '{self.current_provider_name}'.")
            return None # Señal para que el bucle principal intente un failover.

        nombre_metodo = self.metodos_elegidos[self.metodo_actual_idx]
        nombre_metodo_completo = f"obtener_plan_{nombre_metodo}" if not nombre_metodo.startswith("obtener_plan_") else nombre_metodo
        metodo_a_llamar = getattr(self.cliente_ia, nombre_metodo_completo, None)

        if not metodo_a_llamar:
            logger.error(f"La estrategia '{nombre_metodo}' (método: '{nombre_metodo_completo}') no está implementada en el cliente '{self.current_provider_name}'.")
            return None

        # --- Lógica de reintentos por error de formato ---
        max_reintentos_formato = 2
        for intento in range(max_reintentos_formato):
            logger.info(f"--- 📞 Llamada a la API #{self.contador_llamadas_api + 1}/{self.max_llamadas_globales} (Proveedor: #{self.contador_llamadas_proveedor_actual + 1}/{self.max_llamadas_proveedor_actual}) ---")
            logger.info(f"Proveedor: '{self.current_provider_name}', Estrategia: '{nombre_metodo}', Intento de formato: {intento + 1}")
            
            self.contador_llamadas_api += 1
            self.contador_llamadas_proveedor_actual += 1

            try:
                # La llamada a la API puede devolver un Plan o un ApiError (si está implementado)
                resultado_plan = metodo_a_llamar(contexto)

                if resultado_plan is None: # Error no recuperable devuelto por el cliente
                    logger.error(f"La llamada a la API con la estrategia '{nombre_metodo}' falló de forma crítica (error de red/auth).")
                    return None
                
                # --- VERIFICACIÓN DE CONTRATO ---
                if not isinstance(resultado_plan, dict) or "evaluacion" not in resultado_plan or "acciones" not in resultado_plan:
                   logger.warning(f"Violación de contrato: la respuesta no es un Plan válido. Intento {intento + 1}/{max_reintentos_formato}.")
                   # Consideramos la violación de contrato como un error de formato y reintentamos
                   continue

                logger.info("✅ Plan recibido y validado sintácticamente.")
                return resultado_plan # Éxito

            except Exception as e:
                logger.warning(f"Error durante la llamada a la API o procesando su respuesta (Intento {intento + 1}/{max_reintentos_formato}): {e}", exc_info=True)
                # Si el error es persistente, se agotará el bucle de reintentos
        
        logger.error(f"La estrategia '{nombre_metodo}' falló persistentemente tras {max_reintentos_formato} intentos.")
        return None # Fallo persistente, señal para cambiar de estrategia/proveedor

    def _log_correccion(self, log_entry: Dict[str, Any]):
        numero_correccion = len(self.corrections_log) + 1
        logger.info(f"✅ Corrección #{numero_correccion} registrada para '{log_entry.get('archivo')}'.")
        self.corrections_log.append({"numero": numero_correccion, **log_entry})

    def _procesar_plan(self, plan: Plan, gestor_workspace: GestorWorkspace) -> bool:
        cambios_realizados = False
        if not plan.get('acciones'): return False

        # --- MEJORA CRÍTICA DE ROBUSTEZ ---
        # Ordenar las acciones en orden descendente de línea de inicio.
        # Esto asegura que las modificaciones en la parte inferior del archivo se apliquen primero,
        # sin afectar los índices de las líneas superiores que aún no han sido procesadas.
        # Se filtran solo las acciones de modificación para el ordenamiento.
        acciones_modificacion = [a for a in plan['acciones'] if a.get("tipo_accion") == "modificar_bloque"]
        acciones_ordenadas = sorted(acciones_modificacion, key=lambda x: x['linea_inicio'], reverse=True)

        for accion in acciones_ordenadas:
            # Ahora el proveedor se obtiene del plan mismo, que lo inyecta el cliente
            proveedor_accion = plan.get('proveedor_usado', self.current_provider_name)
            logger.info(f"🔧 Aplicando y verificando cambio de '{proveedor_accion}': {accion.get('explicacion')}")
            
            # Delegamos toda la lógica al gestor. Este devolverá (original, verificado) o None.
            resultado = gestor_workspace.aplicar_modificacion_bloque(
                accion['archivo'], accion['linea_inicio'],
                accion['linea_fin'], accion['nuevo_contenido']
            )

            if resultado:
                codigo_original, contenido_verificado = resultado
                log_entry = {
                    "proveedor": plan.get('proveedor_usado', self.current_provider_name),
                    "codigo_original": codigo_original,
                    "codigo_corregido": contenido_verificado,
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

        nombre_reporte = "logs_y_reportes/reporte_correcciones.md"
        logger.info(f"📄 Creando o sobrescribiendo el reporte de correcciones: {nombre_reporte}")

        contenido_reporte = f"# Reporte de Correcciones - {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
        contenido_reporte += "Este documento detalla todas las modificaciones de código aplicadas exitosamente por el depurador autónomo.\n\n"

        for log in self.corrections_log:
            contenido_reporte += f"---\n\n### ✅ Corrección #{log['numero']}\n\n"
            lineas = f"{log['linea_inicio']}" if log['linea_inicio'] == log['linea_fin'] else f"{log['linea_inicio']}-{log['linea_fin']}"
            contenido_reporte += f"* **Archivo:** `{log['archivo']}`\n"
            contenido_reporte += f"* **Líneas Modificadas:** {lineas}\n"
            contenido_reporte += f"* **Proveedor de Solución:** `{log.get('proveedor', 'Desconocido')}`\n\n"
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
        # --- Inicialización Pre-Bucle ---
        if not self._inicializar_cliente_ia([self.orden_proveedores[0]]):
            logger.critical("🚫 No se pudo inicializar ningún cliente de IA. Verifica 'secrets.toml' y 'config.toml'. Abortando.")
            return

        directorio_proyecto = self.directorio_trabajo / "proyecto_latex"
        archivo_principal_original = directorio_proyecto / self.archivo_principal_cfg
        if not archivo_principal_original.exists():
            logger.error(f"❌ El archivo principal '{self.archivo_principal_cfg}' no existe en la ruta especificada: {archivo_principal_original.resolve()}")
            return

        gestor_workspace = GestorWorkspace(archivo_principal_original, self.directorio_trabajo)
        
        try:
            ruta_principal_ws = gestor_workspace.crear_y_poblar()
            self.ultimo_contenido_exitoso = gestor_workspace.obtener_contenido_actual()
            logger.info("✅ Snapshot inicial del código guardado.")
        except DependenciasFaltantesError as e:
            logger.critical(f"No se puede continuar.\n{e}")
            return

        compilador = CompiladorLatex(str(gestor_workspace.workspace_path), ruta_principal_ws.name, self.compilador_cfg)
        log_anterior, log_actual = "", compilador.compilar()
        
        # --- BUCLE DE DEPURACIÓN PRINCIPAL ---
        resultado_final = "NO_DEFINIDO"
        for i in range(1, self.max_iteraciones_cfg + 1):
            logger.info(f"\n--- 🌀 INICIO ITERACIÓN DE DEPURACIÓN {i}/{self.max_iteraciones_cfg} 🌀 ---")

            contenido_a_enviar = self.ultimo_contenido_exitoso
            # --- MEJORA: Normalizar contenido para consistencia ---
            # Se normalizan todos los finales de línea a '\n' para evitar confusiones en la IA.
            for ruta, contenido in contenido_a_enviar.items():
                contenido_a_enviar[ruta] = contenido.replace('\r\n', '\n').replace('\r', '\n')
            
            log_actual_normalizado = log_actual.replace('\r\n', '\n').replace('\r', '\n')
            log_anterior_normalizado = log_anterior.replace('\r\n', '\n').replace('\r', '\n')

            archivos_para_ia: ConjuntoDeArchivos = [Archivo(ruta=r, contenido=c, descripcion=None) for r, c in contenido_a_enviar.items()]
            archivo_principal_rel_path = Path(self.archivo_principal_cfg).name
            archivo_principal_ctx = next((f for f in archivos_para_ia if f['ruta'] == archivo_principal_rel_path), None)
            archivos_adicionales_ctx = [f for f in archivos_para_ia if f['ruta'] != archivo_principal_rel_path]
            
            contexto = ContextoEstrategia(iteracion=i, archivo_principal=archivo_principal_ctx,
                                          archivos_adicionales=archivos_adicionales_ctx,
                                          log_principal=Archivo(ruta="compilacion.log", contenido=log_actual_normalizado, descripcion="Log de la compilación más reciente."),
                                          log_anterior=log_anterior_normalizado,
                                          notas_adicionales=None)

            # --- OBTENCIÓN DE PLAN CON LÓGICA DE FAILOVER CENTRALIZADA ---
            plan = self._obtener_siguiente_plan(contexto)
            
            # --- LÓGICA DE FAILOVER PRINCIPAL ---
            if not plan:
                logger.warning("No se pudo obtener un plan válido. Intentando cambiar de estrategia o proveedor.")
                if self._intentar_siguiente_estrategia():
                    continue
                
                if self._intentar_failover_proveedor():
                    continue
                
                logger.error("🚫 Se agotaron todas las estrategias y proveedores. Abortando ciclo de depuración.")
                resultado_final = "ERROR_AGOTADO_PROVEEDORES"
                break

            evaluacion = plan.get("evaluacion")
            logger.info(f"🧠 Evaluación de la IA para esta iteración: {evaluacion}")

            # --- BLOQUE DE DECISIÓN PRINCIPAL BASADO EN EL ESTADO (EVALUACIÓN) ---
            if evaluacion == "REGRESION":
                logger.warning("La IA reporta REGRESION. Reversión al último estado bueno y reintento con la misma estrategia.")
                gestor_workspace.restaurar_workspace_desde_contenido(self.ultimo_contenido_exitoso)
                log_actual = log_anterior
                log_anterior = "NOTA PARA LA IA: El intento de corrección anterior causó una REGRESIÓN y fue revertido. El siguiente log de compilación corresponde al último estado bueno conocido. Por favor, propón una estrategia de solución completamente DIFERENTE a la anterior."
                continue # Saltar al siguiente ciclo inmediatamente

            elif evaluacion == "ESTANCAMIENTO":
                logger.error(f"La IA reporta ESTANCAMIENTO con la estrategia actual.")
                if not self._intentar_siguiente_estrategia():
                    # Si no hay más estrategias, intentar cambiar de proveedor
                    if not self._intentar_failover_proveedor():
                        logger.error("Se agotaron todas las estrategias y proveedores. Abortando.")
                        break # Terminar el bucle de depuración
                continue # Continuar el bucle para reintentar con la nueva estrategia/proveedor

            elif evaluacion == "PROGRESO" or evaluacion == "PRIMERA_ITERACION":
                # Primero, verificamos si la IA cree que ha terminado.
                if any(a.get("tipo_accion") == "NO_REQUIERE_ACCION" for a in plan['acciones']):
                     if not any(a.get("tipo_accion") == "modificar_bloque" for a in plan['acciones']):
                        logger.info("✅ Éxito final. La IA no requiere más acciones y no hay modificaciones pendientes. Problema resuelto.")
                        break # Terminar con éxito

                # Si no, aplicamos las modificaciones.
                logger.info(f"La IA reporta '{evaluacion}'. Se intentarán aplicar las correcciones propuestas.")
                cambios_realizados = self._procesar_plan(plan, gestor_workspace)

                if not cambios_realizados:
                    # Este caso ahora es más específico: PROGRESO fue reportado, pero no se aplicó nada.
                    # Esto puede ocurrir si la IA devuelve una acción de éxito junto con modificaciones que luego fallan,
                    # o si el plan solo contenía la acción de éxito. Ya manejamos el éxito arriba.
                    # Por tanto, si llegamos aquí, es un estado inconsistente.
                    logger.error("La IA reportó progreso, pero el plan no contenía acciones aplicables o válidas. Se considera un estancamiento.")
                    if not self._intentar_siguiente_estrategia():
                        if not self._intentar_failover_proveedor():
                            break
                    continue
                
                # Si los cambios fueron exitosos, actualizamos el estado bueno conocido.
                self.ultimo_contenido_exitoso = gestor_workspace.obtener_contenido_actual()
                logger.info("✅ Snapshot de código actualizado tras un progreso exitoso.")

                # Si después de aplicar cambios, una de las acciones era de éxito, terminamos.
                if any(a.get("tipo_accion") == "NO_REQUIERE_ACCION" for a in plan['acciones']):
                    logger.info("✅ La IA ha aplicado una corrección y considera el problema resuelto en el mismo paso.")
                    break

            else:
                logger.error(f"Evaluación desconocida o no manejada recibida de la IA: '{evaluacion}'. Abortando por seguridad.")
                break

            # --- Preparación para la siguiente iteración (solo si no se hizo break o continue) ---
            log_anterior = log_actual
            log_actual = compilador.compilar()

        # --- FINALIZACIÓN CON RESUMEN ---
        logger.info("\n--- 🏁 RESUMEN DEL CICLO DE DEPURACIÓN 🏁 ---")
        if resultado_final == "NO_DEFINIDO":
            if self.corrections_log:
                logger.info("✅ El proceso terminó con éxito. Se aplicaron correcciones.")
            else:
                logger.info("ℹ️ El proceso terminó sin aplicar correcciones.")
        elif resultado_final == "ERROR_AGOTADO_PROVEEDORES":
            logger.error("❌ El proceso terminó por agotamiento de proveedores y estrategias.")
        else:
            logger.info(f"ℹ️ El proceso terminó con estado: {resultado_final}")

        if self.ultimo_contenido_exitoso and self.corrections_log:
            self._guardar_resultados_exitosos(gestor_workspace)
        
        self._escribir_reporte_correcciones()
        
        # Guardar el log de interacciones de la IA
        ia_logger.info("Fin del registro de interacciones con la IA.")

        if self.config['general'].get('mantener_workspace_temporal', False):
            logger.info(f"--- 📦 El workspace temporal se ha mantenido para depuración en la ruta: {gestor_workspace.workspace_path}")
        else:
            gestor_workspace.destruir()


class MainRunner:
    """Clase para ejecutar el depurador y manejar la configuración inicial."""
    def __init__(self):
        self.directorio_trabajo = Path.cwd()
        self.logs_dir = self.directorio_trabajo / 'logs_y_reportes'
        
        # Crear la carpeta de logs si no existe
        self.logs_dir.mkdir(exist_ok=True)

    def run(self):
        try:
            depurador = DepuradorAutonomo()
            depurador.depurar_hasta_exito()
        except Exception as e:
            logger.critical(f"🚫 Ocurrió un error fatal no controlado: {e}", exc_info=True)
        finally:
            logger.info("\n🎉 Proceso completado.")

if __name__ == "__main__":
    runner = MainRunner()
    runner.run()