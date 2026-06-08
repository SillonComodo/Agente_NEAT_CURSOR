import os
import pickle
import neat
import numpy as np
from env import EntornoParaleloGUI

def eval_genomes(genomes, config):
    # Crear el entorno paralelo
    env = EntornoParaleloGUI(ancho=1920, alto=1080, max_pasos=200)
    
    # Crear redes neuronales y resetear fitness
    redes = []
    lista_genomas = []
    
    for genome_id, genome in genomes:
        genome.fitness = 0.0
        net = neat.nn.FeedForwardNetwork.create(genome, config)
        redes.append(net)
        lista_genomas.append(genome)
    
    num_agentes = len(genomes)
    
    # Reiniciar el entorno y obtener estados iniciales (error_x, error_y)
    estados = env.reset(num_agentes)
    
    terminado = False
    
    while not terminado:
        # Array para acumular las acciones de todos los agentes
        acciones = np.zeros((num_agentes, 3), dtype=np.float32)
        
        # Evaluar el estado de cada agente activo en su respectiva red neuronal
        for i in range(num_agentes):
            if not env.exitos[i]:  # Solo evaluar si no ha llegado al objetivo
                # El estado es: [error_x, error_y]
                inputs = estados[i]
                # Salida de la red: [vel_x, vel_y, clic]
                salidas = redes[i].activate(inputs)
                acciones[i] = salidas
        
        # Ejecutar el paso en el entorno paralelizado
        estados, recompensas, terminado = env.step(acciones)
        
        # Acumular las recompensas en el fitness de cada genoma
        for i in range(num_agentes):
            lista_genomas[i].fitness += recompensas[i]

def main():
    # Encontrar la ruta del archivo de configuración
    local_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(local_dir, 'config-feedforward')
    
    # Cargar la configuración de NEAT
    config = neat.Config(neat.DefaultGenome, neat.DefaultReproduction,
                         neat.DefaultSpeciesSet, neat.DefaultStagnation,
                         config_path)
    
    # Crear la población inicial
    p = neat.Population(config)
    
    # Añadir reporteros para visualizar el progreso en la terminal
    p.add_reporter(neat.StdOutReporter(True))
    stats = neat.StatisticsReporter()
    p.add_reporter(stats)
    
    # Entrenar por 100 generaciones
    print("🚀 Iniciando entrenamiento con NEAT...")
    ganador = p.run(eval_genomes, 200)
    
    # Guardar el mejor genoma
    ruta_ganador = os.path.join(local_dir, 'mejor_agente.pkl')
    with open(ruta_ganador, 'wb') as f:
        pickle.dump(ganador, f)
        
    print(f"\n✅ ¡Entrenamiento completado!")
    print(f"🏆 El mejor agente ha sido guardado en: {ruta_ganador}")

if __name__ == '__main__':
    main()
