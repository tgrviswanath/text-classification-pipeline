# Azure Deployment Guide — Project 02 Text Classification Pipeline

---

## Azure Services for Text Classification

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Azure AI Language**                | Built-in text classification API — returns category + confidence             | Replace your entire nlp-service with one API call  |
| **Azure OpenAI Service**             | GPT-4/GPT-3.5 for zero-shot classification via prompt                        | When you need custom or domain-specific categories |

> **Azure AI Language** custom text classification is the direct replacement for your TF-IDF + LinearSVC model. Train on your own labels via the Language Studio UI — no code needed.

### 2. Host Your Own Model (Keep Current Stack)

| Service                        | What it does                                                        | When to use                                           |
|--------------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Azure Container Apps**       | Run your 3 Docker containers (frontend, backend, nlp-service)       | Best match for your current microservice architecture |
| **Azure App Service**          | Host FastAPI backend + nlp-service as web apps                      | Simple deployment, no containers needed               |
| **Azure Kubernetes Service**   | Full Kubernetes for your 3 services                                 | When you need auto-scaling at production scale        |
| **Azure Container Registry**   | Store your Docker images                                            | Used with Container Apps or AKS                       |

### 3. Train and Manage Your Model

| Service                        | What it does                                                              | When to use                                           |
|--------------------------------|---------------------------------------------------------------------------|-------------------------------------------------------|
| **Azure Machine Learning**     | Train, track experiments, register models, deploy endpoints               | Upgrade your train.py to a full ML pipeline           |
| **Azure ML Managed Endpoints** | Serve your model.pkl as a REST endpoint                                   | Replace nlp-service with a managed inference endpoint |

### 4. Frontend Hosting

| Service                   | What it does                                                               |
|---------------------------|----------------------------------------------------------------------------|
| **Azure Static Web Apps** | Host your React frontend — free tier available, auto CI/CD from GitHub     |
| **Azure CDN**             | Serve static assets globally with low latency                              |

### 5. Supporting Services

| Service                       | Purpose                                                                  |
|-------------------------------|--------------------------------------------------------------------------|
| **Azure API Management**      | Rate limiting, auth, monitoring for your /api/v1/classify endpoint       |
| **Azure Monitor + App Insights** | Track classification latency, error rates, request volume             |
| **Azure Key Vault**           | Store API keys and connection strings instead of .env files              |
| **Azure Blob Storage**        | Store model.pkl / vectorizer.pkl so containers load models from cloud    |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Azure Static Web Apps — React Frontend                     │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Azure Container Apps — Backend (FastAPI :8000)             │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────┐
│ Container Apps    │    │ Azure AI Language           │
│ NLP Service :8001 │    │ Custom Text Classification  │
│ your model.pkl    │    │ No model maintenance needed │
└───────────────────┘    └────────────────────────────┘
```

---

## Prerequisites

```bash
az login
az extension add --name containerapp --upgrade
az group create --name rg-text-classification --location uksouth
```

---

## Step 1 — Create Azure Container Registry

```bash
az acr create \
  --resource-group rg-text-classification \
  --name textclassificationacr \
  --sku Basic \
  --admin-enabled true
az acr login --name textclassificationacr
```

---

## Step 2 — Build and Push Docker Images

```bash
ACR=textclassificationacr.azurecr.io
docker build -f docker/Dockerfile.nlp-service -t $ACR/nlp-service:latest ./nlp-service
docker push $ACR/nlp-service:latest
docker build -f docker/Dockerfile.backend -t $ACR/backend:latest ./backend
docker push $ACR/backend:latest
docker build -f docker/Dockerfile.frontend -t $ACR/frontend:latest ./frontend
docker push $ACR/frontend:latest
```

---

## Step 3 — Upload Model to Blob Storage

```bash
az storage account create --name textclsmodels --resource-group rg-text-classification --sku Standard_LRS
az storage container create --name models --account-name textclsmodels
az storage blob upload --account-name textclsmodels --container-name models --name model.pkl --file nlp-service/models/model.pkl
az storage blob upload --account-name textclsmodels --container-name models --name vectorizer.pkl --file nlp-service/models/vectorizer.pkl
```

---

## Step 4 — Deploy Container Apps

```bash
az containerapp env create --name textcls-env --resource-group rg-text-classification --location uksouth

az containerapp create \
  --name nlp-service \
  --resource-group rg-text-classification \
  --environment textcls-env \
  --image $ACR/nlp-service:latest \
  --registry-server $ACR \
  --target-port 8001 \
  --ingress internal \
  --min-replicas 1 --max-replicas 3 \
  --cpu 0.5 --memory 1.0Gi

az containerapp create \
  --name backend \
  --resource-group rg-text-classification \
  --environment textcls-env \
  --image $ACR/backend:latest \
  --registry-server $ACR \
  --target-port 8000 \
  --ingress external \
  --min-replicas 1 --max-replicas 5 \
  --cpu 0.5 --memory 1.0Gi \
  --env-vars NLP_SERVICE_URL=http://nlp-service:8001
```

---

## Step 5 — Deploy Frontend

```bash
az staticwebapp create \
  --name textcls-frontend \
  --resource-group rg-text-classification \
  --source https://github.com/<your-org>/<your-repo> \
  --branch main \
  --app-location /frontend \
  --output-location build \
  --login-with-github
```

---

## Option B — Use Azure AI Language Custom Classification

```bash
az cognitiveservices account create \
  --name textcls-language \
  --resource-group rg-text-classification \
  --kind TextAnalytics \
  --sku S \
  --location uksouth \
  --yes
```

Train via Language Studio: https://language.cognitive.azure.com
Upload your AG News labelled data → train → deploy → call via REST API.

---

## CI/CD — GitHub Actions

```yaml
name: Deploy to Azure
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: azure/login@v1
        with:
          creds: ${{ secrets.AZURE_CREDENTIALS }}
      - run: az acr login --name textclassificationacr
      - run: |
          docker build -f docker/Dockerfile.backend -t textclassificationacr.azurecr.io/backend:${{ github.sha }} ./backend
          docker push textclassificationacr.azurecr.io/backend:${{ github.sha }}
          az containerapp update --name backend --resource-group rg-text-classification \
            --image textclassificationacr.azurecr.io/backend:${{ github.sha }}
```

---

## Estimated Monthly Cost

| Service                  | Tier      | Est. Cost         |
|--------------------------|-----------|-------------------|
| Container Apps (backend) | 0.5 vCPU  | ~$10–15/month     |
| Container Apps (nlp-svc) | 0.5 vCPU  | ~$10–15/month     |
| Container Registry       | Basic     | ~$5/month         |
| Static Web Apps          | Free      | $0                |
| Blob Storage             | LRS       | ~$1/month         |
| Azure AI Language        | S tier    | Pay per call      |
| **Total (Option A)**     |           | **~$26–36/month** |
| **Total (Option B)**     |           | **~$16–21/month** |

For exact estimates → https://calculator.azure.com

---

## Teardown

```bash
az group delete --name rg-text-classification --yes --no-wait
```
