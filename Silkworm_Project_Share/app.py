from pathlib import Path

import streamlit as st
from PIL import Image
from ultralytics import YOLO

from verify_model import run_verification


ROOT_DIR = Path(__file__).resolve().parent
MODEL_PATHS = (ROOT_DIR / "models" / "best.pt", ROOT_DIR / "best.pt")


@st.cache_resource
def load_model(model_path: str) -> YOLO:
    return YOLO(model_path)


def find_model_path() -> Path | None:
    return next((path for path in MODEL_PATHS if path.is_file()), None)


st.set_page_config(page_title="Silkworm Disease Detection", page_icon="🐛", layout="wide")
st.title("Silkworm Disease Detection")
st.write("Upload a silkworm photo to check for visible disease using the trained YOLOv8 model.")

with st.sidebar:
    st.header("Detection settings")
    conf_threshold = st.slider(
        "Confidence threshold",
        min_value=0.10,
        max_value=0.95,
        value=0.45,
        step=0.05,
    )
    st.subheader("How it works")
    st.write(
        "1. YOLOv8 detects silkworms in the photo. "
        "2. Detected classes are checked: any class other than "
        '"healthy" is reported as diseased.'
    )

model_path = find_model_path()
if model_path is None:
    st.error(
        "Trained model not found. Place your best.pt file inside the models/ "
        "folder (models/best.pt)."
    )
    st.stop()

model = load_model(str(model_path))
uploaded_file = st.file_uploader(
    "Choose a silkworm image",
    type=["jpg", "jpeg", "png"],
)

if uploaded_file is not None:
    image = Image.open(uploaded_file).convert("RGB")

    st.subheader("Uploaded image")
    st.image(image, caption="Original image", width="stretch")

    results = model.predict(image, conf=conf_threshold)
    result = results[0]
    boxes = result.boxes

    if len(boxes) == 0:
        st.warning("No silkworm detected in this photo.")
        detections = []
    else:
        detections = [
            {
                "class": str(model.names[int(box.cls[0])]),
                "confidence": float(box.conf[0]),
            }
            for box in boxes
        ]
        diseased_detections = [
            detection
            for detection in detections
            if detection["class"].casefold() != "healthy"
        ]

        if diseased_detections:
            most_confident = max(
                diseased_detections, key=lambda detection: detection["confidence"]
            )
            st.error(
                f"DISEASED — {most_confident['class']} "
                f"({most_confident['confidence'] * 100:.1f}% confidence)"
            )
        else:
            highest_confidence = max(
                detection["confidence"] for detection in detections
            )
            st.success(f"HEALTHY ({highest_confidence * 100:.1f}% confidence)")

    st.subheader("Detected image")
    annotated_image = result.plot()[:, :, ::-1]
    st.image(annotated_image, caption="YOLOv8 detections", width="stretch")

    st.subheader("Detection summary")
    if detections:
        summary_rows = [
            {
                "Class": detection["class"],
                "Confidence (%)": f"{detection['confidence'] * 100:.1f}%",
            }
            for detection in detections
        ]
        st.table(summary_rows)
    else:
        st.caption("No bounding boxes to summarize.")

st.divider()
st.header("Live Model Audit")
st.write(
    "Read metadata directly from the trained checkpoint, then run inference "
    "across the images in all three sample folders."
)
if st.button("Run Live Model Verification"):
    with st.spinner("Inspecting checkpoint and evaluating sample images..."):
        try:
            audit = run_verification(model)
        except (FileNotFoundError, TypeError, ValueError, OSError, RuntimeError) as error:
            st.error(f"Model verification failed: {error}")
        else:
            st.subheader("Checkpoint metadata")
            st.table(
                [
                    {"Metadata": key, "Value": str(value)}
                    for key, value in audit["metadata"].items()
                ]
            )

            metadata = audit["metadata"]
            st.subheader("Model validation performance")
            st.caption(
                "These are the original YOLO object-detection validation metrics "
                "saved in the checkpoint. YOLO detection reports mAP, precision, "
                "and recall rather than a single classification accuracy."
            )
            st.table(
                [
                    {
                        "Validation Metric": label.replace("Validation ", ""),
                        "Value": (
                            f"{metadata[label] * 100:.2f}%"
                            if metadata[label] is not None
                            else "Not available"
                        ),
                    }
                    for label in (
                        "Validation Precision",
                        "Validation Recall",
                        "Validation mAP@50",
                        "Validation mAP@50-95",
                    )
                ]
            )

            metrics = audit["metrics"]
            st.subheader("Live bundled sample-set metrics")
            st.caption(
                "Sample-set accuracy is exact three-way app-result agreement with "
                "the sample-folder labels; it is not the model's original validation "
                "accuracy. Precision and recall treat DISEASED as the positive class."
            )
            st.table(
                [
                    {
                        "Total Tested": metrics["total_tested"],
                        "Correct Predictions": metrics["correct_predictions"],
                        "Accuracy (%)": f"{metrics['accuracy'] * 100:.2f}%",
                        "Precision (%)": f"{metrics['precision'] * 100:.2f}%",
                        "Recall (%)": f"{metrics['recall'] * 100:.2f}%",
                        "Average Inference Speed (ms/image)": (
                            f"{metrics['average_inference_ms']:.2f}"
                        ),
                    }
                ]
            )
            st.subheader("Results by expected folder")
            st.table(
                [
                    {
                        "Folder": folder,
                        "Total Images": values["total"],
                        "Correct Predictions": values["correct"],
                    }
                    for folder, values in metrics["per_folder"].items()
                ]
            )
            st.subheader("Confusion matrix")
            st.dataframe(metrics["confusion_matrix"], width="stretch")

            st.subheader("Training and validation graphs")
            graph_columns = st.columns(3)
            for column, filename, caption in zip(
                graph_columns,
                ("results.png", "confusion_matrix.png", "BoxPR_curve.png"),
                ("Training results", "Validation confusion matrix", "Validation Box PR curve"),
            ):
                graph_path = ROOT_DIR / "report_assets" / filename
                if graph_path.is_file():
                    column.image(str(graph_path), caption=caption, width="stretch")
                else:
                    column.warning(f"Graph not found: {filename}")

with st.expander("View Verification Code"):
    st.code(
        """checkpoint = torch.load(
    "models/best.pt",
    map_location="cpu",
    weights_only=False,
)
train_args = checkpoint["train_args"]
train_metrics = checkpoint["train_metrics"]
model = YOLO("models/best.pt")

print("Training Date:", checkpoint["date"])
print("Epochs:", train_args["epochs"])
print("Image Size:", train_args["imgsz"])
print("Batch Size:", train_args["batch"])
print("Best Validation Fitness:", train_metrics["fitness"])
print("Total Parameters:", sum(p.numel() for p in model.model.parameters()))
print("Class Names:", model.names)""",
        language="python",
    )
