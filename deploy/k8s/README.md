# PlantCare Kubernetes Deployment

## Quick Start

```bash
# 1. Create the GCP secret (one time)
kubectl create namespace plantcare
kubectl create secret generic gcp-service-account \
  --from-file=service-account-key.json=../../service-account-key.json \
  -n plantcare

# 2. Build and push images (replace with your registry)
docker build -t plantcare/backend:latest -f ../../backend/Dockerfile ../../backend
docker build -t plantcare/frontend:latest -f ../../frontend/Dockerfile ../../frontend
docker build -t plantcare/ml-service:latest -f ../../ml/Dockerfile ../../ml

# 3. Deploy
kubectl apply -f deployment.yaml

# 4. Check status
kubectl get pods -n plantcare
kubectl get services -n plantcare
```

## Access

- Update the ingress host in `deployment.yaml` to match your domain
- Or use port-forward for local testing:

```bash
kubectl port-forward svc/frontend 8080:80 -n plantcare
kubectl port-forward svc/backend 8000:8000 -n plantcare
```

## Cleanup

```bash
kubectl delete -f deployment.yaml
```
