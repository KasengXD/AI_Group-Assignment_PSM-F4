"""
Train YOLO26 nano on D-Fire and export the results the app needs.

Works in a KAGGLE notebook (recommended: the dataset is already there) or in
Google Colab. Paste the sections into separate cells, or upload this file and
run:  !python train_colab.py

Kaggle (recommended)
1. Open the dataset page (sayedgamal99/smoke-fire-detection-yolo) and click
   "New Notebook", or add it to a notebook with "Add Input".
2. Settings (right panel): Accelerator = GPU T4 x2 or P100, Internet = On
   (Internet needs a phone-verified Kaggle account).
3. Run. DATA_ROOT is found automatically under /kaggle/input.
4. Download best.pt and the results/ folder from the Output tab
   (/kaggle/working/fire_project).

Colab
1. Upload/unzip the dataset to Google Drive and set COLAB_DATA_ROOT below.
2. Runtime > Change runtime type > GPU, mount Drive, run.

The dataset can have either layout; both are detected:
  <root>/train/images ...            (original D-Fire)
  <root>/data/train/images ...       (Kaggle smoke-fire-detection-yolo)
Classes: 0 = smoke, 1 = fire.

Outputs (in OUT_DIR)
- best.pt                    -> copy to the app's models/best.pt
- results/metrics.json       -> copy the whole results/ folder into the app
- results/plots/*.png
"""
# ---------------------------------------------------------------- cell 1 ----
# !pip install -q ultralytics
# Colab only: from google.colab import drive; drive.mount("/content/drive")

import json
import random
import shutil
from pathlib import Path

from ultralytics import YOLO

ON_KAGGLE = Path("/kaggle/input").exists()
COLAB_DATA_ROOT = Path("/content/drive/MyDrive/D-Fire")  # TODO (Colab only)

DATA_ROOT = Path("/kaggle/input") if ON_KAGGLE else COLAB_DATA_ROOT
OUT_DIR = Path("/kaggle/working/fire_project") if ON_KAGGLE \
    else Path("/content/drive/MyDrive/fire_project")
BASE_MODEL = "yolo26n.pt"   # nano: fast enough for Streamlit Cloud (CPU)
EPOCHS = 50
IMGSZ = 640
BATCH = 32                  # lower to 16 if Colab runs out of GPU memory
FRACTION = 1.0              # e.g. 0.5 to train on half the images if time is short
SEED = 42

OUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- cell 2 ----
# Find the folder that holds train/ val/ test/, check the counts, and write a
# data.yaml with the right paths (the yaml shipped with the Kaggle copy points
# at the uploader's own folder, so it is not used).


def find_split_root(root: Path) -> Path:
    candidates = [root, root / "data", *root.glob("*"), *root.glob("*/*"), *root.glob("*/*/*")]
    for c in candidates:
        if (c / "train" / "images").is_dir():
            return c
    raise FileNotFoundError(f"No train/images folder found under {root}")


SPLIT_ROOT = find_split_root(DATA_ROOT)
print("Dataset folder:", SPLIT_ROOT)
for split in ["train", "val", "test"]:
    folder = SPLIT_ROOT / split / "images"
    print(f"  {split:5s}: {len(list(folder.glob('*'))) if folder.exists() else 'missing'} images")
# Kaggle copy should show train 14122, val 3099, test 4306 (= D-Fire's 21,527).
# Original D-Fire has no val/: train 17221, test 4306.


def make_val_split(root: Path, share: float = 0.10) -> None:
    """Only for the original D-Fire download, which has no val/ folder.
    Moves 10% of train into val/ (images with their labels), once."""
    val_img, val_lbl = root / "val" / "images", root / "val" / "labels"
    if val_img.exists() and any(val_img.iterdir()):
        print("val/ already exists, keeping it")
        return
    val_img.mkdir(parents=True, exist_ok=True)
    val_lbl.mkdir(parents=True, exist_ok=True)
    images = sorted((root / "train" / "images").glob("*"))
    random.Random(SEED).shuffle(images)
    for img in images[: int(len(images) * share)]:
        lbl = root / "train" / "labels" / (img.stem + ".txt")
        shutil.move(str(img), val_img / img.name)
        if lbl.exists():
            shutil.move(str(lbl), val_lbl / lbl.name)
    print(f"Moved {int(len(images) * share)} images to val/")


if not (SPLIT_ROOT / "val" / "images").is_dir():
    if ON_KAGGLE:
        raise RuntimeError("No val/ folder, and /kaggle/input is read-only. "
                           "Use the Kaggle copy that includes val/.")
    make_val_split(SPLIT_ROOT)

data_yaml = OUT_DIR / "dfire.yaml"
data_yaml.write_text(
    f'path: "{SPLIT_ROOT}"\n'
    "train: train/images\n"
    "val: val/images\n"
    "test: test/images\n"
    "names:\n  0: smoke\n  1: fire\n"
)

# ---------------------------------------------------------------- cell 3 ----
# Train. save_period writes checkpoints to Drive so a Colab disconnect does not
# lose everything. To continue after a disconnect:
#   YOLO(OUT_DIR / "runs/yolo26n_dfire/weights/last.pt").train(resume=True)
model = YOLO(BASE_MODEL)
model.train(
    data=str(data_yaml), epochs=EPOCHS, imgsz=IMGSZ, batch=BATCH, fraction=FRACTION,
    project=str(OUT_DIR / "runs"), name="yolo26n_dfire", exist_ok=True,
    patience=15, save_period=5, seed=SEED,
)
run_dir = OUT_DIR / "runs" / "yolo26n_dfire"
best = run_dir / "weights" / "best.pt"

# ---------------------------------------------------------------- cell 4 ----
# Evaluate on the TEST split (never used in training) and export results.
best_model = YOLO(str(best))
metrics = best_model.val(data=str(data_yaml), split="test", imgsz=IMGSZ, plots=True)

results_dir = OUT_DIR / "results"
plots_dir = results_dir / "plots"
plots_dir.mkdir(parents=True, exist_ok=True)

per_class = {}
for i, name in metrics.names.items():
    p, r, ap50, ap = metrics.box.class_result(i)
    per_class[name] = {"precision": float(p), "recall": float(r),
                       "mAP50": float(ap50), "mAP50_95": float(ap)}

test_images = len(list((SPLIT_ROOT / "test" / "images").glob("*")))
summary = {
    "model": BASE_MODEL.replace(".pt", ""),
    "epochs": EPOCHS,
    "imgsz": IMGSZ,
    "test_images": test_images,
    "test": {
        "mAP50": float(metrics.box.map50),
        "mAP50_95": float(metrics.box.map),
        "precision": float(metrics.box.mp),
        "recall": float(metrics.box.mr),
    },
    "per_class": per_class,
}
(results_dir / "metrics.json").write_text(json.dumps(summary, indent=2))

for png in Path(metrics.save_dir).glob("*.png"):     # confusion matrix, PR curve...
    shutil.copy(png, plots_dir / png.name)
if (run_dir / "results.png").exists():               # training curves
    shutil.copy(run_dir / "results.png", plots_dir / "results.png")

shutil.copy(best, OUT_DIR / "best.pt")
print(json.dumps(summary, indent=2))
print(f"\nDone. Copy {OUT_DIR / 'best.pt'} to the app's models/ folder and "
      f"{results_dir} to the app's results/ folder.")
