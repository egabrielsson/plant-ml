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

## Option 1: Docker

**Quick setup with Docker:**

```bash
docker-compose up --build
```

**Commands:**

- `docker-compose up --build` - Build and start services
- `docker-compose down` - Stop services
- `docker-compose logs -f frontend` - View frontend logs
- `docker-compose logs -f backend` - View backend logs

Access the application:

- Frontend: http://localhost:5173
- Backend: http://localhost:8000

## Option 2: Manual Setup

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

# Team Members

Andreas Haataja

Daniel Norberg

Erik Lidbom

Erik Gabrielsson

Nabil Al Sayed

# Notes

The full Pl@ntNet-300K dataset is not stored in this repository due to size limitations.
Only metadata and a small set of sample images will be included in data/samples/.
