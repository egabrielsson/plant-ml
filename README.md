# PlantCare (Group 6)

PlantCare is a data-intensive AI application developed for DIT826 – Software Engineering for Data-Intensive AI Applications.
The goal of the system is to identify plant species from user-uploaded images and provide basic care instructions such as watering, light requirements, and soil needs.

This repository contains the full project, including the backend (Django), machine learning pipeline, frontend, data handling, and documentation.

# Getting Started

**1. Clone the repository**
- git clone https://git.chalmers.se/courses/dit826/2025/group6.git

- cd group6

**2. Create the Conda environment**

- conda env create -f environment.yml
conda activate plantcare

**3. Install required dependencies**

- pip install -r requirements.txt

**4. Run the Django backend**

- cd backend

- python manage.py runserver


# Team Members

Andreas Haataja

Daniel Norberg

Erik Lidbom

Erik Gabrielsson

Nabil Al Sayed



# Notes

The full Pl@ntNet-300K dataset is not stored in this repository due to size limitations.
Only metadata and a small set of sample images will be included in data/samples/.