"""
colectar_datos.py — Captura de forma simultánea la posición de tu clic y
la posición del icono/objeto en la pantalla en ese mismo instante.

Uso:
    sudo -E python3 colectar_datos.py <ruta_icono>
    Ejemplo: sudo -E python3 colectar_datos.py icono.png
"""
import os
import sys
import time
import cv2
import numpy as np

# Asegurar backend de X11 para GDK
os.environ['GDK_BACKEND'] = 'x11'
import gi
gi.require_version('Gdk', '3.0')
from gi.repository import Gdk

MICE_PATH = "/dev/input/mice"
_display = Gdk.Display.get_default()
if not _display:
    _display = Gdk.Display.open(':0')

def obtener_coordenadas_mouse():
    """Obtiene la posición actual del puntero en pixeles reales."""
    seat = _display.get_default_seat()
    pointer = seat.get_pointer()
    _, x, y = pointer.get_position()
    return int(x), int(y)

def tomar_screenshot_rapido():
    """Toma un screenshot de la pantalla usando GDK y lo guarda en /tmp."""
    window = Gdk.get_default_root_window()
    width = window.get_width()
    height = window.get_height()
    pb = Gdk.pixbuf_get_from_window(window, 0, 0, width, height)
    ruta_tmp = "/tmp/screenshot_live.png"
    pb.savev(ruta_tmp, "png", [], [])
    return ruta_tmp

def encontrar_objeto(ruta_pantalla, ruta_recorte):
    """Busca el recorte dentro de la pantalla y devuelve las coordenadas de su centro."""
    pantalla = cv2.imread(ruta_pantalla, cv2.IMREAD_GRAYSCALE)
    recorte  = cv2.imread(ruta_recorte,  cv2.IMREAD_GRAYSCALE)
    if pantalla is None or recorte is None:
        return None, 0.0

    ancho_recorte, alto_recorte = recorte.shape[::-1]
    resultado = cv2.matchTemplate(pantalla, recorte, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(resultado)

    centro_x = max_loc[0] + ancho_recorte // 2
    centro_y = max_loc[1] + alto_recorte // 2
    return (centro_x, centro_y), max_val

def main():
    if os.geteuid() != 0:
        print("🔒 Se necesitan permisos de root para escuchar los clics.")
        print("   Ejecuta: sudo -E python3 colectar_datos.py <ruta_icono>")
        sys.exit(1)

    if len(sys.argv) < 2:
        print("Uso: sudo -E python3 colectar_datos.py <ruta_icono>")
        print("Ejemplo: sudo -E python3 colectar_datos.py icono.png")
        sys.exit(1)

    ruta_icono = sys.argv[1]
    if not os.path.exists(ruta_icono):
        print(f"❌ No se encontró el icono en: {ruta_icono}")
        sys.exit(1)

    print(f"🎯 Buscando el icono: '{ruta_icono}'")
    print("🖱  Escuchando clics globales. Haz clic en la pantalla para capturar datos.")
    print("   Presiona Ctrl+C para salir.\n")

    prev_buttons = 0

    try:
        with open(MICE_PATH, "rb") as f:
            while True:
                data = f.read(3)
                if len(data) < 3:
                    continue

                buttons = data[0]
                pressed = buttons & ~prev_buttons

                if pressed & 0x1:  # Clic izquierdo
                    # 1. Obtener coordenadas del mouse inmediatamente
                    mx, my = obtener_coordenadas_mouse()
                    
                    # 2. Tomar screenshot rápido de la pantalla actual
                    ruta_pantalla = tomar_screenshot_rapido()
                    
                    # 3. Localizar el objeto en ese screenshot
                    coord_obj, confianza = encontrar_objeto(ruta_pantalla, ruta_icono)
                    
                    if coord_obj and confianza > 0.8:
                        ox, oy = coord_obj
                        print(f"Mouse: ({mx}, {my}) | Objeto: ({ox}, {oy}) | Confianza: {confianza:.2f}")
                    else:
                        print(f"Mouse: ({mx}, {my}) | Objeto: No detectado (baja confianza)")

                prev_buttons = buttons

    except KeyboardInterrupt:
        print("\n👋 Saliendo.")

if __name__ == "__main__":
    main()
