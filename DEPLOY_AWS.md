# AWS Deployment Guide — Project 02 Text Classification Pipeline

---

## AWS Services for Text Classification

### 1. Ready-to-Use AI (No Model Needed)

| Service                    | What it does                                                                 | When to use                                        |
|----------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Amazon Comprehend**      | Built-in text classification — custom classifier trained on your labels      | Replace your entire nlp-service with one API call  |
| **Amazon Bedrock**         | Claude/Titan for zero-shot classification via prompt                         | When you need custom or domain-specific categories |

> **Amazon Comprehend Custom Classification** is the direct replacement for your TF-IDF + LinearSVC model. Upload your labelled AG News data → train → deploy endpoint.

### 2. Host Your Own Model (Keep Current Stack)

| Service                    | What it does                                                        | When to use                                           |
|----------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **AWS App Runner**         | Run backend container — simplest, no VPC or cluster needed          | Quickest path to production                           |
| **Amazon ECS Fargate**     | Run backend + nlp-service containers in a private VPC               | Best match for your current microservice architecture |
| **Amazon ECR**             | Store your Docker images                                            | Used with App Runner, ECS, or EKS                     |

### 3. Train and Manage Your Model

| Service                         | What it does                                                        | When to use                                           |
|---------------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **AWS SageMaker**               | Train, track, register, and deploy your classification model        | Upgrade your train.py to a full ML pipeline           |
| **SageMaker Managed Endpoints** | Serve your model.pkl as a REST endpoint                             | Replace nlp-service with a managed inference endpoint |

### 4. Frontend Hosting

| Service               | What it does                                                                  |
|-----------------------|-------------------------------------------------------------------------------|
| **Amazon S3**         | Host your React build as a static website                                     |
| **Amazon CloudFront** | CDN in front of S3 — HTTPS, low latency globally, free SSL via ACM            |

### 5. Supporting Services

| Service                  | Purpose                                                                   |
|--------------------------|---------------------------------------------------------------------------|
| **AWS API Gateway**      | Rate limiting, auth, monitoring for your /api/v1/classify endpoint        |
| **Amazon CloudWatch**    | Track classification latency, error rates, request volume                 |
| **AWS Secrets Manager**  | Store API keys and connection strings instead of .env files               |
| **Amazon S3 (models)**   | Store model.pkl / vectorizer.pkl so containers load models from cloud     |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  S3 + CloudFront — React Frontend                           │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  AWS App Runner / ECS Fargate — Backend (FastAPI :8000)     │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────┐
│ ECS Fargate       │    │ Amazon Comprehend           │
│ NLP Service :8001 │    │ Custom Classification       │
│ your model.pkl    │    │ No model maintenance needed │
└───────────────────┘    └────────────────────────────┘
```

---

## Prerequisites

```bash
aws configure
AWS_REGION=eu-west-2
AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
```

---

## Step 1 — Create ECR Repositories

```bash
aws ecr create-repository --repository-name textcls/nlp-service --region $AWS_REGION
aws ecr create-repository --repository-name textcls/backend --region $AWS_REGION
aws ecr get-login-password --region $AWS_REGION | \
  docker login --username AWS --password-stdin $AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
```

---

## Step 2 — Build and Push Docker Images

```bash
ECR=$AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
docker build -f docker/Dockerfile.nlp-service -t $ECR/textcls/nlp-service:latest ./nlp-service
docker push $ECR/textcls/nlp-service:latest
docker build -f docker/Dockerfile.backend -t $ECR/textcls/backend:latest ./backend
docker push $ECR/textcls/backend:latest
```

---

## Step 3 — Upload Models to S3

```bash
aws s3 mb s3://textcls-models-$AWS_ACCOUNT --region $AWS_REGION
aws s3 cp nlp-service/models/model.pkl s3://textcls-models-$AWS_ACCOUNT/models/model.pkl
aws s3 cp nlp-service/models/vectorizer.pkl s3://textcls-models-$AWS_ACCOUNT/models/vectorizer.pkl
```

---

## Step 4 — Deploy with App Runner

```bash
aws apprunner create-service \
  --service-name textcls-backend \
  --source-configuration '{
    "ImageRepository": {
      "ImageIdentifier": "'$ECR'/textcls/backend:latest",
      "ImageRepositoryType": "ECR",
      "ImageConfiguration": {
        "Port": "8000",
        "RuntimeEnvironmentVariables": {
          "NLP_SERVICE_URL": "http://nlp-service:8001"
        }
      }
    },
    "AutoDeploymentsEnabled": true
  }' \
  --instance-configuration '{"Cpu": "0.5 vCPU", "Memory": "1 GB"}' \
  --region $AWS_REGION
```

---

## Step 5 — Deploy Frontend to S3 + CloudFront

```bash
cd frontend && REACT_APP_API_URL=https://<app-runner-url> npm run build
aws s3 mb s3://textcls-frontend-$AWS_ACCOUNT --region $AWS_REGION
aws s3 sync build/ s3://textcls-frontend-$AWS_ACCOUNT --delete
aws cloudfront create-distribution \
  --origin-domain-name textcls-frontend-$AWS_ACCOUNT.s3-website.$AWS_REGION.amazonaws.com \
  --default-root-object index.html
```

---

## Option B — Use Amazon Comprehend Custom Classification

```python
import boto3

comprehend = boto3.client("comprehend", region_name="eu-west-2")

def classify(text: str) -> dict:
    result = comprehend.classify_document(
        Text=text,
        EndpointArn="arn:aws:comprehend:eu-west-2:<account>:document-classifier-endpoint/textcls"
    )
    top = max(result["Classes"], key=lambda x: x["Score"])
    return {"category": top["Name"], "confidence": round(top["Score"] * 100, 2)}
```

---

## CI/CD — GitHub Actions

```yaml
name: Deploy to AWS
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: eu-west-2
      - uses: aws-actions/amazon-ecr-login@v2
      - run: |
          docker build -f docker/Dockerfile.backend \
            -t ${{ secrets.ECR_REGISTRY }}/textcls/backend:${{ github.sha }} ./backend
          docker push ${{ secrets.ECR_REGISTRY }}/textcls/backend:${{ github.sha }}
      - run: |
          cd frontend && npm ci && npm run build
          aws s3 sync build/ s3://textcls-frontend-${{ secrets.AWS_ACCOUNT_ID }} --delete
```

---

## Estimated Monthly Cost

| Service                    | Tier              | Est. Cost          |
|----------------------------|-------------------|--------------------|
| App Runner (backend)       | 0.5 vCPU / 1 GB   | ~$15–20/month      |
| App Runner (nlp-service)   | 0.5 vCPU / 1 GB   | ~$15–20/month      |
| ECR                        | Storage           | ~$1–2/month        |
| S3 + CloudFront            | Standard          | ~$1–5/month        |
| Amazon Comprehend          | Custom classifier | Pay per call       |
| **Total (Option A)**       |                   | **~$32–47/month**  |
| **Total (Option B)**       |                   | **~$17–27/month**  |

For exact estimates → https://calculator.aws

---

## Teardown

```bash
aws ecr delete-repository --repository-name textcls/backend --force
aws ecr delete-repository --repository-name textcls/nlp-service --force
aws s3 rm s3://textcls-models-$AWS_ACCOUNT --recursive && aws s3 rb s3://textcls-models-$AWS_ACCOUNT
aws s3 rm s3://textcls-frontend-$AWS_ACCOUNT --recursive && aws s3 rb s3://textcls-frontend-$AWS_ACCOUNT
```
