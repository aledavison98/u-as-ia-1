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
