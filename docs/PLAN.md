# MicroDuck en MuJoCo · Experimentos de predicción y navegación

[Guía de navegación RGB](VISION.md)

## Decisión y alcance

La pregunta inicial es si anticipar la respuesta del cuerpo a una orden lateral permite evitar caídas. Ya disponemos de locomoción ONNX y simulación articulada con BAM. Empezar por esta decisión permite medir el valor del predictor antes de añadir cámaras y lenguaje. Parkour y recuperación necesitarán estimar estabilidad. El gemelo digital permitirá contrastar motores de física. La cooperación y Genesis dependen de varias habilidades ya validadas.

## Etapas y criterios de paso

| Etapa | Trabajo y módulos | Evidencia para avanzar |
|---|---|---|
| 0 · Reproducción | scene y control. Verificar unidades SI, modelo, política y pasos de 5 ms. | Robot libre, 14 articulaciones y cuatro subpasos por orden. Misma condición inicial en las tres ramas. |
| 1 · Datos | experiment. Aplicar empujones laterales de 60 ms y registrar 40 pasos posteriores. | 240 grupos completos, tres acciones por grupo, estados finitos y casos donde cambia el desenlace. |
| 2 · Modelo | forecast. Predecir trayectoria del tronco y riesgo de caída a 0,8 s desde el estado y la acción. | Comparar error medio de trayectoria con velocidad constante y puntuación de Brier con frecuencia de entrenamiento. Debe mejorar ambas referencias en prueba reservada. |
| 3 · Decisión | Comparar elección de menor riesgo, orden neutra, mejor orden fija de validación y oráculo. | Publicar mejoras y retrocesos emparejados. Antes de afirmar mejora exigir un intervalo del 95 % favorable frente a la mejor fija en escenarios nuevos. Si falla, revisar cobertura y calibración. |
| 4 · Control continuo | Introducir historia temporal, predicción de secuencias y MPC con órdenes limitadas. | Medir caídas por metro, avance y latencia p95 inferior a 20 ms si se planifica a 50 Hz. Comparar a igual velocidad y limitar paradas oportunistas. |
| 5 · Percepción | Entrenar con IMU, articulaciones y cámara frontal. Separar el estado privilegiado del observador. | Reservar terrenos completos y probar pérdida de imagen, retrasos y ruido. Comparar propiocepción sola y fusión visual. |
| 6 · Isaac Sim | Replicar geometría, masas, límites, esfuerzo, fricción y orden articular. Integrar el controlador con PhysX. | Verificar respuesta a escalón y marcha antes de evaluar empujones. Publicar diferencias por motor y vídeo de ambas simulaciones en lazo cerrado. |
| 7 · Distribución | Preparar pesos exportables, grabación de cámara, render PBR y paquete de reproducción. | Probar instalación limpia, trazabilidad de licencias, hashes y evaluación reproducible. Revisar antes de publicar en GitHub o Hugging Face. |

## Separación de responsabilidades

- **Simulación** produce estados y contactos. La política motora existente convierte consignas en objetivos articulares. El predictor nunca escribe la pose del cuerpo.
- **Datos** conservan semillas y estados completos. Una semilla y sus tres acciones permanecen en una única partición. Se asignan 1000–1159 a entrenamiento, 1160–1199 a validación y 1200–1239 a prueba.
- **Aprendizaje** normaliza solo con entrenamiento. La validación selecciona pesos. La prueba se reserva para informar y no se reutilizará para ajustar versiones futuras.
- **Evaluación** distingue la predicción de una decisión aislada del control continuo. Se conservan fallos y aciertos. La fuerza aplicada solo sirve para auditoría.
- **Visualización** usa la trayectoria medida para el vídeo y una capa separada para las hipótesis. Las escenas de presentación nunca alimentan las métricas.

## Dependencias y riesgos

El registro y las pruebas empiezan en CPU. La RTX 4090 Laptop se reserva para lotes grandes, RTX y percepción. Perfilar memoria y latencia antes de elegir un modelo visual. Si los empujones producen casi siempre el mismo resultado para todas las acciones, revisar el rango con datos de desarrollo y abrir una partición de prueba nueva. Si los motores discrepan, contrastar primero actuadores y contactos.

## Repositorios posteriores

Mantener este proyecto autónomo. Abrir microduck-digital-twin al consolidar la interfaz física, microduck-recovery y microduck-visual-parkour al validar el predictor. microduck-vla-brain dará objetivos de alto nivel. microduck-cooperative-agents se evaluará con dos robots. microduck-genesis integrará versiones fijadas y una misión completa. Cada repositorio conservará escenario, política, entrenamiento y pruebas propias.

## Estado de la etapa 4 · Gimnasio predictivo

El [experimento de navegación](GIMNASIO.md) ya funciona en lazo cerrado con un banco de siete trayectorias calibradas y mapa conocido. El giro no utiliza el clasificador de empujones. Se ha medido el rendimiento de la ventana a 25 fps, pendiente de caracterizar la latencia p95 de cada ciclo de control. La percepción y la validación en Isaac Sim siguen abiertas.
