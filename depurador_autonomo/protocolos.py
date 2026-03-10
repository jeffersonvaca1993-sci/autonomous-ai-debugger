# -*- coding: utf-8 -*-
"""
Módulo de Protocolos y Contratos de Datos.

Este archivo es el corazón de la arquitectura de la aplicación. Actúa como un
archivo de "cabecera" o "contrato", definiendo todas las estructuras de datos
compartidas (TypedDicts), los vocabularios controlados (Literals) y las
excepciones personalizadas.

Al centralizar estas definiciones, nos aseguramos de que todos los componentes
(Orquestador, Clientes de IA, etc.) hablen el mismo "idioma", garantizando la
integridad y consistencia de los datos que fluyen a través del sistema.
Este módulo no contiene lógica de implementación y solo depende de las
librerías estándar de Python.
"""

from typing import Dict, List, Optional, TypedDict, Literal

# ============================================================================
# 1. Definiciones de Tipos Básicos
# ============================================================================

class Archivo(TypedDict):
    """
    Representa un único archivo del proyecto con su ruta y contenido.
    Es la unidad básica para manejar el código fuente.
    """
    ruta: str         # Ruta relativa del archivo desde la raíz del proyecto (ej. "secciones/capitulo1.tex").
    contenido: str    # Contenido completo del archivo como un string.
    descripcion: Optional[str]  # Metadatos opcionales.

ConjuntoDeArchivos = List[Archivo]


# ============================================================================
# 2. Vocabulario Controlado (Literals)
# ============================================================================

TipoDeAccion = Literal[
    "modificar_bloque",
    "NO_REQUIERE_ACCION"
]
"""Define las únicas operaciones que la IA puede solicitar al Orquestador."""


TipoDeEvaluacion = Literal[
    "PROGRESO",              # El último cambio solucionó un error.
    "REGRESION",             # El último cambio introdujo un error peor.
    "ESTANCAMIENTO",         # El último cambio no alteró el error principal.
    "PRIMERA_ITERACION"      # Estado inicial para la primera llamada a la IA.
]
"""Define el juicio que emite la IA sobre el resultado de la última iteración."""


TipoDeErrorCliente = Literal["ERROR_API", "ERROR_PROCESAMIENTO_JSON"]
"""Define los tipos de errores internos que un cliente de IA puede reportar."""


# ============================================================================
# 3. Contratos de Datos Principales
# ============================================================================

class Accion(TypedDict):
    """
    Define la estructura de una única instrucción ejecutable dentro de un Plan.
    Es la unidad atómica de trabajo que el Orquestador debe ejecutar.
    """
    tipo_accion: TipoDeAccion      # El tipo de operación que la IA solicita.
    explicacion: Optional[str]     # Explicación de la IA para la corrección (para 'modificar_bloque').
    archivo: Optional[str]         # Archivo objetivo para la modificación.
    linea_inicio: Optional[int]    # Línea inicial del bloque a modificar.
    linea_fin: Optional[int]       # Línea final del bloque a modificar.
    nuevo_contenido: Optional[str] # El nuevo código que reemplazará el bloque.
    motivo: Optional[str]          # Motivo para las acciones de finalización.


class Plan(TypedDict):
    """
    Representa el objeto de respuesta completo, estructurado y validado de la IA.
    Es el resultado final que devuelve el Cliente de IA al Orquestador.
    """
    evaluacion: TipoDeEvaluacion  # El juicio de la IA sobre la iteración anterior.
    acciones: List[Accion]        # La lista de acciones a ejecutar para la siguiente iteración.
    nota_resumen_ia: Optional[str] # Un resumen o pensamiento en lenguaje natural de la IA sobre su plan.


class ContextoEstrategia(TypedDict):
    """
    Define el paquete completo de información que el Orquestador envía al
    Cliente de IA en cada ciclo de depuración. Contiene todo lo que la IA
    necesita para tomar una decisión informada.
    """
    iteracion: int                  # El número del ciclo de depuración actual (empieza en 1).
    archivo_principal: Archivo      # El archivo .tex principal del proyecto.
    log_principal: Optional[Archivo]# El contenido del .log de la última compilación.
    log_anterior: Optional[str]     # El contenido del .log del último estado bueno conocido.
    archivos_adicionales: Optional[ConjuntoDeArchivos] # El resto de archivos .tex del proyecto.
    notas_adicionales: Optional[str] # Campo para futuras expansiones (ej. notas del usuario).


class ErrorCliente(TypedDict):
    """
    Representa un error estructurado devuelto por el cliente de IA.
    """
    tipo_error: TipoDeErrorCliente
    detalle: str


# ============================================================================
# 4. Excepciones Personalizadas
# ============================================================================

class DependenciasFaltantesError(Exception):
    """
    Excepción que se levanta cuando el GestorWorkspace detecta una directiva
    \\input{} o \\include{} que apunta a un archivo .tex no encontrado en el disco.
    """
    pass