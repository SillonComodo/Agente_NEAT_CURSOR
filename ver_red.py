"""
ver_red.py — Carga el mejor agente guardado y muestra en detalle su
estructura genética de red neuronal (neuronas, conexiones y pesos).

Uso:
    python3 ver_red.py
"""
import os
import pickle

def main():
    dir_script = os.path.dirname(os.path.abspath(__file__))
    ruta_modelo = os.path.join(dir_script, 'mejor_agente.pkl')

    if not os.path.exists(ruta_modelo):
        print(f"❌ No se encontró el archivo: {ruta_modelo}")
        print("   Por favor ejecuta 'train.py' primero para generar el modelo.")
        return

    # Cargar el genoma
    with open(ruta_modelo, 'rb') as f:
        genoma = pickle.load(f)

    print("=" * 60)
    print("       ESTRUCTURA DE LA RED NEURONAL DEL MEJOR AGENTE")
    print("=" * 60)
    
    # 1. Mostrar las neuronas y sus parámetros de nodo
    print("\n🧠 NEURONAS (NODOS):")
    print("-" * 30)
    # Las entradas de NEAT tienen IDs negativos: -1 y -2 (Error_X y Error_Y)
    print("Entradas (Inputs):")
    print("  Nodo -1 : Error_X (Diferencia horizontal al objetivo)")
    print("  Nodo -2 : Error_Y (Diferencia vertical al objetivo)")
    
    # Nodos de salida (tienen IDs 0, 1, 2)
    # Nodos ocultos (tienen IDs positivos >= 3)
    salidas = {0: "Vel_X", 1: "Vel_Y", 2: "Clic"}
    
    print("\nNodos de Salida y Ocultos:")
    for node_id, node in genoma.nodes.items():
        tipo = salidas.get(node_id, f"Oculto (Hidden)")
        print(f"  Nodo {node_id:2d} | Tipo: {tipo:<15} | Bias: {node.bias:.4f} | Activación: {node.activation} | Agregación: {node.aggregation}")

    # 2. Mostrar las conexiones activas y sus pesos
    print("\n🔗 CONEXIONES (SINAPSIS):")
    print("-" * 30)
    conexiones_activas = 0
    for key, conn in genoma.connections.items():
        if conn.enabled:
            nodo_origen, nodo_destino = key
            nombre_origen = salidas.get(nodo_origen, f"Error_X" if nodo_origen == -1 else "Error_Y" if nodo_origen == -2 else f"Oculto_{nodo_origen}")
            nombre_destino = salidas.get(nodo_destino, f"Oculto_{nodo_destino}")
            
            print(f"  Origen: {nombre_origen:<10} (Nodo {nodo_origen:2d})  ──>  Destino: {nombre_destino:<10} (Nodo {nodo_destino:2d}) | Peso: {conn.weight: .4f}")
            conexiones_activas += 1
            
    print("-" * 60)
    print(f"Total de conexiones activas: {conexiones_activas}")
    print("=" * 60)

if __name__ == '__main__':
    main()
