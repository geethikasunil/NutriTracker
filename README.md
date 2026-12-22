# NutriTracker — Flask project

A runnable starter implementation aligned with the first-review requirements:
- Registration, login, logout and hashed passwords
- User profile and dietary preferences
- Symptom, diet, fatigue, lifestyle and optional lab-note inputs
- Low / Moderate / High demo risk categories with a transparent explanation
- Personalized food suggestions
- Saved assessment history
- Built-in rule-based nutrition information helper
- Admin overview, user role management and activity summaries
- SQLite by default; configurable MySQL support

## 1. Requirements

Python 3.10+ recommended.

## 2. Setup (Windows PowerShell)

```powershell
cd NutriTracker_Project
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

The database file `nutritracker.db` is created automatically in Flask's instance directory. If PowerShell blocks activation, use `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\python.exe app.py`.

## 3. Create an admin account

Stop the server first. In PowerShell, set environment variables using your own details:

```powershell
$env:ADMIN_NAME="Project Admin"
$env:ADMIN_EMAIL="admin@example.com"
$env:ADMIN_PASSWORD="choose-a-strong-password"
flask --app app create-admin
python app.py
```

Log in using the admin email and password. Admins are sent to `/admin`; normal users are sent to `/dashboard`. Do not use a shared/default password.

## 4. Optional MySQL configuration

Create the database with `schema.sql`, then set a SQLAlchemy URL before starting Flask:

```powershell
$env:DATABASE_URL="mysql+pymysql://YOUR_USER:YOUR_PASSWORD@localhost/nutritracker"
python app.py
```

Use a dedicated database user and URL-encode special characters in the password. SQLite is the default to make the project easy to run locally.

## 5. Main files

- `app.py` — routes, database models, authentication and demo assessment logic
- `templates/index.html` — landing page; Get Started opens sign-up
- `templates/login.html` — login/sign-up tabs
- `templates/dashboard.html` — profile, assessment, history and nutrition chat
- `templates/admin.html` — account roles and aggregate activity
- `static/style.css` — responsive styling

## Important project limitation

The assessment function is a **rule-based demonstration**, not a trained machine-learning model. Its risk categories and food suggestions are educational examples, not clinical findings. The explanation lists the rules that were triggered; it is not SHAP or LIME. No real confidence percentage is shown because the code has no calibrated model. Lab notes are stored but not interpreted. The chat helper uses predefined responses, not a connected LLM.

For the final project, replace the demo function with a model trained and evaluated on a suitable dataset, use real SHAP/LIME explanations, validate recommendations with credible nutrition sources, add tests and a privacy/security review, and never present the output as a diagnosis. Keep real health data out of demos.
