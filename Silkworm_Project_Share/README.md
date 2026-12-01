# Silkworm Disease Detection

A local Streamlit app for silkworm image inference using a custom-trained
Ultralytics YOLOv8 object-detection model. The app runs inference locally and
does not call external APIs or require API keys.

## Project structure

```text
.
├── app.py
├── setup.bat
├── startapp.bat
├── HOW_TO_USE.txt
├── verify_model.py         # Reads checkpoint metadata and audits sample images
├── Silkworm_Model_Audit.ipynb # Executable checkpoint and graph review
├── Silkworm_Model_Audit.pdf   # Generated audit summary and training graphs
├── models/
│   └── best.pt              # Add your trained model here
├── sample_images/
│   ├── healthy/             # Raw, unboxed healthy examples
│   ├── diseased/            # Raw, unboxed diseased examples
│   └── not_silkworm/        # No-silkworm smoke-test image
├── report_assets/
│   ├── results.png          # Optional training graph
│   └── confusion_matrix.png # Optional confusion matrix
├── requirements.txt
└── README.md
```

`report_assets/` is reserved for training outputs and is not required for
inference.

`sample_images/healthy/` and `sample_images/diseased/` contain raw, unboxed
dataset images organized by class and ready to upload in the app. Each folder
contains 10 examples. `sample_images/not_silkworm/` contains a synthetic blank
image for checking the no-detection path; it is a smoke-test fixture, not a
dataset photo. These demo examples are not a substitute for full validation.

## Architecture

The app loads a custom YOLOv8 object-detection model through Ultralytics and
uses it to locate silkworms and predict their class labels. The health check is
performed in two steps:

1. If there are no detected bounding boxes, the app reports that no silkworm
   was detected.
2. Otherwise, any detected class other than `healthy` (case-insensitive) is
   reported as disease; if every detection is `healthy`, the app reports
   healthy. The confidence threshold can be adjusted in the sidebar.

The expected training data is the Roboflow silkworm disease dataset used to
train/export your custom model. The model's class names must include `healthy`
for healthy detections; disease class names are taken from the model itself.

## Model Performance

Validation results for YOLOv8n trained for 25 epochs at 640px on 3,989 images
and validated on 499 images:

| Class | Precision | Recall | mAP@50 | mAP@50-95 |
|---|---:|---:|---:|---:|
| Overall | 90.0% | 89.9% | **94.5%** | 64.6% |
| Grasserie (Diseased) | 85.8% | 82.6% | **90.7%** | — |
| Healthy | 94.2% | 97.2% | **98.4%** | — |

Inference speed: ~3.0 ms per image.

YOLO object detection does not provide a single classification-style accuracy
in this checkpoint. The saved validation performance is represented by the
precision, recall, and mAP values above. The separate live audit reports exact
agreement on the small bundled sample set and labels it separately.

## Run locally

Python 3.10 or newer is recommended.

1. Copy your trained `best.pt` file to `models/best.pt`. As a fallback, the
   app also checks for `best.pt` in the project root.
2. Create and activate a virtual environment:

   **Windows PowerShell**

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS/Linux**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies (an internet connection may be needed for this
   initial install):

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Start the app:

   ```bash
   streamlit run app.py
   ```

After dependencies and the model are available locally, image inference does
not require internet access. Uploaded images are processed by the local model.

## Live model audit

Run `python verify_model.py` (or click **Run Live Model Verification** in the
app's Live Model Audit section) to read training metadata from `models/best.pt`
and evaluate the images in `sample_images/`. Results clearly separate the
checkpoint's original YOLO validation precision/recall/mAP from exact
three-way agreement on the bundled sample images. The sample-set result is a
demo check only, not a replacement for independent held-out validation. The
report also shows disease-positive sample precision/recall, a confusion matrix,
and measured average inference time.

Open `Silkworm_Model_Audit.ipynb` in VS Code or Jupyter and run all cells to
re-read the checkpoint, rerun the sample audit, display the saved training
graphs, and regenerate `Silkworm_Model_Audit.pdf`. The saved PDF is a generated
checkpoint/sample audit, not a record proving who performed the historical
training.
