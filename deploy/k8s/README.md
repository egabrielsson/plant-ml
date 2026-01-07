# Kubernetes Deployment

PlantCare deployed on Google Kubernetes Engine (GKE) Autopilot.

## Prerequisites

- Google Cloud SDK (`gcloud`)
- `kubectl` configured for GKE
- Docker for building images

## Setup

### 1. Create GKE cluster (one time)

```bash
gcloud container clusters create-auto plantcare-cluster \
  --region=europe-north1 \
  --project=plantcare-ai-479511
```

### 2. Create Artifact Registry (one time)

```bash
gcloud artifacts repositories create plantcare-repo \
  --repository-format=docker \
  --location=europe-north1
```

### 3. Build and push images

```bash
# Configure Docker for GCP
gcloud auth configure-docker europe-north1-docker.pkg.dev

# Build for linux/amd64 (required for GKE)
docker build --platform linux/amd64 -t europe-north1-docker.pkg.dev/plantcare-ai-479511/plantcare-repo/backend:latest ./backend
docker build --platform linux/amd64 -t europe-north1-docker.pkg.dev/plantcare-ai-479511/plantcare-repo/frontend:latest ./frontend
docker build --platform linux/amd64 -t europe-north1-docker.pkg.dev/plantcare-ai-479511/plantcare-repo/ml-service:latest ./ml

# Push
docker push europe-north1-docker.pkg.dev/plantcare-ai-479511/plantcare-repo/backend:latest
docker push europe-north1-docker.pkg.dev/plantcare-ai-479511/plantcare-repo/frontend:latest
docker push europe-north1-docker.pkg.dev/plantcare-ai-479511/plantcare-repo/ml-service:latest
```

### 4. Create namespace and secret

```bash
kubectl create namespace plantcare

kubectl create secret generic gcp-service-account \
  --from-file=service-account-key.json=./backend/service-account-key.json \
  -n plantcare
```

### 5. Deploy

```bash
kubectl apply -f deploy/k8s/gke-deployment.yaml
```

### 6. Pull Ollama model

```bash
kubectl exec -n plantcare deployment/ollama -- ollama pull llama3.2:3b
```

## Access

Get the external IP:

```bash
kubectl get svc frontend -n plantcare
```

## Useful commands

```bash
# Check pod status
kubectl get pods -n plantcare

# View logs
kubectl logs -f deployment/backend -n plantcare

# Restart a deployment
kubectl rollout restart deployment/backend -n plantcare

# Test internal connectivity
kubectl exec -n plantcare deployment/backend -- python -c "import urllib.request; print(urllib.request.urlopen('http://ml-service:9000/health').read().decode())"
```
