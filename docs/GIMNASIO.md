# Gimnasio predictivo · Etapa 4

> Archivo de la etapa 4. Para reproducir la navegación con mapa añade `--known-map`. El modo actual se describe en [Visión](VISION.md).

## Abrir en VS Code

En Linux con sesión gráfica, abre la carpeta completa. Si es una copia nueva, ejecuta la tarea **Preparar entorno**. Pulsa **Ctrl+Mayús+B** para iniciar la prueba nominal. En Terminal → Ejecutar tarea también puedes elegir un circuito de 0 a 11, grabarlo sin ventana o repetir las evaluaciones. El perfil de depuración «Gimnasio predictivo» usa F5 con la extensión de Python.

| Tecla | Acción |
|---|---|
| Espacio | Pausar o seguir caminando |
| N | Avanzar hasta la siguiente decisión y pausar |
| C | Alternar entre seguimiento oblicuo y vista cenital en el próximo fotograma |
| Esc | Salir |

Desde la terminal integrada, usa cada comando por separado.

```bash
./gym.sh --ready
./gym.sh --seed 3 --overhead
./gym.sh --seed 3 --local-only
./gym.sh --headless --video build/demo.mp4 --output build/demo.json
```

La primera orden abre una ventana en pausa. Compara los dos recorridos de la semilla 3 para entender por qué hace falta anticiparse a los obstáculos posteriores. En modo ventana se usa GLFW y sin ventana se usa EGL. El vídeo se codifica a 25 fps. El tiempo de codificación no representa la velocidad del control.

## Cómo se toma una decisión

1. **Medir la marcha**. [Calibración](../duckworld/calibrate.py) aplica siete velocidades angulares entre −1,15 y +1,15 rad/s con avance solicitado de 0,24 m/s. Cada curva es la media de cinco ejecuciones sobre suelo libre. Los 20 puntos están separados por 100 ms y expresados en el marco del tronco al iniciar la orden.
2. **Buscar un pasillo**. [Ruta global](../duckworld/course.py) resuelve por programación dinámica una malla longitudinal de 25 cm y transversal de 5 cm. Penaliza los desplazamientos laterales y descarta segmentos demasiado próximos a un poste. La ruta está calculada para un mapa estático conocido.
3. **Proyectar alternativas**. [Navegación](../duckworld/navigation.py) transforma las siete curvas con la posición y la orientación actuales. El margen descuenta el radio del poste de 10,5 cm y una envolvente corporal circular de 12 cm. En el borde de la pista descuenta solo el cuerpo. El control veta los márgenes inferiores a 3,5 cm.
4. **Elegir y corregir**. Se minimiza la suma de distancia a meta, penalización por margen menor de 15,5 cm, giro, cambio de giro y desviación del pasillo. El verde indica el menor coste viable, el azul las demás opciones válidas, el rojo los vetos y el blanco la trayectoria recorrida. Si todas las opciones se vetan, el episodio termina como bloqueado. El coste no es una probabilidad de caída.
5. **Ejecutar**. [Lazo físico](../duckworld/walk.py) mantiene cada orden 200 ms. La marcha ONNX actúa a 50 Hz y MuJoCo con BAM integra a 200 Hz. Se vigilan contactos en cada subpaso. El criterio de llegada es situar el centro del tronco a menos de 18 cm del objetivo. No se exige estabilización posterior.

## Resultados y límites

| Prueba | Resultado |
|---|---|
| [Planificador local](../evidence/local-only.json) | 4 de 6 llegadas. Bloqueos en 3 y 5 |
| [Guía global y selección local](../evidence/navigation.json) | 6 de 6 en desarrollo y 6 de 6 en variantes posteriores |
| Mantener rumbo sin corregir | 0 de 12 llegadas. Misma marcha y mismos circuitos |
| [Recorrido nominal](../evidence/gym.json) | 20,52 s simulados, 4,02 m de desplazamiento acumulado y 103 decisiones |
| [Ventana GLFW](../evidence/interactive.json) | 25,00 fps. El recorrido de 20,52 s simulados duró 20,56 s en el equipo de prueba, sin contar la carga inicial |
| Error al siguiente cambio de orden | 7,13 mm de media entre los 12 promedios por circuito |
| [Validación de marcha](../evidence/gait-validation.json) | 28 ejecuciones con fases iniciales diferentes. Error medio de posición de 8,07 mm frente a 71,30 mm del modelo cinemático ideal. Error final medio de 13,48 mm a los 2 s |

La semilla 0 conserva el diseño nominal. Las otras desplazan lateralmente cada poste hasta 18 cm. El mapa y la pose proceden del simulador. La cámara frontal se muestra para inspección, sin alimentar el planificador. La plantilla de movimiento supone marcha sobre terreno plano y no incorpora la inercia exacta de cada cambio de orden. Los márgenes se comprueban en puntos discretos y el cuerpo no es un disco rígido. Por eso se informa del contacto físico además del margen calculado. Los resultados no garantizan seguridad fuera de estos escenarios.

**Separación de modelos.** El predictor neuronal de empujones estima caídas bajo órdenes laterales a 0,10 m/s de avance. No se extrapola a giros a 0,24 m/s. El navegador emplea un modelo empírico de trayectoria y la política neuronal de locomoción. La siguiente etapa requerirá percepción del entorno, incertidumbre en la pose y validación de una política entrenada para secuencias de giro.

## Reproducir la investigación

Con el entorno instalado, desde la raíz y sin superposiciones de ROS, ejecuta lo siguiente. La calibración y las evaluaciones sustituyen los resultados locales.

```bash
unset PYTHONPATH
export MUJOCO_GL=egl OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
.venv/bin/python -m duckworld.calibrate
.venv/bin/python -m duckworld.validate_gait
.venv/bin/python -m duckworld.benchmark
.venv/bin/python -m unittest discover -s tests -v
```

La [grabación del simulador](../evidence/gym.mp4) muestra el recorrido guiado. El [render de presentación](../evidence/court-cycles.mp4) reconstruye seis segundos del primer controlador local con las poses y las curvas medidas en [su registro](../evidence/local-replay.json). La iluminación, los materiales y las gradas se reconstruyen en Blender. Los gráficos no intervienen en el control. El render no mide rendimiento en directo.

Para regenerar el clip usa Blender 4.5 con OptiX, FFmpeg y una carpeta de fotogramas vacía.

```bash
.venv/bin/python -m presentation.export
SPP=10 WIDTH=1024 blender -b -t 6 -P presentation/render.py
ffmpeg -framerate 25/2 -pattern_type glob -i 'build/frames/*.png' -c:v libx264 -crf 15 -pix_fmt yuv420p -movflags +faststart build/court.mp4
```
