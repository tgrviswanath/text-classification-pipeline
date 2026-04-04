# GCP Deployment Guide — Project 02 Text Classification Pipeline

---

## GCP Services for Text Classification

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Cloud Natural Language API**       | Built-in text classification — classify content into 700+ categories        | Replace your entire nlp-service with one API call  |
| **Vertex AI Gemini**                 | Gemini Pro for zero-shot classification via prompt                           | When you need custom or domain-specific categories |

> **AutoML Text Classification** on Vertex AI is the direct replacement for your TF-IDF + LinearSVC model. Upload your AG News labelled data → train → deploy endpoint — no code needed.

### 2. Host Your Own Model (Keep Current Stack)

| Service                    | What it does                                                        | When to use                                           |
|----------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Cloud Run**              | Run backend + nlp-service containers — serverless, scales to zero   | Best match for your current microservice architecture |
| **Google Kubernetes Engine** | Full Kubernetes for your 3 services                               | When you need auto-scaling at production scale        |
| **Artifact Registry**      | Store your Docker images                                            | Used with Cloud Run or GKE                            |

### 3. Train and Manage Your Model

| Service                      | What it does                                                              | When to use                                           |
|------------------------------|---------------------------------------------------------------------------|-------------------------------------------------------|
| **Vertex AI**                | Train, track experiments, register models, deploy managed endpoints       | Upgrade your train.py to a full ML pipeline           |
| **Vertex AI Endpoints**      | Serve your model.pkl as a REST endpoint                                   | Replace nlp-service with a managed inference endpoint |

### 4. Frontend Hosting

| Service                    | What it does                                                              |
|----------------------------|---------------------------------------------------------------------------|
| **Firebase Hosting**       | Host your React frontend — free tier, auto CI/CD from GitHub              |
| **Cloud CDN**              | Serve static assets globally with low latency                             |

### 5. Supporting Services

| Service                        | Purpose                                                                   |
|--------------------------------|---------------------------------------------------------------------------|
| **Cloud Endpoints / Apigee**   | Rate limiting, auth, monitoring for your /api/v1/classify endpoint        |
| **Cloud Monitoring + Logging** | Track classification latency, error rates, request volume                 |
| **Secret Manager**             | Store API keys and connection strings instead of .env files               |
| **Cloud Storage**              | Store model.pkl / vectorizer.pkl so containers load models from cloud     |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Firebase Hosting — React Frontend                          │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Cloud Run — Backend (FastAPI :8000)                        │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal HTTPS
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────┐
│ Cloud Run         │    │ Cloud Natural Language API  │
│ NLP Service :8001 │    │ AutoML Text Classification  │
│ your model.pkl    │    │ No model maintenance needed │
└───────────────────┘    └────────────────────────────┘
```

---

## Prerequisites

```bash
gcloud auth login
gcloud projects create textcls-project --name="Text Classification"
gcloud config set project textcls-project
gcloud services enable run.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com language.googleapis.com \
  storage.googleapis.com cloudbuild.googleapis.com
```

---

## Step 1 — Create Artifact Registry

```bash
GCP_REGION=europe-west2
gcloud artifacts repositories create textcls-repo \
  --repository-format=docker \
  --location=$GCP_REGION
gcloud auth configure-docker $GCP_REGION-docker.pkg.dev
```

---

## Step 2 — Build and Push Docker Images

```bash
AR=$GCP_REGION-docker.pkg.dev/textcls-project/textcls-repo
docker build -f docker/Dockerfile.nlp-service -t $AR/nlp-service:latest ./nlp-service
docker push $AR/nlp-service:latest
docker build -f docker/Dockerfile.backend -t $AR/backend:latest ./backend
docker push $AR/backend:latest
```

---

## Step 3 — Upload Models to Cloud Storage

```bash
gsutil mb -l $GCP_REGION gs://textcls-models-textcls-project
gsutil cp nlp-service/models/model.pkl gs://textcls-models-textcls-project/models/model.pkl
gsutil cp nlp-service/models/vectorizer.pkl gs://textcls-models-textcls-project/models/vectorizer.pkl
```

---

## Step 4 — Deploy to Cloud Run

```bash
gcloud run deploy nlp-service \
  --image $AR/nlp-service:latest \
  --region $GCP_REGION \
  --port 8001 \
  --no-allow-unauthenticated \
  --min-instances 1 --max-instances 3 \
  --memory 1Gi --cpu 1

NLP_URL=$(gcloud run services describe nlp-service --region $GCP_REGION --format "value(status.url)")

gcloud run deploy backend \
  --image $AR/backend:latest \
  --region $GCP_REGION \
  --port 8000 \
  --allow-unauthenticated \
  --min-instances 1 --max-instances 5 \
  --memory 1Gi --cpu 1 \
  --set-env-vars NLP_SERVICE_URL=$NLP_URL
```

---

## Step 5 — Deploy Frontend to Firebase

```bash
npm install -g firebase-tools && firebase login
cd frontend
REACT_APP_API_URL=$(gcloud run services describe backend --region $GCP_REGION --format "value(status.url)") npm run build
firebase init hosting && firebase deploy --only hosting
```

---

## Option B — Use Cloud Natural Language API

```python
from google.cloud import language_v1

client = language_v1.LanguageServiceClient()

def classify(text: str) -> dict:
    document = language_v1.Document(content=text, type_=language_v1.Document.Type.PLAIN_TEXT)
    result = client.classify_text(request={"document": document})
    top = max(result.categories, key=lambda c: c.confidence)
    return {"category": top.name, "confidence": round(top.confidence * 100, 2)}
```

Add to backend requirements.txt: `google-cloud-language>=2.13.0`

---

## CI/CD — GitHub Actions

```yaml
name: Deploy to GCP
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}
      - uses: google-github-actions/setup-gcloud@v2
      - run: gcloud auth configure-docker europe-west2-docker.pkg.dev
      - run: |
          docker build -f docker/Dockerfile.backend \
            -t europe-west2-docker.pkg.dev/${{ secrets.GCP_PROJECT }}/textcls-repo/backend:${{ github.sha }} ./backend
          docker push europe-west2-docker.pkg.dev/${{ secrets.GCP_PROJECT }}/textcls-repo/backend:${{ github.sha }}
          gcloud run deploy backend \
            --image europe-west2-docker.pkg.dev/${{ secrets.GCP_PROJECT }}/textcls-repo/backend:${{ github.sha }} \
            --region europe-west2 --platform managed
```

---

## Estimated Monthly Cost

| Service                    | Tier                  | Est. Cost          |
|----------------------------|-----------------------|--------------------|
| Cloud Run (backend)        | 1 vCPU / 1 GB         | ~$10–15/month      |
| Cloud Run (nlp-service)    | 1 vCPU / 1 GB         | ~$10–15/month      |
| Artifact Registry          | Storage               | ~$1–2/month        |
| Firebase Hosting           | Free tier             | $0                 |
| Cloud Storage (models)     | Standard              | ~$1/month          |
| Cloud Natural Language API | 5k units free         | $0–pay per call    |
| **Total (Option A)**       |                       | **~$22–33/month**  |
| **Total (Option B)**       |                       | **~$12–18/month**  |

For exact estimates → https://cloud.google.com/products/calculator

---

## Teardown

```bash
gcloud run services delete backend --region $GCP_REGION --quiet
gcloud run services delete nlp-service --region $GCP_REGION --quiet
gcloud artifacts repositories delete textcls-repo --location=$GCP_REGION --quiet
gsutil rm -r gs://textcls-models-textcls-project
gcloud projects delete textcls-project
```
