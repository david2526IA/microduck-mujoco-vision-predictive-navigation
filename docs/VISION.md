# MicroDuck · Navegación con cámara en MuJoCo

Instala con `uv sync --frozen` en Linux con Python 3.12 y controladores OpenGL. Abre la carpeta en VS Code y pulsa **Ctrl+Mayús+B**. La tarea «MicroDuck · Atardecer panorámico» usa el circuito 20. Desde terminal puedes ejecutar las mismas escenas.

```bash
./gym.sh --ready
./gym.sh --wide --lighting late --seed 20
./gym.sh --headless --video build/prueba.mp4 --output build/prueba.json
MUJOCO_GL=egl OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 .venv/bin/python -m duckworld.vision_benchmark
```

Espacio pausa o reanuda. N avanza una decisión. C alterna seguimiento, cenital y panorámica. Esc sale. La cámara exterior solo sirve para observar. El recuadro RGB muestra la exposición usada en la última decisión. Amarillo señala candidatos y verde indica confirmación. La distancia horizontal se mide desde la cámara al centro del poste. El minimapa conserva las estimaciones aunque los postes salgan de campo.

## Qué conoce MicroDuck

La memoria arranca vacía. El simulador recibe los postes para construir la escena y medir contactos. En modo visual el planificador recibe únicamente centros observados. Conoce la meta, los límites del carril, las dimensiones y colores de los postes y la pose exacta del robot y de la cámara simulada. No utiliza profundidad ni máscaras de objetos. La opción `--known-map` activa la referencia con posiciones reales.

1. Cada 200 ms, [vision.py](../duckworld/vision.py) busca la unión naranja y azul marino a 38 mm del suelo en 320 × 240 píxeles. Interseca rayos con ese plano y comprueba la anchura angular. Solo considera distancias de 0,25 a 2,45 m.
2. Asocia observaciones a menos de 22 cm, exige dos mediciones y calcula la mediana de las ocho últimas. Una nueva confirmación o un cambio superior a 2,5 cm obliga a recalcular la guía desde la posición actual.
3. [navigation.py](../duckworld/navigation.py) compara siete predicciones de marcha a dos segundos. Veta márgenes inferiores a 3,5 cm tras descontar el radio y 12 cm de cuerpo. Entre las restantes minimiza coste de avance, proximidad, giro y desviación. La elegida aparece en verde, las alternativas en azul y los vetos en rojo. No garantiza seguridad en zonas ocultas.
4. [walk.py](../duckworld/walk.py) aplica la orden a la política ONNX a 50 Hz. La meta exige entrar en un radio de 18 cm. Si el robot alcanza x = 4,55 m, se corta el episodio visual antes del fondo. Esto no demuestra frenado físico.

## Evidencias y límites

[Vídeo diurno](../evidence/vision.mp4) · [Registro de poses y decisiones](../evidence/vision.json) · [Pruebas emparejadas](../evidence/vision-benchmark.json)

Seis distribuciones con dos luces cada una. La semilla 0 se usó durante el desarrollo. Las otras cinco varían la posición lateral de los mismos postes. Se comparan los centros finales con la escena al terminar cada recorrido, asignando cada poste una vez dentro de 20 cm. Las ausencias se cuentan aparte. No es una medida de precisión por fotograma.

El gimnasio usa parqué procedural, reflejos, sombras, graderíos, barandillas, paneles y canastas. La arquitectura es decorativa. Las colisiones evaluadas son con los postes. La luz de ventana del suelo combina textura y sombras dinámicas. El [fotograma Cycles](../evidence/vision-cycles.png) reconstruye la pose y las curvas del paso 164 con materiales y escenografía propios. No interviene en la cámara de control.

```bash
export REPLAY=evidence/vision.json VISUAL=build/vision.npz FRAMES=build/vision
.venv/bin/python -m presentation.export
START=164 END=165 SPP=48 WIDTH=1920 blender -b -P presentation/render.py
```

Render probado con Blender 4.5 y OptiX. La detección presupone pista plana y postes estáticos. No cubre personas, objetos arbitrarios, deriva de odometría, pérdida de cámara ni transferencia a hardware. Isaac Sim y la fusión visual con IMU siguen pendientes.

## Resultado de esta versión

11 de 12 llegadas, sin muestras de contacto. La semilla 0 con luz de tarde terminó en el límite de fondo. En la semilla 21 faltó un poste en ambas luces. De 60 centros posibles, se emparejaron 58 sin marcas adicionales, con error mediano de 1,21 cm y máximo de 6,15 cm entre los emparejados. La [grabación panorámica](../evidence/vision-late.mp4) con la semilla 20 alcanzó 24,31 FPS en ventana y llegó en 20,54 s simulados. Consulta el [registro](../evidence/vision-late.json) para distinguir tiempo real y simulado.
