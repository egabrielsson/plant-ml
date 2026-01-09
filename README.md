# PlantCare (Group 6)

**Live Demo:** http://plantml.duckdns.org

PlantCare is a data-intensive AI application developed for DIT826 – Software Engineering for Data-Intensive AI Applications.
The goal of the system is to identify plant species from user-uploaded images and provide basic care instructions such as watering, light requirements, and soil needs.

This repository contains the full project, including the backend (Django), machine learning service (FastAPI), frontend (React), and Kubernetes deployment configuration.

## Architecture

The application consists of four main services:

| Service   | Technology       | Port  | Description                              |
| --------- | ---------------- | ----- | ---------------------------------------- |
| Frontend  | React + Vite     | 5173  | User interface for plant scanning        |
| Backend   | Django           | 8000  | User management, API gateway             |
| ML Service| FastAPI          | 9000  | Plant prediction, model training         |
| Ollama    | Ollama           | 11434 | LLM for generating care instructions     |

## Getting Started

### Prerequisites

- Docker and Docker Compose
- (Optional) Node.js 20+ for frontend development
- (Optional) Python 3.10+ and Conda for ML development

### Quick Start with Docker

```bash
git clone https://git.chalmers.se/courses/dit826/2025/group6.git
cd group6
docker-compose up --build
```

Access the application:
- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **ML Service API:** http://localhost:9000

### Docker Commands

| Command                              | Description              |
| ------------------------------------ | ------------------------ |
| `docker-compose up --build`          | Build and start services |
| `docker-compose down`                | Stop services            |
| `docker-compose logs -f frontend`    | View frontend logs       |
| `docker-compose logs -f backend`     | View backend logs        |
| `docker-compose logs -f ml`          | View ML service logs     |

## User Guide

### Regular Users

1. Open the application and click **Get Started**
2. Click **Register** to create a new account (a 16-character user ID will be generated)
3. Save your user ID - this is your login credential
4. Use **Scan Plant** to upload or capture a plant image
5. View your prediction history in **My Predictions**

### Admin Access

To log in as an administrator:

- **Username:** `ADMINUSERID12345`

The admin panel provides:
- **Model Registry:** View, activate, and rollback ML models
- **Model Training:** Upload training images and trigger retraining
- **Performance Metrics:** View accuracy, F1 scores, and per-species performance
- **System Overview:** Monitor species count and model versions

## Manual Development Setup

### Backend (Django)

```bash
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

### Frontend (React)

```bash
cd frontend
npm install
npm run dev
```

### ML Service (FastAPI)

```bash
cd ml
conda env create -f ../environment.yml
conda activate plantcare-ml
pip install -r requirements.txt
uvicorn api:app --host 0.0.0.0 --port 9000
```

## API Endpoints

### Backend (Django) - Port 8000

| Endpoint              | Method | Description                    |
| --------------------- | ------ | ------------------------------ |
| `/api/health/`        | GET    | Health check                   |
| `/api/register/`      | POST   | Create new user                |
| `/api/login/`         | POST   | Login with user ID             |
| `/api/me/`            | GET    | Get current user info          |
| `/api/upload/`        | POST   | Upload image for prediction    |
| `/api/predictions/`   | GET    | Get user's prediction history  |
| `/api/stats/`         | GET    | Get public model statistics    |

### ML Service (FastAPI) - Port 9000

| Endpoint                     | Method | Description                      |
| ---------------------------- | ------ | -------------------------------- |
| `/predict`                   | POST   | Predict plant species from image |
| `/models`                    | GET    | List all model versions          |
| `/models/activate`           | POST   | Activate a model version         |
| `/models/rollback`           | POST   | Rollback to previous model       |
| `/training/status`           | GET    | Get training status              |
| `/training/retrain`          | POST   | Trigger model retraining         |
| `/stats`                     | GET    | Get model performance stats      |

## Deployment

The application is deployed on Google Kubernetes Engine (GKE). See [deploy/k8s/README.md](deploy/k8s/README.md) for deployment instructions.

**Production URL:** http://plantml.duckdns.org

## Project Structure

```
group6/
├── backend/          # Django backend service
├── frontend/         # React frontend application  
├── ml/               # FastAPI ML service
│   ├── core/         # ML core modules (prediction, transforms)
│   ├── services/     # Business logic services
│   ├── training/     # Training utilities
│   └── models/       # Trained model files
├── data/             # Sample data and datasets
├── deploy/           # Kubernetes deployment configs
└── docker-compose.yml
```

## Team Members

- Andreas Haataja
- Daniel Norberg
- Erik Lidbom
- Erik Gabrielsson
- Nabil Al Sayed

## Notes

- The full Pl@ntNet-300K dataset is not stored in this repository due to size limitations
- Only metadata and sample images are included in `data/samples/`
- Model weights are stored in Google Cloud Storage
