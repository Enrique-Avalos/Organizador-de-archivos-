"""
Organizador de archivos version #2.py - con vigilancia en tiempo real (watchdog)
----------------------------------------------------------------------------------
Segunda versión agrega monitoreo continuo de la carpeta usando
la librería 'watchdog', de modo que cada archivo nuevo se organiza de forma
automática sin necesidad de ejecutar el script manualmente.
------------------------------------------------------------------------------
Mejoras respecto a la version #1:
- Vigilancia en tiempo real con watchdog.
- Pequeña pausa antes de mover para esperar que la descarga termine.
-----------------------------------------------------------------------
Limitaciones que aún persisten:
- Sin manejo de duplicados (sobreescritura silenciosa).
- Sin log de operaciones.
- Las extensiones siguen hardcodeadas en el código.
-------------------------------------------------------
Instalación de dependencia:
pip install watchdog
Instalación dependencia para un entorno virtual:
python -m pip install watchdog

"""

import os
import time
import shutil
import logging
from pathlib import Path
from plyer import notification
from tqdm import tqdm
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

logging.basicConfig(filename='organizador.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')
logging.info('El script ha iniciado la organización.')


# ── Configuración de categorías ───────────────────────────────────────────────
# En v3 esto se leerá desde config.json para permitir personalización.
EXTENSIONES = {
    'Imagenes':             ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff'],
    'Documentos':           ['.pdf', '.docx', '.txt', '.xlsx', '.pptx', '.doc'],
    'Videos':               ['.mp4', '.avi', '.mkv', '.mov', '.flv'],
    'Musica':               ['.mp3', '.wav', '.aac', '.flac', '.ogg'],
    'Codigo':               ['.py', '.js', '.html', '.css', '.java'],
    'Archivos_comprimidos': ['.zip', '.rar', '.tar', '.gz', '.7z'],
    'Ejecutables':          ['.exe', '.msi', '.bat', '.cmd', '.sh', '.ps1', '.vbs'],
    'Sin_categoria':        [],
}

# Tiempo de espera (segundos) para asegurarse de que la descarga terminó
# antes de intentar mover el archivo.
ESPERA_DESCARGA = 2

def organizar_archivos(ruta_origen):
    """
    Revisa la carpeta indicada y mueve cada archivo a su subcarpeta de categoría.
    Los archivos con extensiones desconocidas se ignoran en esta versión.

    Args:
        ruta_origen (str | Path): Carpeta a organizar.
    """
    ruta_origen = Path(ruta_origen)

    # Asegurar que existan las carpetas de destino.
    for categoria in EXTENSIONES.keys():
        (ruta_origen / categoria).mkdir(exist_ok=True)

    archivos = [a for a in os.listdir(ruta_origen) if (ruta_origen / a).is_file()]
    movidos_ejecutables = 0

    for archivo in tqdm(archivos, desc='Organizando descargas'):
        ruta_completa = ruta_origen / archivo
        print(f'🔍 Analizando: {archivo}...')

        extension = ruta_completa.suffix.lower()
        movido = False

        for categoria, exts in EXTENSIONES.items():
            if extension in exts:
                destino = ruta_origen / categoria / archivo
                try:
                    shutil.move(str(ruta_completa), str(destino))
                    print(f'✅ Movido: {archivo} -> {categoria}/')
                    logging.info('Movido: %s -> %s', archivo, categoria)
                except Exception as e:
                    print(f'[ERROR] No se pudo mover {archivo}: {e}')
                    logging.error('No se pudo mover %s: %s', archivo, e)
                movido = True
                if categoria == 'ejecutables':
                    movidos_ejecutables += 1
                break

        if not movido:
            destino = ruta_origen / 'sin_categoria' / archivo
            try:
                shutil.move(str(ruta_completa), str(destino))
                print(f'✅ Movido: {archivo} -> sin_categoria/')
                logging.info('Movido: %s -> sin_categoria', archivo)
            except Exception as e:
                print(f'[ERROR] No se pudo mover {archivo} a sin_categoria: {e}')
                logging.error('No se pudo mover %s a sin_categoria: %s', archivo, e)

        time.sleep(0.05)

    if movidos_ejecutables > 0:
        mensaje = f'¡He terminado de organizar tus ejecutables! ({movidos_ejecutables} movidos)'
    else:
        mensaje = '✨ Proceso terminado con éxito.'

    notification.notify(
        title='Organizador de Archivos',
        message=mensaje,
        app_name='Mi Script de Python'
    )
    logging.info('Notificación enviada: %s', mensaje)


# ── Manejador de eventos watchdog ─────────────────────────────────────────────

class ManejadorArchivos(FileSystemEventHandler):
    """
    Responde a los eventos del sistema de archivos detectados por watchdog.
    Solo reacciona a la creación de archivos nuevos (on_created).
    """

    def __init__(self, ruta_origen):
        """
        Args:
            ruta_origen (str | Path): Carpeta que se va a vigilar y organizar.
        """
        self.ruta_origen = ruta_origen

    def on_created(self, event):
        """
        Se ejecuta automáticamente cada vez que se crea un archivo nuevo
        en la carpeta vigilada.

        Args:
            event: Objeto de evento de watchdog con información del archivo.
        """
        if event.is_directory:
            return  # Ignorar creación de directorios.

        print(f'\n[NUEVO] Archivo detectado: {Path(event.src_path).name}')

        # Esperar a que el archivo termine de descargarse/copiarse por completo.
        time.sleep(ESPERA_DESCARGA)

        organizar_archivos(self.ruta_origen)


# ── Funciones auxiliares ──────────────────────────────────────────────────────

def listar_unidades_removibles():
    """Devuelve una lista de rutas de unidades USB detectadas en Windows."""
    if os.name != 'nt':
        return []

    import ctypes
    DRIVE_REMOVABLE = 2
    GetDriveType = ctypes.windll.kernel32.GetDriveTypeW
    unidades = []

    for letra in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
        ruta = f'{letra}:\\'
        if os.path.exists(ruta) and GetDriveType(ruta) == DRIVE_REMOVABLE:
            unidades.append(ruta)

    return unidades


# ── Punto de entrada ──────────────────────────────────────────────────────────

def iniciar_vigilancia(ruta):
    """
    Inicia el observador de watchdog sobre la carpeta indicada.
    Mantiene el programa corriendo hasta que el usuario presione Ctrl+C.

    Args:
        ruta (str): Ruta de la carpeta a vigilar.
    """
    ruta = Path(ruta).resolve()

    if not ruta.exists():
        print(f'[ERROR] La ruta no existe: {ruta}')
        return

    organizar_archivos(ruta)
    print('[OK] Archivos existentes organizados.')
    logging.info('Archivos existentes organizados en %s', ruta)

    manejador = ManejadorArchivos(ruta)
    observador = Observer()
    observador.schedule(manejador, path=str(ruta), recursive=False)
    observador.start()

    print(f'Vigilando: {ruta}')
    print('Presiona Ctrl+C para detener.\n')

    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        print('\nDeteniendo vigilancia...')
        observador.stop()

    observador.join()
    print('Listo.')


if __name__ == '__main__':
    ruta = ''
    usb_drives = listar_unidades_removibles()

    if usb_drives:
        print('Unidades USB detectadas:')
        for index, unidad in enumerate(usb_drives, start=1):
            print(f'  {index}. {unidad}')

        seleccion = input('Selecciona una unidad USB por número o escribe otra ruta: ').strip()
        if seleccion.isdigit() and 1 <= int(seleccion) <= len(usb_drives):
            ruta = usb_drives[int(seleccion) - 1]
        else:
            ruta = seleccion

    if not ruta:
        ruta = input("Ingresa la ruta de la carpeta a vigilar: ").strip()

    iniciar_vigilancia(ruta)