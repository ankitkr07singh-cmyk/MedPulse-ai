# MedPulse AI — Medicine Supply Intelligence Platform

An AI-powered healthcare supply chain intelligence platform that predicts medicine stockouts, detects near-expiry inventory, optimizes cross-facility stock redistribution, and automates supplier procurement recommendations.

## Core Capabilities
1. **Predictive Stockout Intelligence:** Calculates facility-level burn rates, demand velocity, and exact days-to-stockout horizons.
2. **Medicine Expiry Intelligence:** Tracks batch-level expiry dates against local consumption capacity to flag avoidable wastage before it occurs.
3. **Smart Resource Redistribution:** Matches deficit hospitals with nearby surplus facilities, prioritizing batches nearing expiry while protecting donor safety buffers.
4. **Intelligent Procurement Planning:** Triggers supplier purchase orders when network-wide stock cannot cover replenishment lead times.
5. **Explainable AI Decision Intelligence:** Generates transparent, human-readable root-cause justifications and one-click authorization workflows.

## Local Quickstart
```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8080
```
Open `http://localhost:8080` in your browser.

## Deploy to Google Cloud Run
```bash
gcloud run deploy medpulse-ai \
  --source . \
  --platform managed \
  --region asia-south1 \
  --allow-unauthenticated \
  --port 8080
```
