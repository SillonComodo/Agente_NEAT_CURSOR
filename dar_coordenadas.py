import cv2
import numpy as np
import sys
import os

def encontrar_objetivo(ruta_pantalla, ruta_recorte):
    """
    Busca de forma matemática y ultrarrápida el recorte dentro de la pantalla.
    Devuelve las coordenadas del centro del objetivo.
    """
    # Verificar que los archivos existen antes de cargarlos
    if not os.path.exists(ruta_pantalla):
        raise FileNotFoundError(f"No se encontró la imagen de pantalla: '{ruta_pantalla}'")
    if not os.path.exists(ruta_recorte):
        raise FileNotFoundError(f"No se encontró la imagen del icono: '{ruta_recorte}'")

    # Leer imágenes en escala de grises para mayor velocidad
    pantalla = cv2.imread(ruta_pantalla, cv2.IMREAD_GRAYSCALE)
    recorte  = cv2.imread(ruta_recorte,  cv2.IMREAD_GRAYSCALE)

    ancho_recorte, alto_recorte = recorte.shape[::-1]

    # Aplicar Template Matching
    resultado = cv2.matchTemplate(pantalla, recorte, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(resultado)

    # Coordenadas de la esquina superior izquierda detectada
    top_left = max_loc

    # Calcular el centro del objetivo hallado
    centro_x = top_left[0] + ancho_recorte // 2
    centro_y = top_left[1] + alto_recorte // 2

    # Confianza de la coincidencia (valor entre 0 y 1)
    confianza = max_val

    return (centro_x, centro_y), confianza


def guardar_verificacion(ruta_pantalla, coordenadas, ruta_salida="resultado.png"):
    """
    Dibuja una marca (crosshair) en la posición detectada y guarda la imagen.
    Así puedes VERIFICAR VISUALMENTE que las coordenadas son correctas.
    """
    img = cv2.imread(ruta_pantalla)
    x, y = coordenadas
    # Cruz roja grande
    cv2.drawMarker(img, (x, y), (0, 0, 255), cv2.MARKER_CROSS, 40, 3)
    # Círculo verde
    cv2.circle(img, (x, y), 30, (0, 255, 0), 2)
    # Texto con coordenadas
    cv2.putText(img, f"({x}, {y})", (x + 35, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.imwrite(ruta_salida, img)
    return ruta_salida


if __name__ == "__main__":
    # --- Obtener rutas desde argumentos de línea de comandos ---
    # Uso: python3 dar_coordenadas.py <ruta_pantalla> <ruta_icono>
    # Uso: python3 dar_coordenadas.py --screenshot <ruta_icono>   (toma screenshot en vivo)

    directorio_script = os.path.dirname(os.path.abspath(__file__))

    if len(sys.argv) >= 3 and sys.argv[1] == "--screenshot":
        # Tomar screenshot en vivo
        ruta_pantalla = os.path.join(directorio_script, "pantalla_live.png")
        screenshot_ok = False

        # Portal de Freedesktop (funciona en GNOME Wayland)
        try:
            import dbus, shutil, urllib.parse
            from dbus.mainloop.glib import DBusGMainLoop
            from gi.repository import GLib

            DBusGMainLoop(set_as_default=True)
            bus = dbus.SessionBus()
            loop = GLib.MainLoop()
            resultado_uri = [None]

            def on_response(response, results):
                if response == 0 and 'uri' in results:
                    resultado_uri[0] = results['uri']
                loop.quit()

            portal = bus.get_object('org.freedesktop.portal.Desktop',
                                    '/org/freedesktop/portal/desktop')
            iface = dbus.Interface(portal, 'org.freedesktop.portal.Screenshot')

            print("📸 Tomando screenshot... (si aparece un diálogo, haz clic en 'Compartir')")
            request_path = iface.Screenshot('', {'interactive': dbus.Boolean(False)})

            bus.add_signal_receiver(on_response,
                signal_name='Response',
                dbus_interface='org.freedesktop.portal.Request',
                path=request_path)

            GLib.timeout_add_seconds(10, loop.quit)
            loop.run()

            if resultado_uri[0]:
                ruta_tmp = urllib.parse.urlparse(resultado_uri[0]).path
                shutil.copy2(ruta_tmp, ruta_pantalla)
                screenshot_ok = True

        except Exception as e:
            print(f"   (Portal falló: {e})")

        if not screenshot_ok:
            # Fallback: gnome-screenshot, scrot, import
            for cmd in [
                f'gnome-screenshot -f "{ruta_pantalla}"',
                f'scrot "{ruta_pantalla}"',
                f'import -window root "{ruta_pantalla}"',
            ]:
                if os.system(f'{cmd} 2>/dev/null') == 0 and os.path.exists(ruta_pantalla):
                    screenshot_ok = True
                    break

        if not screenshot_ok:
            print("❌ No se pudo tomar screenshot.")
            print("   Instala: sudo apt install gnome-screenshot")
            sys.exit(1)

        ruta_icono = sys.argv[2]
        print(f"✅ Screenshot guardado: {ruta_pantalla}")
    elif len(sys.argv) == 3:
        ruta_pantalla = sys.argv[1]
        ruta_icono    = sys.argv[2]
    else:
        # --- Valores por defecto: usa las imágenes que están junto al script ---
        ruta_pantalla = os.path.join(directorio_script, "pantalla.png")
        ruta_icono    = os.path.join(directorio_script, "icono.png")

        print("Uso: python3 dar_coordenadas.py <ruta_pantalla> <ruta_icono>")
        print("     python3 dar_coordenadas.py --screenshot <ruta_icono>")
        print(f"No se dieron argumentos. Usando valores por defecto:")
        print(f"  Pantalla : {ruta_pantalla}")
        print(f"  Icono    : {ruta_icono}")
        print()

    # 1. Localizamos el objetivo
    try:
        coordenadas_objetivo, confianza = encontrar_objetivo(ruta_pantalla, ruta_icono)
    except FileNotFoundError as e:
        print(f"Error: {e}")
        sys.exit(1)

    # 2. Mostrar resultado
    if confianza > 0.8:
        print(f"✅ Objetivo encontrado en: {coordenadas_objetivo} con confianza {confianza:.2f}")
        print(f"   → X: {coordenadas_objetivo[0]}, Y: {coordenadas_objetivo[1]}")

        # 3. Guardar verificación visual
        ruta_resultado = os.path.join(directorio_script, "resultado.png")
        guardar_verificacion(ruta_pantalla, coordenadas_objetivo, ruta_resultado)
        print(f"   📍 Verificación visual guardada en: {ruta_resultado}")
    else:
        print(f"⚠️  Icono encontrado con baja confianza ({confianza:.2f}) en {coordenadas_objetivo}")
        print("   Es posible que el icono no esté en la pantalla o la imagen sea diferente.")