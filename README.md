# ASAPWatch — UMPSA Campus Fire & Smoke Detection System

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Web%20App-FF4B4B?logo=streamlit&logoColor=white)
![Computer Vision](https://img.shields.io/badge/AI-YOLO%20Object%20Detection-00A86B)
![Course](https://img.shields.io/badge/UMPSA-BSD3513%20Artificial%20Intelligence-003366)

**ASAPWatch (UMPSA Safety Watch)** is an AI-powered campus fire and smoke monitoring prototype developed for **BSD3513 Introduction to Artificial Intelligence** at **Universiti Malaysia Pahang Al-Sultan Abdullah (UMPSA)**. The system integrates real-time YOLO computer vision detection with automated geospatial graph routing for UMPSA Gambang to detect fire hazards early, filter false alarms, dispatch campus security, and guide occupants to safe assembly points.

🔗 **Live Deployed App:** `[Paste your Streamlit Community Cloud URL here]`

---

## Key Features

ASAPWatch is one scrolling page made of six full-screen sections. Scroll to move to the next section, or use the icon strip on the left.

- **Watch:** Starts a simulation from a **video** or a still **picture** on a simulated campus camera (such as `CAM-05 · KK1 / KK3 / Payung Putih`) and uses a custom-trained YOLO model (`models/best.pt`) to find `fire` and `smoke`. An operator then confirms the fire or marks a false alarm. **Alert settings** holds the false-alarm controls:
  - **Alert threshold:** Minimum detection confidence required (default: `0.50`, range `0.30` to `0.70`, set so the CAM-05 fire video still alerts at the maximum)
  - **Frames in a row for an alert:** Consecutive positive frames needed to raise an alert (default: `5`)
  - **Check every Nth frame:** Frame-sampling interval for speed (default: `4`)
- **Map:** Interactive Leaflet/Folium campus map with cameras, assembly points and security posts. After a fire is confirmed it draws the shortest security patrol route (orange) and the evacuation route (blue dashed), found with Dijkstra's algorithm on UMPSA's pedestrian paths while avoiding the fire area. Hold `Ctrl` while scrolling to zoom.
- **Respond:** Emergency numbers, a ready-to-send evacuation message (Telegram test group, or simulated) and the alert log.
- **Detect:** Upload an image or a short video, or use a sample, to test the model.
- **Results:** Test metrics (`results/metrics.json`) and every chart in `results/plots/`, each with its purpose and meaning.
- **About:** Project background, how it works, limitations and the demo footage disclaimer.

---

## Interface Preview

| Watch: an alert waiting for the operator | Results: how well the model works |
| :---: | :---: |
| ![Campus Watch Dashboard](screenshots/campus_watch.png) | ![Model Performance](screenshots/model_performance.png) |

---

## Repository Structure

```text
AI_Group-Assignment_PSM-F4/
├── app.py                        # Main Streamlit entry point: one page, six sections
├── requirements.txt              # Python package dependencies
├── packages.txt                  # System-level packages for cloud deployment
├── .streamlit/
│   ├── config.toml               # Streamlit theme, font and server settings
│   └── secrets.toml.example      # Template for alert/API credentials
├── app_pages/
│   ├── watch.py                  # Section 1: simulated CCTV, AI alert, operator decision
│   ├── campus_map.py             # Section 2: campus map and routes
│   ├── respond.py                # Section 3: who to call, evacuation message, alert log
│   ├── detect.py                 # Section 4: test the model on an image or video
│   ├── results.py                # Section 5: test metrics and explained charts
│   └── about.py                  # Section 6: project overview
├── core/
│   ├── charts.py                 # What each results chart means
│   ├── config.py                 # Camera coordinates, thresholds, and campus constants
│   ├── detector.py               # YOLO model loader and frame inference engine
│   ├── maps.py                   # Leaflet/Folium campus map & marker rendering
│   ├── nav.py                    # Icon strip and scrolling between sections
│   ├── notify.py                 # Emergency alert notification handler
│   ├── routing.py                # Shortest routes (security patrol & evacuation)
│   ├── state.py                  # Streamlit session state management
│   └── theme.py                  # Colours and styling
├── data/
│   ├── umpsa_walk.graphml        # UMPSA walking paths used for the routes
│   └── umpsa_walk.png            # Picture of those paths
├── models/
│   └── best.pt                   # Trained YOLO fire & smoke detection weights
├── scripts/
│   ├── train_colab.py            # YOLO model training pipeline
│   ├── build_campus_graph.py     # UMPSA pedestrian footpath graph builder
│   └── eval_alert_rule.py        # Consecutive-frame alert rule evaluation script
├── results/
│   ├── metrics.json              # Saved test metrics
│   └── plots/                    # Confusion matrices, PR/F1 curves, validation batches
├── screenshots/                  # Pictures used in this README
├── demo_images/                  # Camera pictures (cam01.jpg ...) and sample images
├── demo_videos/                  # Camera videos (cam01.mp4 ...)
└── assets/                       # ASAPWatch and UMPSA logos
```

---

## Adding Your Own Videos and Pictures

Name each file after its camera and upload it to the matching folder on GitHub (**Add file > Upload files**). No code change is needed. The Watch section shows only what exists: **Video**, **Picture**, or both to choose from. A camera with neither is left out there but stays on the map.

| Camera | Video in `demo_videos/` | Picture in `demo_images/` |
| :--- | :--- | :--- |
| CAM-01 | `cam01.mp4` | `cam01.jpg` |
| CAM-02 | `cam02.mp4` | `cam02.jpg` |
| CAM-03 | `cam03.mp4` | `cam03.jpg` |
| CAM-04 | `cam04.mp4` | `cam04.jpg` |
| CAM-05 | `cam05.mp4` | `cam05.jpg` |

- Videos can be `.mp4`, `.mov`, `.avi` or `.mkv`. Pictures can be `.jpg`, `.jpeg`, `.png` or `.webp`. The name must include the file ending.
- For more than one per camera, add a number: `cam01_2.jpg`, `cam01_3.jpg`.
- GitHub's upload page accepts files up to 25 MB. Clips of 10 to 30 seconds work best.
- A video needs several frames in a row above the threshold to raise an alert. A picture is checked once, so one score above the threshold is enough.

---

## Local Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/KasengXD/AI_Group-Assignment_PSM-F4.git
cd AI_Group-Assignment_PSM-F4
```

### 2. Create & Activate a Virtual Environment
Python 3.11 or newer is needed.

- **Windows (PowerShell):**
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

### 3. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Secrets *(Optional)*
If enabling external alert notifications, copy the example template and add your credentials:
```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

### 5. Launch the Web App
```bash
streamlit run app.py
```
Access the interface in your browser at `http://localhost:8501`.

---

## Model Performance Summary

YOLO26 nano (`yolo26n`), trained for 50 epochs at 640 px on the D-Fire dataset and tested on 4,306 D-Fire test images. The values come from `results/metrics.json`.

| Metric | Overall | Smoke | Fire |
| :--- | :---: | :---: | :---: |
| **mAP@0.50** | 0.776 | 0.835 | 0.717 |
| **mAP@0.50:0.95** | 0.448 | 0.518 | 0.377 |
| **Precision** | 0.785 | 0.839 | 0.730 |
| **Recall** | 0.717 | 0.786 | 0.648 |

The model finds smoke more reliably than fire. It learned from D-Fire images, not UMPSA footage.

---

## Project Team — Group `[Group Name]`

**Course:** BSD3513 Introduction to Artificial Intelligence (Semester I 2026/2027)  
**Faculty:** Pusat Sains Matematik, Universiti Malaysia Pahang Al-Sultan Abdullah (UMPSA)

| Name | Matric Number | Role |
| :--- | :--- | :--- |
| MOK KER QIN | SD24032 | Model Training & Evaluation |
| WONG KA SENG | SD24037 | Campus Graph & Routing Logic |
| WONG JIA YING | SD24048 | Streamlit UI & Cloud Deployment |
| CHAN WAN WEN | SD24059 | Testing & Technical Report |
