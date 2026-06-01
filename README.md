# AI Attendance System

A Flask-based intelligent attendance tracking system with AI-powered 
predictions, smart alerts, and PDF reporting.

## Features
- Real-time attendance dashboard with charts
- AI predictions for at-risk students
- Smart alerts for low attendance
- PDF export of attendance reports
- SQLite database storage

## Tech Stack
- Python 3.10 + Flask
- SQLite
- Scikit-learn
- Chart.js
- ReportLab

## How to Run

### 1. Install dependencies
pip install -r requirements.txt

### 2. Train the model (first time only)
python train_model.py

### 3. Start the app
python dashboard.py

### 4. Open browser
http://localhost:5000