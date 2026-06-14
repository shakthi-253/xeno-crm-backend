# Xeno CRM Backend

Flask REST API for Xeno AI-Native Mini CRM.

## Run Locally

cd xeno-crm-backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python run.py

Runs on http://localhost:5000

## Seed Database

curl -X POST http://localhost:5000/api/seed