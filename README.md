# PlantCare (Group 6)

PlantCare is a data-intensive AI application developed for DIT826 – Software Engineering for Data-Intensive AI Applications.
The goal of the system is to identify plant species from user-uploaded images and provide basic care instructions such as watering, light requirements, and soil needs.

This repository contains the full project, including the backend (Django), machine learning pipeline, frontend, data handling, and documentation.

# Getting Started

**1. Clone the repository**

```bash
git clone https://git.chalmers.se/courses/dit826/2025/group6.git
cd group6
```

## Option 1: Docker (Full Stack)

**Quick setup with Docker (includes Ollama for care instructions):**

```bash
docker-compose up --build
```

On first run, the Ollama model needs to be downloaded (~2GB):

```bash
docker exec ollama ollama pull llama3.2:3b
```

**Note:** Care instruction generation uses CPU inference and may take 30-60 seconds per request.

**Commands:**

- `docker-compose up --build` - Build and start services
- `docker-compose down` - Stop services
- `docker-compose logs -f frontend` - View frontend logs
- `docker-compose logs -f backend` - View backend logs
- `docker-compose logs -f ollama` - View Ollama logs

Access the application:

- Frontend: http://localhost:5173
- Backend: http://localhost:8000

## Option 2: Docker with Local Ollama (Faster for Mac)

For faster inference on Apple Silicon Macs, run Ollama natively:

```bash
# Install and run Ollama locally
brew install ollama
ollama pull llama3.2:3b
ollama serve  # Keep this running

# In another terminal, start the app with local override
docker-compose -f docker-compose.yml -f docker-compose.local.yml up --build
```

## Option 3: Manual Setup

**2. Create the Conda environment**

```bash
conda env create -f environment.yml
conda activate plantcare
```

**3. Install required dependencies**

```bash
pip install -r requirements.txt
```

**4. Run the Django backend**

```bash
cd backend
python manage.py runserver
```

# GCP Deployment

To deploy to Google Cloud Platform:

```bash
# 1. Create VM (e2-standard-4 recommended for Ollama)
gcloud compute instances create plantcare-server \
  --zone=europe-north1-a \
  --machine-type=e2-standard-4 \
  --image-family=ubuntu-2204-lts \
  --image-project=ubuntu-os-cloud \
  --boot-disk-size=50GB \
  --tags=http-server

# 2. Open firewall
gcloud compute firewall-rules create allow-plantcare \
  --allow tcp:5173,tcp:8000 \
  --target-tags=http-server

# 3. SSH and setup
gcloud compute ssh plantcare-server --zone=europe-north1-a

# On the VM:
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER && newgrp docker
git clone https://git.chalmers.se/courses/dit826/2025/group6.git
cd group6
docker-compose up --build -d
docker exec ollama ollama pull llama3.2:3b
```

Access at: `http://<VM_EXTERNAL_IP>:5173`

# Team Members

Andreas Haataja

Daniel Norberg

Erik Lidbom

Erik Gabrielsson

Nabil Al Sayed

# Notes

The full Pl@ntNet-300K dataset is not stored in this repository due to size limitations.
Only metadata and a small set of sample images will be included in data/samples/.
