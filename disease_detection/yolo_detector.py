"""
yolo_detector.py – YOLOv8 disease detection loader and predictor (Step 3).
Replaces the ResNet-18 classifier with ml_model/disease_model.pt.
"""
import os
from django.conf import settings
from PIL import Image

_yolo_model = None
_yolo_model_path = None


def load_yolo_model():
    """Lazily load and cache the Ultralytics YOLO model from settings.DISEASE_MODEL_FILE."""
    global _yolo_model, _yolo_model_path
    model_path = str(
        getattr(settings, 'DISEASE_MODEL_FILE', settings.BASE_DIR / 'ml_model' / 'disease_model.pt')
    )
    if not os.path.isfile(model_path):
        raise FileNotFoundError(f'YOLO model file not found: {model_path}')

    if _yolo_model is None or _yolo_model_path != model_path:
        from ultralytics import YOLO
        _yolo_model = YOLO(model_path)
        _yolo_model_path = model_path
    return _yolo_model


def detect_yolo(image_path: str) -> dict:
    """
    Run YOLOv8 inference on image_path.
    Returns:
      {
        'label': 'diseased' | 'healthy' | 'not_silkworm',
        'top_class': str | None,
        'confidence': float (0.0 to 100.0),
        'boxes': int,
      }
    """
    model = load_yolo_model()
    conf_thresh = float(getattr(settings, 'YOLO_CONF_THRESHOLD', 0.45))

    with Image.open(image_path) as src:
        img = src.convert('RGB')

    results = model.predict(img, conf=conf_thresh, verbose=False)
    boxes = results[0].boxes
    box_count = len(boxes)

    if box_count == 0:
        return {
            'label': 'not_silkworm',
            'top_class': None,
            'confidence': 0.0,
            'boxes': 0,
        }

    confs = [float(b.conf[0]) for b in boxes]
    classes = [str(model.names[int(b.cls[0])]) for b in boxes]
    top_idx = max(range(box_count), key=lambda i: confs[i])
    top_class = classes[top_idx]
    top_conf_pct = round(confs[top_idx] * 100.0, 2)

    # Map "Grasserie" (or any non-Healthy class) -> diseased, "Healthy" -> healthy
    is_diseased = any(cls_name.strip().lower() != 'healthy' for cls_name in classes)
    label = 'diseased' if is_diseased else 'healthy'

    return {
        'label': label,
        'top_class': top_class,
        'confidence': top_conf_pct,
        'boxes': box_count,
    }
