# ASAPWatch — UMPSA Campus Fire & Smoke Detection System

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Web%20App-FF4B4B?logo=streamlit&logoColor=white)
![Computer Vision](https://img.shields.io/badge/AI-YOLO%20Object%20Detection-00A86B)
![Course](https://img.shields.io/badge/UMPSA-BSD3513%20Artificial%20Intelligence-003366)

**ASAPWatch (UMPSA Safety Watch)** is an AI-powered campus fire and smoke monitoring prototype developed for **BSD3513 Introduction to Artificial Intelligence** at **Universiti Malaysia Pahang Al-Sultan Abdullah (UMPSA)**. The system integrates real-time YOLO computer vision detection with automated geospatial graph routing for UMPSA Gambang to detect fire hazards early, filter false alarms, dispatch campus security, and guide occupants to safe assembly points.

🔗 **Live Deployed App:** `[Paste your Streamlit Community Cloud URL here]`

---

## Key Features

- **Campus Watch (`Security → Campus Watch`):** Monitors campus CCTV feeds (such as `CAM-05 · KK1 / KK3 / Payung Putih`) using a custom-trained YOLO model (`models/best.pt`) to localize `fire` and `smoke` instances with real-time bounding boxes and confidence scores.
- **Temporal False-Alarm Filtering:** Provides interactive simulation controls to suppress transient false positives before triggering an emergency dispatch:
  - **Camera feed to play:** Switch between monitored campus camera streams
  - **Alert threshold:** Minimum detection confidence required (default: `0.50`)
  - **Frames in a row for an alert:** Consecutive positive frames needed to confirm an incident (default: `5`)
  - **Process every Nth frame:** Frame-sampling interval for real-time inference speed (default: `4`)
- **Interactive Campus Map & Emergency Routing:** Built over UMPSA's pedestrian footpath network using Leaflet/Folium with live status indicators and shortest-route search (Dijkstra's algorithm):
  - **Green markers:** Camera normal
  - **Red markers:** Active fire/smoke alert
  - **Blue flags:** Campus assembly points
  - **Dark blue shields:** Campus security posts
  - **Grey lines:** Pedestrian walking paths
  - **Orange line:** Shortest security patrol dispatch route to the triggered camera
  - **Blue dashed line:** Safest pedestrian evacuation route to the nearest assembly point
- **Custom Media Inference (`AI model → Detect`):** Upload standalone images or video clips for on-demand fire and smoke detection.
- **Evaluation Dashboard (`AI model → Model Performance`):** Visualizes validation metrics (`results/metrics.json`), training loss/mAP curves, confusion matrices, and Precision-Recall / F1 curves.
- **Project Overview (`Project → About`):** Summarizes system background, campus deployment scope, and project objectives.

---

## Interface Preview

> *Create a `screenshots/` folder in this repository and upload your interface screenshots using the filenames below.*

| Campus Watch & Emergency Routing | Model Performance Dashboard |
| :---: | :---: |
| ![Campus Watch Dashboard](screenshots/campus_watch.png) | ![Model Performance](screenshots/model_performance.png) |

---

## Repository Structure

```text
umpsa-safety-watch/
├── app.py                        # Main Streamlit entry point & sidebar navigation
├── requirements.txt              # Python package dependencies
├── packages.txt                  # System-level packages for cloud deployment
├── .streamlit/
│   ├── config.toml               # Streamlit theme and server settings
│   └── secrets.toml.example      # Template for alert/API credentials
├── app_pages/
│   ├── campus_watch.py           # Live/simulated CCTV monitor & interactive campus map
│   ├── detect.py                 # Custom image & video upload inference page
│   ├── performance.py            # Validation metrics & evaluation plots viewer
│   └── home.py                   # Project overview ("About") page
├── core/
│   ├── config.py                 # Camera coordinates, thresholds, and campus constants
│   ├── detector.py               # YOLO model loader and frame inference engine
│   ├── maps.py                   # Leaflet/Folium campus map & marker rendering
│   ├── notify.py                 # Emergency alert notification handler
│   ├── routing.py                # Campus graph pathfinding (security patrol & evacuation)
│   ├── state.py                  # Streamlit session state management
│   └── theme.py                  # Custom UI styling and branding assets
├── models/
│   └── best.pt                   # Trained YOLO fire & smoke detection weights
├── scripts/
│   ├── train_colab.py            # YOLO model training pipeline
│   ├── build_campus_graph.py     # UMPSA pedestrian footpath graph builder
│   └── eval_alert_rule.py        # Consecutive-frame alert rule evaluation script
├── results/
│   ├── metrics.json              # Saved validation performance metrics
│   └── plots/                    # Confusion matrices, PR/F1 curves, validation batches
├── demo_images/                  # Sample images for inference testing
├── demo_videos/                  # Sample surveillance footage (cam05.mp4)
└── assets/                       # ASAPWatch and UMPSA logos
```

---

## Local Installation & Setup

### 1. Clone the Repository
```bash
git clone [https://github.com/](https://github.com/)[your-username]/umpsa-safety-watch.git
cd umpsa-safety-watch
```

### 2. Create & Activate a Virtual Environment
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

*(Update with values from `results/metrics.json`)*

| Metric | Value |
| :--- | :--- |
| **mAP@0.50** | `[0.XX]` |
| **mAP@0.50:0.95** | `[0.XX]` |
| **Precision** | `[0.XX]` |
| **Recall** | `[0.XX]` |

---

## Project Team — Group `[Group Name]`

**Course:** BSD3513 Introduction to Artificial Intelligence (Semester I 2026/2027)  
**Faculty:** Pusat Sains Matematik, Universiti Malaysia Pahang Al-Sultan Abdullah (UMPSA)

| Name | Matric Number | Role |
| :--- | :--- | :--- |
| `[Member 1 Name]` | `[Matric ID]` | `[e.g., Model Training & Evaluation]` |
| `[Member 2 Name]` | `[Matric ID]` | `[e.g., Campus Graph & Routing Logic]` |
| `[Member 3 Name]` | `[Matric ID]` | `[e.g., Streamlit UI & Cloud Deployment]` |
| `[Member 4 Name]` | `[Matric ID]` | `[e.g., Testing & Technical Report]` |
