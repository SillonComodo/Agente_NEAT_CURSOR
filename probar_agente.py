"""
probar_agente.py — Controla el cursor real usando el mejor agente entrenado
con NEAT para dirigirse al icono objetivo detectado en pantalla.

Uso:
    python3 probar_agente.py
"""
import os
import sys
import time
import pickle
import subprocess
import cv2
import numpy as np

# Forzar backend X11 para GDK
os.environ['GDK_BACKEND'] = 'x11'
import gi
gi.require_version('Gdk', '3.0')
from gi.repository import Gdk

# 1. Configuración de pantalla y velocidades
ANCHO_PANTALLA = 1920
ALTO_PANTALLA = 1080
VELOCIDAD_MAXIMA = 25.0  # Misma que en env.py
MAX_PASOS = 200

# Inicializar GDK
_display = Gdk.Display.get_default()
if not _display:
    _display = Gdk.Display.open(':0')

def obtener_posicion_mouse():
    """Obtiene las coordenadas (X, Y) reales del cursor."""
    seat = _display.get_default_seat()
    pointer = seat.get_pointer()
    _, x, y = pointer.get_position()
    return int(x), int(y)

def mover_mouse_a(x, y):
    """Mueve físicamente el cursor a las coordenadas (X, Y) usando xdotool."""
    # Asegurar límites de pantalla
    x = max(0, min(ANCHO_PANTALLA - 1, int(x)))
    y = max(0, min(ALTO_PANTALLA - 1, int(y)))
    subprocess.run(["xdotool", "mousemove", str(x), str(y)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def hacer_clic_izquierdo():
    """Hace un clic izquierdo real usando xdotool."""
    subprocess.run(["xdotool", "click", "1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def tomar_screenshot():
    """Toma un screenshot instantáneo en memoria usando GDK."""
    window = Gdk.get_default_root_window()
    width = window.get_width()
    height = window.get_height()
    pb = Gdk.pixbuf_get_from_window(window, 0, 0, width, height)
    ruta_tmp = "/tmp/screenshot_probar.png"
    pb.savev(ruta_tmp, "png", [], [])
    return ruta_tmp

def encontrar_icono(ruta_icono):
    """Busca el icono en la pantalla actual y devuelve sus coordenadas de centro."""
    print("📸 Tomando screenshot de la pantalla...")
    ruta_pantalla = tomar_screenshot()
    
    pantalla = cv2.imread(ruta_pantalla, cv2.IMREAD_GRAYSCALE)
    recorte = cv2.imread(ruta_icono, cv2.IMREAD_GRAYSCALE)
    
    if pantalla is None or recorte is None:
        return None, 0.0

    ancho_recorte, alto_recorte = recorte.shape[::-1]
    resultado = cv2.matchTemplate(pantalla, recorte, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(resultado)

    centro_x = max_loc[0] + ancho_recorte // 2
    centro_y = max_loc[1] + alto_recorte // 2
    return (centro_x, centro_y), max_val

def main():
    dir_script = os.path.dirname(os.path.abspath(__file__))
    ruta_config = os.path.join(dir_script, 'config-feedforward')
    ruta_modelo = os.path.join(dir_script, 'mejor_agente.pkl')
    ruta_icono = os.path.join(dir_script, 'icon2.png')

    # Verificar archivos necesarios
    for f in [ruta_config, ruta_modelo, ruta_icono]:
        if not os.path.exists(f):
            print(f"❌ Falta el archivo necesario: {os.path.basename(f)}")
            sys.exit(1)

    # 1. Cargar configuración y modelo de NEAT
    print("🧠 Cargando red neuronal del mejor agente...")
    import neat
    config = neat.Config(neat.DefaultGenome, neat.DefaultReproduction,
                         neat.DefaultSpeciesSet, neat.DefaultStagnation,
                         ruta_config)
    
    with open(ruta_modelo, 'rb') as f:
        genome = pickle.load(f)
        
    red_neuronal = neat.nn.FeedForwardNetwork.create(genome, config)

    # 2. Encontrar el icono objetivo en la pantalla
    print(f"🔍 Buscando el icono '{os.path.basename(ruta_icono)}'...")
    coordenadas_objetivo, confianza = encontrar_icono(ruta_icono)
    
    if confianza < 0.8:
        print(f"❌ No se encontró el icono en la pantalla (Confianza: {confianza:.2f})")
        sys.exit(1)
        
    obj_x, obj_y = coordenadas_objetivo
    print(f"🎯 Icono detectado en: X={obj_x}, Y={obj_y} (Confianza: {confianza:.2f})")
    print("🏁 Iniciando control autónomo del mouse en 1 segundo...")
    time.sleep(1.0)

    # 3. Bucle de control
    for paso in range(1, MAX_PASOS + 1):
        mx, my = obtener_posicion_mouse()
        
        # Calcular el error relativo (misma entrada que en el entrenamiento)
        error_x = obj_x - mx
        error_y = obj_y - my
        
        distancia = np.sqrt(error_x**2 + error_y**2)
        print(f"Paso {paso:03d} | Pos Mouse: ({mx}, {my}) | Distancia a meta: {distancia:.1f}px")
        
        # Si ya estamos muy cerca, hacer clic y terminar
        if distancia < 15.0:
            print("🎉 ¡Objetivo alcanzado! Haciendo clic...")
            hacer_clic_izquierdo()
            break

        # Pasar los errores a la red neuronal
        vel_x, vel_y, clic = red_neuronal.activate([error_x, error_y])
        
        # Calcular nueva posición del mouse
        nuevo_x = mx + vel_x * VELOCIDAD_MAXIMA
        nuevo_y = my + vel_y * VELOCIDAD_MAXIMA
        
        # Mover el cursor físicamente
        mover_mouse_a(nuevo_x, nuevo_y)
        
        # Si la red neuronal decide hacer clic
        if clic > 0.5:
            if distancia < 15.0:
                print("🎉 ¡Objetivo alcanzado por decisión de la red! Haciendo clic...")
                hacer_clic_izquierdo()
                break
            else:
                print("⚠️  La red intentó hacer clic pero estaba muy lejos.")

        # Pequeña pausa para hacer el movimiento fluido
        time.sleep(0.02)
    else:
        print("❌ Se agotaron los pasos máximos sin alcanzar el objetivo.")

if __name__ == '__main__':
    main()
