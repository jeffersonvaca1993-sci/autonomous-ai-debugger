import sys
import subprocess
import importlib.util
from pathlib import Path
import datetime
import toml

def verificar_dependencias(lista_paquetes: list) -> bool:
    """
    Verifica si los paquetes requeridos están instalados e intenta instalarlos si faltan.
    """
    print("Verificando dependencias...")
    todas_ok = True
    for paquete in lista_paquetes:
        # GitPython es un caso especial, el módulo se llama 'git'
        nombre_modulo = 'git' if paquete == 'GitPython' else paquete
        print(f"  - Verificando '{paquete}'...", end="", flush=True)
        
        spec = importlib.util.find_spec(nombre_modulo)
        if spec is not None:
            print(" ya instalado.")
        else:
            print(" no encontrado. Instalando...")
            try:
                # Instala el paquete usando pip de forma silenciosa.
                subprocess.run(
                    [sys.executable, "-m", "pip", "install", "--quiet", paquete],
                    check=True,
                    capture_output=True,
                    text=True,
                    encoding='utf-8'
                )
                print(f"    ✅ '{paquete}' instalado correctamente.")
            except subprocess.CalledProcessError as e:
                print(f"    ❌ ERROR: No se pudo instalar '{paquete}'.")
                print(f"    Detalle: {e.stderr}")
                todas_ok = False
    return todas_ok

def verificar_directorios_y_archivos(elementos: list) -> bool:
    """
    Verifica si los directorios y archivos indispensables existen.
    Si 'proyecto_latex' o 'secrets.toml' no existen, los crea e instruye al usuario.
    """
    print("\nVerificando archivos y directorios críticos...")
    todo_listo_para_ejecutar = True
    for elemento in elementos:
        ruta = Path(elemento)
        tipo = "directorio" if not ruta.suffix else "archivo"
        print(f"  - Verificando {tipo} '{elemento}'...", end="", flush=True)
        
        if not ruta.exists():
            # Caso especial para 'proyecto_latex'
            if elemento == 'proyecto_latex':
                print(" no encontrado. Creándolo ahora...")
                try:
                    ruta.mkdir()
                    print(f"    ✅ Directorio '{elemento}' creado.")
                    print("\n========================= ACCIÓN REQUERIDA =========================")
                    print(f"    Por favor, coloca los archivos de tu proyecto LaTeX")
                    print(f"    dentro de la carpeta '{elemento}' que acabamos de crear.")
                    print(f"    Luego, vuelve a ejecutar este lanzador.")
                    print("====================================================================")
                    # No podemos continuar, el directorio está vacío.
                    todo_listo_para_ejecutar = False
                except Exception as e:
                    print(f"\n    ❌ ERROR: No se pudo crear el directorio '{elemento}'.")
                    print(f"    Detalle: {e}")
                    todo_listo_para_ejecutar = False
            # Caso especial para 'secrets.toml'
            elif elemento == 'secrets.toml':
                print(" no encontrado. Creando plantilla...")
                try:
                    config_path = Path('config.toml')
                    if not config_path.exists():
                        print(f"\n    ❌ ERROR: 'config.toml' no encontrado. No se puede generar '{elemento}'.")
                        todo_listo_para_ejecutar = False
                        continue

                    with open(config_path, 'r', encoding='utf-8') as f:
                        config_data = toml.load(f)
                    
                    proveedores = config_data.get('proveedores', {})
                    claves_secretas = [v['clave_secreto'] for v in proveedores.values() if 'clave_secreto' in v]
                    
                    if not claves_secretas:
                        print(f"\n    ❌ ERROR: No se definieron proveedores con 'clave_secreto' en 'config.toml'.")
                        todo_listo_para_ejecutar = False
                        continue

                    opciones_validas = ", ".join(f"[{k}]" for k in claves_secretas)
                    contenido_secrets = (
                        f"# Este es un archivo de plantilla para tus claves de API (secrets).\n"
                        f"# Por favor, añade al menos una clave de API para que la IA funcione.\n\n"
                        f"# Las secciones válidas, como [GEMINI_API_KEY], se definen en 'config.toml'.\n"
                        f"# Tus opciones válidas son: {opciones_validas}\n\n"
                        f"# Si no tienes una clave, la funcionalidad de IA será limitada o nula.\n\n"
                        f"# --- Ejemplo de Configuración ---\n"
                        f"[{claves_secretas[0]}]\n"
                        f'clave = "remplaza_tu_clave_aqui"\n'
                    )

                    with open(ruta, 'w', encoding='utf-8') as f:
                        f.write(contenido_secrets)
                        
                    print(f"    ✅ Archivo de plantilla '{elemento}' creado.")
                    print("\n========================= ACCIÓN REQUERIDA =========================")
                    print(f"    El archivo '{elemento}' no existía y se ha creado una plantilla.")
                    print(f"    Por favor, edita '{elemento}' y añade al menos una clave de API.")
                    print(f"    Luego, vuelve a ejecutar este lanzador.")
                    print("====================================================================")
                    todo_listo_para_ejecutar = False
                except Exception as e:
                    print(f"\n    ❌ ERROR: No se pudo crear el archivo de plantilla '{elemento}'.")
                    print(f"    Detalle: {e}")
                    todo_listo_para_ejecutar = False
            else:
                # Para otros archivos críticos, es un error fatal.
                print(" ¡NO ENCONTRADO!")
                print(f"    ❌ ERROR: El {tipo} indispensable '{elemento}' no existe.")
                todo_listo_para_ejecutar = False
        else:
            print(" encontrado.")
            
    return todo_listo_para_ejecutar

def ejecutar_script_principal(nombre_script: str, archivo_log: str) -> bool:
    """
    Ejecuta el script principal, mostrando la salida en tiempo real y guardándola en un log.
    """
    print("\n-------------------------------------------------")
    print(f" 🚀 EJECUTANDO EL SCRIPT PRINCIPAL: {nombre_script}")
    print("-------------------------------------------------")

    try:
        # Asegurarse de que el directorio de logs exista antes de intentar escribir el reporte.
        ruta_log = Path(archivo_log)
        directorio_log = ruta_log.parent
        if not directorio_log.exists():
            print(f"ADVERTENCIA: El directorio de logs '{directorio_log}' no existe. Se creará automáticamente.")
            directorio_log.mkdir(parents=True, exist_ok=True)

        with open(archivo_log, 'w', encoding='utf-8') as f:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"--- Inicio del Log: {timestamp} ---\n\n")
            
            # Convierte la ruta del script a un nombre de módulo (p. ej., "dir/main.py" -> "dir.main")
            module_name = nombre_script.replace('.py', '').replace('/', '.').replace('\\', '.')
            
            # Usamos Popen para capturar la salida en tiempo real, ejecutando como un módulo.
            proceso = subprocess.Popen(
                [sys.executable, "-m", module_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding='utf-8',
                bufsize=1  # Modo de buffer por línea.
            )

            # Leemos y mostramos cada línea a medida que se genera.
            for linea in proceso.stdout:
                print(linea, end='')
                f.write(linea)
            
            proceso.wait()
            
            f.write(f"\n\n--- Fin del Log ---")
            
            return proceso.returncode == 0
            
    except Exception as e:
        print(f"\n❌ ERROR FATAL al intentar ejecutar '{nombre_script}': {e}")
        return False

def main():
    """
    Función principal que orquesta el proceso de arranque.
    """
    print("--- 🤖 Iniciando Verificación del Entorno 🤖 ---")

    # Definir dependencias, directorios y archivos necesarios.
    DEPENDENCIAS = ['requests', 'toml', 'GitPython']
    ARCHIVOS_Y_DIRS_CRITICOS = ['proyecto_latex', 'config.toml', 'secrets.toml']
    SCRIPT_PRINCIPAL = 'depurador_autonomo/main.py'
    REPORTE_FINAL = 'logs_y_reportes/reporte_ejecucion.md'

    if not verificar_dependencias(DEPENDENCIAS):
        print("\n========================= ERROR DE ENTORNO =========================")
        print("  Fallo en la instalación de dependencias. No se puede continuar.")
        print("====================================================================")
        sys.exit(1)

    if not verificar_directorios_y_archivos(ARCHIVOS_Y_DIRS_CRITICOS):
        # Si la función devuelve False, es porque o falló o requiere acción del usuario.
        # El mensaje específico ya fue impreso, así que solo salimos.
        sys.exit(1)
        
    print("\n✅ Entorno verificado correctamente.")

    if not ejecutar_script_principal(SCRIPT_PRINCIPAL, REPORTE_FINAL):
        print("\n========================= FALLO EN EJECUCION =========================")
        print(f"  El script principal '{SCRIPT_PRINCIPAL}' terminó con errores.")
        print(f"  El log completo se ha guardado en '{REPORTE_FINAL}'.")
        print("====================================================================")
        sys.exit(1)
    
    print("\n========================= EJECUCION EXITOSA =========================")
    print(f"  🎉 Proceso finalizado sin errores.")
    print(f"  El log completo se ha guardado en '{REPORTE_FINAL}'.")
    print("=====================================================================")

if __name__ == "__main__":
    main() 