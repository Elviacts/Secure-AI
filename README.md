# Secure_AI

Lightweight Django project for secure AI phishing classification + chatbot context management. Includes ML model inference from `myapp` modules and PDF/chat utilities.

## Prerequisites

- Python 3.11+ (work with your environment)
- MySQL server for `django.db.backends.mysql`
- Git (optional)
- CUDA GPU recommended for `torch` + `transformers` in `model_run`.

## Install

1. Clone repository:
   ```bash
   git clone <repo-url> Secure_AI
   cd Secure_AI
   ```

2. Create and activate virtualenv:
   ```bash
   python -m venv venv
   .\venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

## Configure Database

Edit `Secure_AI/settings.py` database section:
- `NAME`, `USER`, `PASSWORD`, `HOST`, `PORT`

Then run migrations:

```bash
python manage.py makemigrations
python manage.py migrate
```

## Create superuser

```bash
python manage.py createsuperuser
```

## Run server

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000`.

## ML/Model utilities (optional)

- `myapp/model_run.py` uses `transformers`, `torch`, `bitsandbytes` and checks in with model pipeline.
- `myapp/Extraction.py`, `myapp/datasetread.py`, `myapp/svm.py`, `myapp/maincode.py` use scikit-learn, joblib, imbalanced-learn.

## Notes

- `media/` stores uploaded files; static files are in `static/`.
- In production, set `DEBUG=False`, add `ALLOWED_HOSTS`, secure secret key and session cookies.
- This README is intentionally brief but sufficient to get started.
