# ♻️ ReLoop
**Arbiter Hacks V1 — Theme Track: Rethinking Waste**

An interactive Python & Streamlit web application that prevents recycling contamination ("wish-cycling"), gives step-by-step recycling instructions for any everyday or household item, scrapes live DIY repair & upcycling guides, and tracks measurable landfill & CO₂ savings.

## 🌐 Live App
Try **ReLoop** live in your browser: `https://streamlit.app` *(replace with your link from share.streamlit.io)*

## ✨ Key Features
- **Single-Item Triage & Step-by-Step Recycling Guides:** Instant sorting rules and 3-step preparation checklists for 30+ everyday and household items (`lightbulb`, `coffee cup`, `batteries`, `pizza box`, `ceramic mug`, `toaster`), plus smart material detection for any item in the world.
- **Whole-Bin Batch Audit:** Paste an entire list of items from a household or classroom bin to classify everything and get recycling steps all at once.
- **Live Repair & Upcycle Scraper:** Automatically fetches step-by-step repair manuals from **iFixit**, DIY upcycle ideas from **Instructables**, and universal local recycling rules from **Earth911**.
- **Measurable Impact Analytics:** Real-time metrics for items audited, landfill diverted (kg), and CO₂ prevented (kg), paired with a live Action Stream bar chart and one-click `waste_log.csv` export.

## 🚀 How to Run Locally
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Launch the app:
   ```bash
   streamlit run streamlit_app.py
   ```
