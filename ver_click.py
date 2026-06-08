"""
ver_click.py — Captura la posición exacta de tu mouse al hacer clic.
Optimizado para funcionar con la misma escala que dar_coordenadas.py.

Nota sobre Wayland:
Debido a la seguridad de Wayland, obtener coordenadas globales precisas está bloqueado.
Si estás en Wayland, este script te ofrecerá abrir una vista rápida a pantalla completa
de tu escritorio para hacer clic y calibrar (100% preciso), o te indicará cómo cambiar a X11 (Xorg)
donde funciona de forma global y nativa.
"""
import os
import sys
import subprocess

def esta_en_wayland():
    return os.environ.get("XDG_SESSION_TYPE") == "wayland"

def ejecutar_calibrador_visual():
    """Abre una ventana GTK a pantalla completa con un screenshot para obtener clicks exactos."""
    print("\n🖥  Iniciando calibrador visual para Wayland...")
    print("   Tomando screenshot...")
    
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk, GdkPixbuf, Gdk
    
    # 1. Tomar screenshot con el portal
    dir_script = os.path.dirname(os.path.abspath(__file__))
    ruta_pantalla = os.path.join(dir_script, "pantalla_live.png")
    
    import dbus, urllib.parse, shutil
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

    portal = bus.get_object('org.freedesktop.portal.Desktop', '/org/freedesktop/portal/desktop')
    iface = dbus.Interface(portal, 'org.freedesktop.portal.Screenshot')
    
    print("📸 (Si aparece un diálogo de GNOME, haz clic en 'Compartir')")
    try:
        request_path = iface.Screenshot('', {'interactive': dbus.Boolean(False)})
        bus.add_signal_receiver(on_response, signal_name='Response',
            dbus_interface='org.freedesktop.portal.Request', path=request_path)
        GLib.timeout_add_seconds(10, loop.quit)
        loop.run()
    except Exception as e:
        print(f"Error al tomar screenshot: {e}")
        return

    if resultado_uri[0]:
        ruta_tmp = urllib.parse.urlparse(resultado_uri[0]).path
        shutil.copy2(ruta_tmp, ruta_pantalla)
    else:
        print("❌ No se pudo capturar la pantalla.")
        return

    # 2. Crear ventana GTK
    win = Gtk.Window()
    win.fullscreen()
    win.set_keep_above(True)
    
    # Cargar imagen
    pixbuf = GdkPixbuf.Pixbuf.new_from_file(ruta_pantalla)
    image = Gtk.Image.new_from_pixbuf(pixbuf)
    
    event_box = Gtk.EventBox()
    event_box.add(image)
    win.add(event_box)
    
    def on_click(widget, event):
        if event.type == Gdk.EventType.BUTTON_PRESS:
            print(f"Click [{event.button}] → X: {int(event.x)}, Y: {int(event.y)}")
            
    def on_key(widget, event):
        # Salir con cualquier tecla (Esc, Espacio, etc.)
        Gtk.main_quit()

    event_box.connect("button-press-event", on_click)
    win.connect("key-press-event", on_key)
    
    print("\n🎯 LISTO. Haz clic en la pantalla para ver coordenadas exactas.")
    print("   Presiona ESC o cualquier tecla para salir.\n")
    
    win.show_all()
    Gtk.main()

def ejecutar_global_x11():
    """Escucha clics de forma global en segundo plano (X11 / Xorg)."""
    MICE_PATH = "/dev/input/mice"
    
    if os.geteuid() != 0:
        print("🔒 Para capturar clics globales en segundo plano necesitas permisos.")
        print("   Ejecuta: sudo -E python3 ver_click.py")
        sys.exit(1)
        
    os.environ['GDK_BACKEND'] = 'x11'
    import gi
    gi.require_version('Gdk', '3.0')
    from gi.repository import Gdk
    
    display = Gdk.Display.get_default()
    if not display:
        display = Gdk.Display.open(':0')
        
    def obtener_coordenadas():
        seat = display.get_default_seat()
        pointer = seat.get_pointer()
        _, x, y = pointer.get_position()
        return int(x), int(y)

    print("🖱  Escuchando clics globales. Presiona Ctrl+C para salir.")
    prev_buttons = 0
    
    try:
        with open(MICE_PATH, "rb") as f:
            while True:
                data = f.read(3)
                if len(data) < 3:
                    continue
                buttons = data[0]
                pressed = buttons & ~prev_buttons
                if pressed & 0x7:
                    x, y = obtener_coordenadas()
                    if pressed & 0x1:
                        print(f"Click [izquierdo] → X: {x}, Y: {y}")
                prev_buttons = buttons
    except KeyboardInterrupt:
        print("\n👋 Saliendo.")

if __name__ == "__main__":
    if esta_en_wayland():
        print("⚠️  Estás ejecutando una sesión en WAYLAND.")
        print("   En Wayland, la seguridad del sistema impide leer coordenadas globales en segundo plano.")
        print("\n   ¿Qué deseas hacer?")
        print("   [1] Usar el Calibrador Visual interactivo (toma un screenshot rápido y te permite hacer clic)")
        print("   [2] Ver instrucciones para cambiar a X11/Xorg (donde funciona de fondo automáticamente)")
        
        try:
            opcion = input("\nSelecciona una opción (1 o 2): ").strip()
        except KeyboardInterrupt:
            print()
            sys.exit(0)
            
        if opcion == "1":
            ejecutar_calibrador_visual()
        else:
            print("\n💡 CÓMO CAMBIAR A X11/Xorg EN UBUNTU:")
            print("1. Cierra sesión actual (Log Out).")
            print("2. En la pantalla de inicio de sesión, haz clic en tu usuario.")
            print("3. Antes de escribir la contraseña, haz clic en el engranaje (abajo a la derecha).")
            print("4. Selecciona 'Ubuntu' o 'Ubuntu en Xorg' (NO la versión con Wayland).")
            print("5. Inicia sesión normalmente.")
            print("\nUna vez hecho esto, 'ver_click.py' funcionará de forma global en segundo plano con coordenadas perfectas.")
    else:
        # Si ya está en X11
        ejecutar_global_x11()
