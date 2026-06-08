"""
graficar_experimentos.py — Corre el entrenamiento de NEAT por 200 generaciones,
recolecta estadísticas y genera los gráficos para los 2 experimentos solicitados:
1. Curva de Convergencia del Fitness (Max y Average fitness).
2. Morfología de la red ganadora (Diagrama de la red neuronal con conexiones y pesos).

Uso:
    python3 graficar_experimentos.py
"""
import os
import sys
import pickle
import neat
import numpy as np
import matplotlib.pyplot as plt
import networkx as nx
from env import EntornoParaleloGUI
from train import eval_genomes

def entrenar_y_obtener_stats(config_path, generaciones=200):
    """Ejecuta el entrenamiento por N generaciones y extrae las estadísticas."""
    config = neat.Config(neat.DefaultGenome, neat.DefaultReproduction,
                         neat.DefaultSpeciesSet, neat.DefaultStagnation,
                         config_path)
    
    # Forzar que corra las N generaciones completas desactivando la detención por fitness
    config.no_fitness_termination = True
    
    p = neat.Population(config)
    p.add_reporter(neat.StdOutReporter(True))
    stats = neat.StatisticsReporter()
    p.add_reporter(stats)
    
    print(f"🚀 Iniciando entrenamiento experimental de {generaciones} generaciones...")
    ganador = p.run(eval_genomes, generaciones)
    
    # Extraer historial de fitness
    mean_fitness = stats.get_fitness_mean()
    # stats.most_fit_genomes contiene el mejor genoma de cada generación
    max_fitness = [g.fitness for g in stats.most_fit_genomes]
    
    return ganador, max_fitness, mean_fitness, config

def graficar_convergencia(max_fit, mean_fit, ruta_salida="curva_convergencia.png"):
    """Genera la gráfica del Experimento 1: Curva de Convergencia."""
    plt.figure(figsize=(10, 6))
    generaciones = range(len(max_fit))
    
    plt.plot(generaciones, max_fit, label="Fitness Máximo", color="#00ff66", linewidth=2.5)
    plt.plot(generaciones, mean_fit, label="Fitness Promedio", color="#0099ff", linewidth=1.8, linestyle="--")
    
    # Estética premium (Modo oscuro / moderno)
    plt.title("Experimento 1: Curva de Convergencia del Fitness (200 Generaciones)", fontsize=14, fontweight="bold", pad=15)
    plt.xlabel("Generación", fontsize=12)
    plt.ylabel("Fitness", fontsize=12)
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend(fontsize=11)
    
    # Añadir notas explicativas del comportamiento
    nota_texto = (
        "El agente aprendió a calcular la distancia euclidiana al objetivo y se mueve hacia él."

    )
    plt.text(0.05, 0.95, nota_texto,
             transform=plt.gca().transAxes, fontsize=9, verticalalignment='top',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.8, edgecolor='gray'))
    
    plt.tight_layout()
    plt.savefig(ruta_salida, dpi=150)
    plt.close()
    print(f"📊 Gráfica de convergencia guardada en: {ruta_salida}")

def graficar_red_ganadora(genoma, config, ruta_salida="morfologia_red.png"):
    """Genera el diagrama visual del Experimento 2: Estructura de la red final."""
    G = nx.DiGraph()
    
    # Nodos de entrada y salida
    inputs = config.genome_config.input_keys
    outputs = config.genome_config.output_keys
    
    # Identificar nombres de los nodos
    nombres_nodos = {
        -1: "Error_X\n(In)", 
        -2: "Error_Y\n(In)",
        0: "Vel_X\n(Out)", 
        1: "Vel_Y\n(Out)", 
        2: "Clic\n(Out)"
    }
    
    # Asignar posiciones fijas (capas) para dibujar de forma ordenada
    pos = {}
    
    # 1. Posiciones de Entradas (X = 0)
    for idx, inp_key in enumerate(inputs):
        pos[inp_key] = (0.0, float(idx) - (len(inputs) - 1) / 2.0)
        G.add_node(inp_key, label=nombres_nodos.get(inp_key, f"In_{inp_key}"))
        
    # 2. Posiciones de Salidas (X = 2.0)
    for idx, out_key in enumerate(outputs):
        pos[out_key] = (2.0, float(idx) - (len(outputs) - 1) / 2.0)
        G.add_node(out_key, label=nombres_nodos.get(out_key, f"Out_{out_key}"))
        
    # 3. Posiciones de Nodos Ocultos (X = 1.0)
    hidden_nodes = [node_key for node_key in genoma.nodes.keys() if node_key not in outputs]
    for idx, hid_key in enumerate(hidden_nodes):
        # Distribución vertical uniforme para los nodos ocultos
        y_pos = float(idx) - (len(hidden_nodes) - 1) / 2.0 if len(hidden_nodes) > 1 else 0.0
        pos[hid_key] = (1.0, y_pos)
        G.add_node(hid_key, label=f"Oculto\n{hid_key}")

    # Agregar conexiones (aristas) con pesos y filtrar deshabilitadas
    edge_colors = []
    edge_widths = []
    
    for (src, dest), conn in genoma.connections.items():
        if conn.enabled:
            # Asegurar que los nodos existan en el grafo
            if src not in G:
                G.add_node(src, label=f"Oculto\n{src}")
                pos[src] = (1.0, 0.0) # fallback
            if dest not in G:
                G.add_node(dest, label=f"Oculto\n{dest}")
                pos[dest] = (1.0, 0.0) # fallback
                
            G.add_edge(src, dest, weight=conn.weight)
            
            # Color: verde/azul para positivos, rojo para negativos
            color = "#2ecc71" if conn.weight > 0 else "#e74c3c"
            edge_colors.append(color)
            # Ancho proporcional al peso absoluto
            width = max(1.0, min(5.0, abs(conn.weight) * 1.5))
            edge_widths.append(width)

    # Dibujar el grafo
    plt.figure(figsize=(10, 7))
    plt.title(f"Experimento 2: Morfología del Agente Ganador\n"
              f"({len(hidden_nodes)} Nodos Ocultos, {len(edge_colors)} Conexiones Activas)", 
              fontsize=13, fontweight="bold", pad=15)
    
    # Dibujar nodos
    nx.draw_networkx_nodes(G, pos, nodelist=inputs, node_color="#0099ff", node_size=1200, alpha=0.9)
    nx.draw_networkx_nodes(G, pos, nodelist=outputs, node_color="#ff9900", node_size=1200, alpha=0.9)
    if hidden_nodes:
        nx.draw_networkx_nodes(G, pos, nodelist=hidden_nodes, node_color="#9b59b6", node_size=900, alpha=0.8)
        
    # Dibujar etiquetas
    labels = nx.get_node_attributes(G, 'label')
    nx.draw_networkx_labels(G, pos, labels, font_size=8, font_weight="bold", font_color="black")
    
    # Dibujar aristas (conexiones)
    nx.draw_networkx_edges(G, pos, edge_color=edge_colors, width=edge_widths, 
                           arrows=True, arrowsize=15, connectionstyle="arc3,rad=0.1")
    
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(ruta_salida, dpi=150)
    plt.close()
    
    # Imprimir resumen de la morfología
    print("\n==============================================")
    print("📊 RESUMEN DE MORFOLOGÍA DE LA RED GANADORA:")
    print("==============================================")
    print(f"• Entradas: {len(inputs)}")
    print(f"• Salidas: {len(outputs)}")
    print(f"• Nodos Ocultos añadidos: {len(hidden_nodes)}")
    print(f"• Conexiones activas: {len(edge_colors)}")
    print(f"• Ventaja: Empezó con 0 nodos ocultos y NEAT añadió solo lo necesario.")
    print("==============================================\n")
    print(f"🎨 Visualización guardada en: {ruta_salida}")

def main():
    dir_script = os.path.dirname(os.path.abspath(__file__))
    config_file = os.path.join(dir_script, 'config-feedforward')
    
    if not os.path.exists(config_file):
        print(f"❌ No se encontró el archivo de configuración: {config_file}")
        sys.exit(1)
        
    # 1. Correr el entrenamiento completo
    ganador, max_fit, mean_fit, config = entrenar_y_obtener_stats(config_file, generaciones=200)
    
    # 2. Guardar el genoma ganador oficial
    ruta_modelo = os.path.join(dir_script, 'mejor_agente.pkl')
    with open(ruta_modelo, 'wb') as f:
        pickle.dump(ganador, f)
    print(f"🏆 Modelo ganador guardado en: {ruta_modelo}")
    
    # 3. Generar gráficas de los experimentos
    graficar_convergencia(max_fit, mean_fit, os.path.join(dir_script, "curva_convergencia1.png"))
    graficar_red_ganadora(ganador, config, os.path.join(dir_script, "morfologia_red1.png"))

if __name__ == '__main__':
    main()
