import numpy as np

class EntornoParaleloGUI:
    def __init__(self, ancho=1920, alto=1080, max_pasos=200):
        self.ancho = ancho
        self.alto = alto
        self.max_pasos = max_pasos
        self.velocidad_maxima = 25.0
        
        # Atributos de estado del entorno
        self.posiciones = None
        self.objetivo = None
        self.exitos = None
        self.pasos = 0
        self.num_agentes = 0

    def reset(self, num_agentes):
        self.num_agentes = num_agentes
        self.pasos = 0
        
        # Posicionar todos los agentes en el centro de la pantalla
        centro_x = self.ancho / 2.0
        centro_y = self.alto / 2.0
        self.posiciones = np.full((num_agentes, 2), [centro_x, centro_y], dtype=np.float32)
        
        # Generar un único objetivo aleatorio dentro de los límites
        # Dejamos un margen de 50 píxeles a los bordes para facilitar el aprendizaje
        obj_x = np.random.uniform(50, self.ancho - 50)
        obj_y = np.random.uniform(50, self.alto - 50)
        self.objetivo = np.array([obj_x, obj_y], dtype=np.float32)
        
        # Estado de éxito de cada agente
        self.exitos = np.zeros(num_agentes, dtype=bool)
        
        # Retornar el estado inicial (error relativo al objetivo)
        return self._obtener_estados()

    def _obtener_estados(self):
        # El estado es la distancia relativa en X e Y hacia el objetivo
        # Forma: (num_agentes, 2)
        return self.objetivo - self.posiciones

    def step(self, acciones):
        self.pasos += 1
        
        # Las acciones vienen en formato: [vel_x, vel_y, clic]
        vel_x = acciones[:, 0]
        vel_y = acciones[:, 1]
        clic = acciones[:, 2]
        
        # Guardar posiciones anteriores para calcular la recompensa de progreso
        distancia_anterior = np.linalg.norm(self.objetivo - self.posiciones, axis=1)
        
        # Solo movemos agentes que aún no han tenido éxito
        agentes_activos = ~self.exitos
        
        # Actualizar posiciones de agentes activos
        if np.any(agentes_activos):
            self.posiciones[agentes_activos, 0] += vel_x[agentes_activos] * self.velocidad_maxima
            self.posiciones[agentes_activos, 1] += vel_y[agentes_activos] * self.velocidad_maxima
            
            # Limitar posiciones dentro de la pantalla
            self.posiciones[agentes_activos, 0] = np.clip(self.posiciones[agentes_activos, 0], 0, self.ancho - 1)
            self.posiciones[agentes_activos, 1] = np.clip(self.posiciones[agentes_activos, 1], 0, self.alto - 1)
            
        # Calcular nuevas distancias
        distancia_nueva = np.linalg.norm(self.objetivo - self.posiciones, axis=1)
        
        # Inicializar recompensas a 0
        recompensas = np.zeros(self.num_agentes, dtype=np.float32)
        
        # 1. Recompensa por progreso de distancia hacia la meta para agentes activos
        # Si disminuye la distancia, la recompensa es positiva; si aumenta, es negativa
        progreso = distancia_anterior - distancia_nueva
        recompensas[agentes_activos] += progreso[agentes_activos]
        
        # 2. Evaluación de clics
        intentaron_clic = (clic > 0.5) & agentes_activos
        
        # Clic exitoso: Cerca del objetivo (< 15 píxeles)
        clic_exitoso = intentaron_clic & (distancia_nueva < 15.0)
        recompensas[clic_exitoso] += 100.0
        self.exitos[clic_exitoso] = True
        
        # Clic fallido: Lejos del objetivo (>= 15 píxeles)
        clic_fallido = intentaron_clic & (distancia_nueva >= 15.0)
        recompensas[clic_fallido] -= 5.0
        
        # Nuevos estados de error relativo
        nuevos_estados = self._obtener_estados()
        
        # El juego termina si se agota el tiempo o si todos los agentes han tenido éxito
        terminado = (self.pasos >= self.max_pasos) or np.all(self.exitos)
        
        return nuevos_estados, recompensas, terminado
