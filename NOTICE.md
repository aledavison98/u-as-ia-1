# Avisos de terceros

## Modelo de segmentación de uñas (`nail_seg.onnx`)
- Origen: https://huggingface.co/nngeek195/nail-segmentation-v1 (autor: nngeek195), U-Net, licencia MIT declarada en su ficha.
- Convertido a ONNX sin reentrenar por el proyecto https://github.com/shacokent/fingertip (revisión del repositorio al 2026-12-13).
- Datos de entrenamiento: "Nail Segmentation Dataset" (Muhammad Hammad, Kaggle), dominio público (CC0).
- Sesgo posible por cámara, luz y tonos de piel: hay que validarlo con las manos de las clientas.

## Otras librerías (se cargan desde jsDelivr)
- MediaPipe Tasks Vision (Google), licencia Apache 2.0, y su modelo `hand_landmarker`.
- ONNX Runtime Web (Microsoft), licencia MIT.
- qrcode-generator (Kazuhiko Arase), licencia MIT (incluida dentro de `index.html`).
- nail_seg_v2.onnx: afinado a partir del modelo MIT original con medidas/recortes de videos propios (sin guardar imágenes en este repositorio).
- nail_seg_v3.onnx / nail_seg_v3b.onnx: afinado con recortes de videos propios con uñas de color (v3b es el mismo modelo, preparado para leer varias uñas a la vez).
- nail_seg_v4.onnx: afinado además con "Small dataset for nails segmentation" de vpapenko (https://github.com/vpapenko/nails-segmentation-dataset), licencia CC0 1.0 (dominio público), y con aumentos de tono de piel para manos de todos los tonos.

## Modelo v5 (nail_seg_v5.onnx)
Ajuste fino de v4c con recortes de cuatro datasets públicos de Roboflow Universe, todos con licencia CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/). Se usaron las imágenes y sus contornos de uña, recortados y girados:
- "Nail" — nhi-tz2cg — https://universe.roboflow.com/nhi-tz2cg/nail-bheyh
- "Nail" — sample-4lz0a — https://universe.roboflow.com/sample-4lz0a/nail-f6nzo
- "nail-area-segmentation" — q1noisy-bird — https://universe.roboflow.com/q1noisy-bird/nail-area-segmentation-9vxjq
- "nail-segmentation" — q1noisy-bird — https://universe.roboflow.com/q1noisy-bird/nail-segmentation-vic7o

## Diseños del catálogo (catalog/)
Recortes de fotos de trabajos propios de la mamá de Rambo, usados con su permiso.

## Modelo v6 (nail_seg_v6.onnx)
Ajuste fino de v5 agregando ~3,000 recortes de uñas pintadas (videos propios de Rambo, marcados automáticamente por color con los puntos de la mano de la telemetría) y cambio de color aleatorio de la uña para que el modelo no aprenda un color específico.
