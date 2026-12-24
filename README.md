# MicroDuck en MuJoCo · Navegación autónoma con cámara RGB, detección de obstáculos y predicción de trayectorias

MicroDuck explora una pista de gimnasio con una cámara RGB simulada. Cada 200 ms actualiza su memoria de obstáculos, compara siete trayectorias y elige una orden de giro. El panel muestra las observaciones y la ruta elegida.

[![MicroDuck en el circuito al atardecer](evidence/seed20.jpg)](evidence/seed20.mp4)

[Vídeo del circuito 20](evidence/seed20.mp4) · [Telemetría](evidence/seed20.json) · [Evaluación de 12 recorridos](evidence/vision-benchmark.json) · [Guía de percepción](docs/VISION.md)

## Ejecutar en Linux

Usa uv, Python 3.12 y OpenGL. Para grabar sin ventana se necesita EGL. La simulación y las políticas funcionan sin instalar Isaac Lab.

```bash
unset PYTHONPATH
uv sync --frozen
./gym.sh --wide --lighting late --seed 20
```

En VS Code, Ctrl+Mayús+B abre el circuito al atardecer. Espacio pausa, N avanza una decisión, C cambia la vista y Esc sale.

## Resultados y límites

En el [recorrido de verificación](evidence/seed20.json) se alcanzó la meta en 20,54 segundos simulados tras recorrer 3,97 m sin contactos con postes. En 12 recorridos grabados con dos condiciones de iluminación hubo 11 llegadas, una parada en el límite de pista y cero muestras de contacto con los postes. La cámara observa postes de colores conocidos. El robot conoce la meta, la geometría del carril y su pose simulada. Empieza sin las coordenadas de los postes. El experimento de predicción de caídas por empujones se evalúa por separado. La transferencia de la política de pendientes desde Isaac Lab queda pendiente.

Para repetir la prueba sin sobrescribir las evidencias publicadas, usa `./gym.sh --headless --wide --lighting late --seed 20 --video build/demo.mp4 --output build/demo.json`.

[Licencia del código](LICENSE) · [Modelos y licencias de terceros](THIRD_PARTY.md)

## Navegación con cámara RGB · MuJoCo

Abre VS Code y ejecuta la tarea **MicroDuck · Atardecer panorámico** o `./gym.sh --wide --lighting late --seed 20`. MicroDuck descubre los postes mientras camina y compara siete trayectorias cada 200 ms. En 12 pruebas llegó 11 veces y se detuvo una vez en el límite de pista, sin contactos con postes.

[![Vista panorámica al atardecer](evidence/vision-late.jpg)](evidence/vision-late.mp4)

[Vídeo panorámico](evidence/vision-late.mp4) · [Seguimiento diurno](evidence/vision.mp4) · [Render Cycles](evidence/vision-cycles.png) · [Método y límites](docs/VISION.md) · [Métricas](evidence/vision-benchmark.json)

## Etapa anterior · Gimnasio con mapa conocido

MicroDuck camina hacia la meta, evalúa siete alternativas y corrige el rumbo cada 200 ms. Ejecuta `./gym.sh --ready --known-map`. La primera instalación requiere uv.

[Guía, controles y resultados](docs/GIMNASIO.md) · [Vídeo de MuJoCo](evidence/gym.mp4) · [Render de Blender](evidence/court-cycles.mp4) · [Evaluación](evidence/navigation.json)

[![Trayectorias y márgenes en el gimnasio](evidence/gym.jpg)](evidence/gym.mp4)

## Experimento inicial de equilibrio

¿Puede MicroDuck anticipar qué paso lateral lo mantendrá de pie después de un empujón? Esta primera versión predice el movimiento del tronco y el riesgo de caída durante 800 ms. Cada experimento parte de un mismo estado y ensaya tres órdenes en el robot articulado de MuJoCo.

[Plan por módulos](docs/PLAN.md) · [Vídeo](evidence/branches.mp4) · [Métricas](evidence/metrics.json) · [Predicciones por caso](evidence/branches.csv) · [Licencias](THIRD_PARTY.md)

![Ensayo comparativo de tres órdenes](evidence/preview.jpg)

## Uso en VS Code

Abre la carpeta raíz. En **Terminal → Ejecutar tarea**, elige **Preparar entorno** y después **Probar pesos con una semilla**. Usa una semilla entre 1200 y 1239. Para depurar el equilibrio elige el perfil «Inspeccionar decisión» y pulsa F5. El conjunto de datos y los pesos están incluidos. Regenerar las trayectorias y entrenar reemplaza las versiones locales.

En Linux con Python 3.12 y uv, estos comandos equivalen a las tareas del editor. La grabación necesita EGL y las fuentes DejaVu.

```bash
unset PYTHONPATH
export MUJOCO_GL=egl OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
uv sync --frozen
.venv/bin/python -m duckworld.infer --seed 1200
.venv/bin/python -m unittest discover -s tests -v
```

Para reconstruir todo, ejecuta las etapas siguientes en orden.

```bash
.venv/bin/python -m duckworld.experiment --workers 4
.venv/bin/python -m duckworld.forecast
.venv/bin/python -m duckworld.demo
```

## Qué se mide

La política ONNX camina a una consigna frontal de 0,10 m/s. Tras 50–75 ciclos se aplica durante 60 ms una fuerza lateral de signo aleatorio y magnitud uniforme de 11 a 21 N. Al cesar la fuerza, el controlador recibe una consigna lateral constante de −0,14, 0 o +0,14 m/s. MuJoCo integra a 200 Hz, BAM actualiza los actuadores y la política opera a 50 Hz. Se reinicia el simulador para cada rama.

El modelo recibe 25 valores medidos en el simulador (altura, cuaternión, velocidad libre y posiciones articulares) más la acción candidata. Cinco redes con inicializaciones distintas aprenden a estimar 40 desplazamientos XYZ y una puntuación de caída. La altura inferior a 55 mm o la componente vertical del eje superior inferior a 0,35 en cualquier muestra marcan una caída. El criterio incluye la primera muestra.

- **Trayectoria**. Error medio de posición 3D en metros frente a extrapolación lineal de la velocidad inicial.
- **Riesgo**. Error cuadrático de probabilidad (Brier) frente a la prevalencia de entrenamiento. Menor es mejor. Los porcentajes del vídeo son estimaciones sin calibración externa.
- **Decisión**. Se elige el menor riesgo estimado. La referencia fija minimiza las caídas de validación. El oráculo conoce los tres resultados y proporciona el mínimo posible para estas acciones. En caso de empate se usa la primera acción.
- **Incertidumbre**. Se remuestrean 10 000 veces los 40 grupos completos de prueba. Un intervalo que incluya cero impide afirmar una reducción concluyente.

El vídeo muestra a media velocidad los primeros cuatro grupos de prueba con desenlaces diferentes, o todos los disponibles si hay menos. La línea azul estima la altura y la amarilla muestra el registro de MuJoCo. La cámara sigue al robot. Las métricas usan todos los grupos, incluidos los que terminan igual.

## Alcance

En el piloto con fuerzas entre −6 y 6 N no se observó ninguna caída. El [informe del piloto](docs/pilot/weak-push.json) explica por qué se cambió de distribución y se reservaron otras semillas. Los empujones son pruebas virtuales de estrés. El modelo recibe estado privilegiado y evalúa una orden aislada sobre suelo plano. En este piloto quedan pendientes la comparación con PhysX y la validación física. No usar estos valores de fuerza como protocolo para hardware.

## Resultado de la primera campaña

240 estados de partida, 720 trayectorias y 75 grupos en los que la acción cambió el resultado. Se usaron 160 grupos para ajustar los pesos, 40 para seleccionarlos y 40 para la evaluación final.

| Medida en prueba | Modelo | Referencia |
|---|---:|---:|
| Error medio de posición del tronco | 10,84 mm | 180,12 mm a velocidad constante |
| Brier sobre 120 ramas | 0,0311 | 0,2497 con frecuencia fija |
| Caídas por 40 decisiones | 14 | 16 con la mejor orden fija de validación y 18 con orden neutra |

En tres casos se evitó una caída respecto a la mejor orden fija y en uno se produjo una caída adicional. El intervalo bootstrap del 95 % para la reducción va de −5 a +15 puntos porcentuales. No hay evidencia concluyente de una mejora en control. En 13 casos las tres acciones fallaron.

**NO FALL** significa que no se cruzó el umbral durante 800 ms. El robot puede terminar inclinado o caer después. La siguiente prueba debe observar la recuperación durante más tiempo, exigir estabilidad sostenida y ampliar la variedad de estados iniciales. Las 26 duraciones posibles de marcha previa reducen la diversidad de la prueba. No se ha medido generalización a otros suelos ni a otros motores físicos.
