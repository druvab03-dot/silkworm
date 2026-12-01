from pathlib import Path
from statistics import mean
from time import perf_counter
from typing import Any

import torch
from PIL import Image
from ultralytics import YOLO


ROOT_DIR = Path(__file__).resolve().parent
MODEL_PATH = ROOT_DIR / "models" / "best.pt"
SAMPLE_DIR = ROOT_DIR / "sample_images"
CONFIDENCE_THRESHOLD = 0.45
CLASS_ORDER = ("HEALTHY", "DISEASED", "NO_DETECTION")
EXPECTED_BY_FOLDER = {
    "healthy": "HEALTHY",
    "diseased": "DISEASED",
    "not_silkworm": "NO_DETECTION",
}
SUPPORTED_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


def _format_value(value: Any) -> str:
    return "Not available" if value is None else str(value)


def run_verification(model: YOLO | None = None) -> dict[str, Any]:
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}")

    checkpoint = torch.load(
        str(MODEL_PATH),
        map_location="cpu",
        weights_only=False,
    )
    if not isinstance(checkpoint, dict):
        raise TypeError("The model checkpoint does not contain a metadata dictionary.")

    loaded_model = model or YOLO(str(MODEL_PATH))
    train_args = checkpoint.get("train_args") or {}
    train_metrics = checkpoint.get("train_metrics") or {}
    checkpoint_model = checkpoint.get("ema") or checkpoint.get("model")
    class_names = getattr(checkpoint_model, "names", None) or loaded_model.names
    parameter_count = sum(parameter.numel() for parameter in loaded_model.model.parameters())

    best_fitness = train_metrics.get("fitness")
    if best_fitness is None:
        best_fitness = checkpoint.get("best_fitness")

    metadata = {
        "Training Date": checkpoint.get("date"),
        "Epochs trained": train_args.get("epochs"),
        "Image Size": train_args.get("imgsz"),
        "Batch Size": train_args.get("batch"),
        "Best Validation Fitness": best_fitness,
        "Total Parameters": parameter_count,
        "Class Names": class_names,
        "Validation Precision": train_metrics.get("metrics/precision(B)"),
        "Validation Recall": train_metrics.get("metrics/recall(B)"),
        "Validation mAP@50": train_metrics.get("metrics/mAP50(B)"),
        "Validation mAP@50-95": train_metrics.get("metrics/mAP50-95(B)"),
    }

    records: list[dict[str, Any]] = []
    for folder, expected in EXPECTED_BY_FOLDER.items():
        folder_path = SAMPLE_DIR / folder
        if not folder_path.is_dir():
            raise FileNotFoundError(f"Sample folder not found: {folder_path}")
        image_paths = sorted(
            path
            for path in folder_path.iterdir()
            if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_SUFFIXES
        )
        if not image_paths:
            raise ValueError(f"No supported images found in {folder_path}")

        for image_path in image_paths:
            with Image.open(image_path) as source:
                image = source.convert("RGB")
            started_at = perf_counter()
            result = loaded_model.predict(
                image,
                conf=CONFIDENCE_THRESHOLD,
                verbose=False,
            )[0]
            inference_ms = (perf_counter() - started_at) * 1000
            if len(result.boxes) == 0:
                predicted = "NO_DETECTION"
                detected_classes: list[str] = []
            else:
                detected_classes = [
                    str(loaded_model.names[int(box.cls[0])])
                    for box in result.boxes
                ]
                predicted = (
                    "DISEASED"
                    if any(name.casefold() != "healthy" for name in detected_classes)
                    else "HEALTHY"
                )
            records.append(
                {
                    "folder": folder,
                    "image": image_path.name,
                    "expected": expected,
                    "predicted": predicted,
                    "correct": expected == predicted,
                    "detected_classes": detected_classes,
                    "inference_ms": inference_ms,
                }
            )

    total_tested = len(records)
    correct_predictions = sum(record["correct"] for record in records)
    true_positive = sum(
        record["expected"] == "DISEASED" and record["predicted"] == "DISEASED"
        for record in records
    )
    false_positive = sum(
        record["expected"] != "DISEASED" and record["predicted"] == "DISEASED"
        for record in records
    )
    false_negative = sum(
        record["expected"] == "DISEASED" and record["predicted"] != "DISEASED"
        for record in records
    )
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0

    confusion_matrix = {
        expected: {
            predicted: sum(
                record["expected"] == expected and record["predicted"] == predicted
                for record in records
            )
            for predicted in CLASS_ORDER
        }
        for expected in CLASS_ORDER
    }
    per_folder = {
        folder: {
            "total": sum(record["folder"] == folder for record in records),
            "correct": sum(record["folder"] == folder and record["correct"] for record in records),
        }
        for folder in EXPECTED_BY_FOLDER
    }

    return {
        "metadata": metadata,
        "records": records,
        "metrics": {
            "total_tested": total_tested,
            "correct_predictions": correct_predictions,
            "accuracy": correct_predictions / total_tested,
            "precision": precision,
            "recall": recall,
            "average_inference_ms": mean(record["inference_ms"] for record in records),
            "per_folder": per_folder,
            "confusion_matrix": confusion_matrix,
            "disease_counts": {
                "true_positive": true_positive,
                "false_positive": false_positive,
                "false_negative": false_negative,
            },
        },
    }


def print_report(report: dict[str, Any]) -> None:
    print("LIVE CHECKPOINT METADATA")
    for label, value in report["metadata"].items():
        print(f"{label}: {_format_value(value)}")

    metadata = report["metadata"]
    print("\nMODEL VALIDATION PERFORMANCE (YOLO OBJECT-DETECTION METRICS)")
    for label in (
        "Validation Precision",
        "Validation Recall",
        "Validation mAP@50",
        "Validation mAP@50-95",
    ):
        value = metadata[label]
        formatted = f"{value * 100:.2f}%" if value is not None else "Not available"
        print(f"{label}: {formatted}")
    print("YOLO detection validation reports precision/recall/mAP, not one classification accuracy.")

    metrics = report["metrics"]
    print(f"\nBUNDLED SAMPLE-SET RESULTS (confidence={CONFIDENCE_THRESHOLD:.2f})")
    print("Accuracy here means exact agreement with the three sample-folder labels; it is not validation accuracy.")
    print(
        f"{'Total Tested':<24}{'Correct Predictions':<24}{'Accuracy %':<16}"
        f"{'Precision*':<16}{'Recall*':<12}{'Avg Speed (ms/image)'}"
    )
    print(
        f"{metrics['total_tested']:<24}{metrics['correct_predictions']:<24}"
        f"{metrics['accuracy'] * 100:<16.2f}{metrics['precision'] * 100:<16.2f}"
        f"{metrics['recall'] * 100:<12.2f}{metrics['average_inference_ms']:.2f}"
    )
    print("* Precision and recall treat DISEASED as the positive class.")

    print("\nPER-FOLDER RESULTS")
    for folder, values in metrics["per_folder"].items():
        print(f"{folder}: {values['correct']}/{values['total']} correct")

    print("\nCONFUSION MATRIX (rows=expected, columns=predicted)")
    print(f"{'Expected':<18}" + "".join(f"{label:<16}" for label in CLASS_ORDER))
    for expected in CLASS_ORDER:
        row = metrics["confusion_matrix"][expected]
        print(f"{expected:<18}" + "".join(f"{row[label]:<16}" for label in CLASS_ORDER))


if __name__ == "__main__":
    print_report(run_verification())
