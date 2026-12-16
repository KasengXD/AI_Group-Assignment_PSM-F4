# ASAPWatch: UMPSA Gambang Campus Safety Watch

AI fire & smoke detection for campus CCTV, built for BSD3513 Introduction to
Artificial Intelligence.

**AI detects → a person confirms → the team responds.**

- A YOLO26 nano model, trained on the D-Fire dataset, finds fire and smoke in camera frames.
- An **alert rule** raises an alarm only when fire or smoke stays above a confidence threshold for several frames in a row, which cuts false alarms from fog, sunsets and steam.
- A **security console** lets the officer confirm the fire or mark a false alarm, then shows a patrol route and an evacuation route (A* search on OpenStreetMap paths), who to call and a ready-to-send evacuation message.

> Camera feeds are simulated with D-Fire videos. Routes are indicative and use assumed assembly points until UMPSA's real ones are added.

Live app: `[add your Streamlit URL]`

## Pages

| Page | What it does |
|---|---|
| Campus Watch (opens first) | Security console: simulated camera feed, alert, confirm or false alarm, campus map with walking paths and routes, contacts, evacuation message, alert log |
| Detect | Run the model on an uploaded image or video; compare single-frame alerts with the alert rule |
| Model Performance | Test-set metrics, confusion matrix, PR curve, alert-rule evaluation |
| About | Problem, how it works, setup status |

## Folder structure

```
app.py                     entry point (navigation)
app_pages/                 home.py, detect.py, campus_watch.py, performance.py
core/
  config.py                ALL settings you edit: coordinates, contacts, thresholds
  detector.py              YOLO inference, alert rule, video reader
  routing.py               A* / Dijkstra shortest routes, fire-area blocking
  maps.py                  folium campus map (paths, cameras, routes)
  state.py                 incident and log state
  notify.py                Telegram test-group message (optional)
  theme.py                 UMPSA colours and styled components
scripts/
  train_colab.py           train on D-Fire in Colab, export metrics + plots
  eval_alert_rule.py       single-frame vs alert-rule comparison
  build_campus_graph.py    download campus walking paths (osmnx)
models/best.pt             your trained weights (add)
demo_videos/cam01.mp4 ...  short D-Fire clips, one per camera (add)
demo_images/               D-Fire test images + UMPSA trial photos (add)
data/umpsa_walk.graphml    campus paths (made by the script)
results/                   metrics.json, plots/, alert_rule_eval.csv (from scripts)
assets/umpsa_logo.png      official UMPSA logo (add)
```

## Setup, step by step

1. **Install** (Python 3.10–3.12):
   ```
   pip install -r requirements.txt
   ```
2. **Train the model** with `scripts/train_colab.py`, ideally in a Kaggle notebook with the Kaggle copy of D-Fire attached (no upload needed; Colab also works). Copy `best.pt` to `models/` and the `results/` folder into this repo.
3. **Demo videos:** pick 5 short D-Fire surveillance clips (10–20 s), rename them `cam01.mp4` … `cam05.mp4` and put them in `demo_videos/`. Give CAM-03 a clip where fire appears clearly after a few seconds, so the alert triggers at a predictable moment.
4. **Coordinates:** all camera, security post and assembly point positions are set in `LOCATIONS` in `core/config.py` (from Google Maps).
5. **Campus paths:** `pip install osmnx`, then `python scripts/build_campus_graph.py`. Commit `data/umpsa_walk.graphml`.
6. **Alert-rule evaluation (optional but recommended):** list clips in `results/video_labels.csv` and run `python scripts/eval_alert_rule.py`.
7. **Logo:** add the official UMPSA logo as `assets/umpsa_logo.png`.
8. **Run:**
   ```
   streamlit run app.py
   ```

Without steps 4–6 the app still runs: it shows placeholder positions, straight-line routes and a note where data is missing.

## Deploy on Streamlit Community Cloud

1. Push the repo to GitHub (including `models/best.pt`, demo videos, `data/` and `results/`; keep videos short so the repo stays small).
2. On share.streamlit.io, create an app from the repo with `app.py` as the main file.
3. Optional: add Telegram test-group secrets (see `.streamlit/secrets.toml.example`).

`packages.txt` installs the system libraries OpenCV needs on Streamlit Cloud.

## Colours

Blue `#1A478F`, teal `#009FA0` and yellow `#FDD301` are taken from the official UMPSA logo file (`assets/umpsa_logo.png`).

## Credits

- D-Fire dataset: https://github.com/gaiasd/DFireDataset (cite the authors' paper)
- Ultralytics YOLO26: https://docs.ultralytics.com
- Map data © OpenStreetMap contributors
