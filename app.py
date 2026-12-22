import os
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-development-key")
database_url = os.environ.get("DATABASE_URL", "sqlite:///nutritracker.db")
# For MySQL, set DATABASE_URL=mysql+pymysql://USER:PASSWORD@localhost/nutritracker
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    age = db.Column(db.Integer)
    gender = db.Column(db.String(30))
    diet_type = db.Column(db.String(30), default="balanced")
    budget = db.Column(db.String(30), default="moderate")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    assessments = db.relationship("Assessment", backref="user", lazy=True, cascade="all, delete-orphan")


class Assessment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    symptoms = db.Column(db.Text, default="")
    diet_type = db.Column(db.String(30), default="balanced")
    fatigue_level = db.Column(db.Integer, default=5)
    lifestyle = db.Column(db.String(100), default="")
    lab_values = db.Column(db.Text, default="")
    risk_level = db.Column(db.String(20), nullable=False)
    deficiencies = db.Column(db.Text, default="")
    recommendations = db.Column(db.Text, default="")
    explanation = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in as an administrator.", "warning")
            return redirect(url_for("login"))
        user = db.session.get(User, session["user_id"])
        if not user or user.role != "admin":
            flash("Administrator access is required.", "danger")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapped


def assess_nutritional_risk(symptoms, diet_type, fatigue_level, lifestyle="", lab_values=""):
    """Transparent rule-based DEMO only. Not a diagnosis or trained ML prediction."""
    text = (symptoms or "").lower()
    score = 0
    factors = []
    if "fatigue" in text or fatigue_level >= 7:
        score += 3
        factors.append("fatigue or high fatigue score")
    if "hair loss" in text:
        score += 2
        factors.append("hair loss reported")
    if "dizziness" in text:
        score += 2
        factors.append("dizziness reported")
    if "brittle nail" in text or "brittle nails" in text:
        score += 1
        factors.append("brittle nails reported")
    if diet_type in ("vegan", "vegetarian"):
        score += 1
        factors.append(f"{diet_type} dietary pattern")
    if "sedentary" in (lifestyle or "").lower():
        score += 1
        factors.append("sedentary lifestyle selected")

    if score >= 5:
        risk = "High"
        deficiencies = ["Iron (possible risk)", "Vitamin B12 (possible risk)", "Vitamin D (possible risk)"]
        recommendations = [
            "Include affordable iron sources such as lentils, beans, chickpeas and leafy greens.",
            "For vegetarian or vegan diets, consider B12-fortified foods; discuss supplements with a qualified clinician.",
            "Include vitamin-D fortified foods and discuss testing or supplementation with a healthcare professional."
        ]
    elif score >= 3:
        risk = "Moderate"
        deficiencies = ["Vitamin D (possible risk)", "Calcium (possible risk)"]
        recommendations = [
            "Include calcium sources such as milk, curd, ragi, calcium-set tofu or fortified alternatives.",
            "Pair plant-based iron sources with vitamin-C-rich foods such as lemon, guava or citrus.",
            "Aim for balanced meals with pulses, vegetables, whole grains and an affordable protein source."
        ]
    else:
        risk = "Low"
        deficiencies = ["No elevated risk flagged by this demo rule"]
        recommendations = [
            "Maintain varied meals with vegetables, fruit, whole grains, pulses and suitable protein sources.",
            "Continue tracking food and symptoms; a low demo score does not rule out a deficiency."
        ]

    explanation = ("Demo rule-based explanation: " + (", ".join(factors) if factors else "no listed risk factors triggered") +
                   f". Internal demo score: {score}. This is not a calibrated probability or a clinical diagnosis.")
    return {"risk_level": risk, "deficiencies": deficiencies,
            "recommendations": recommendations, "explanation": explanation}


@app.route("/")
def home():
    return render_template("index.html", logged_in=bool(session.get("user_id")))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session.clear()
            session["user_id"] = user.id
            session["user_name"] = user.name
            session["role"] = user.role
            flash("Welcome back!", "success")
            return redirect(url_for("admin") if user.role == "admin" else url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html", mode="login")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name and email, and use a password with at least 8 characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "danger")
        else:
            user = User(name=name, email=email, password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            session.clear()
            session["user_id"] = user.id
            session["user_name"] = user.name
            session["role"] = user.role
            flash("Account created successfully. Complete your profile below.", "success")
            return redirect(url_for("dashboard"))
    return render_template("login.html", mode="signup")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    user = db.session.get(User, session["user_id"])
    if request.method == "POST" and request.form.get("form_type") == "profile":
        try:
            age = request.form.get("age", "").strip()
            user.age = int(age) if age else None
            if user.age is not None and not 1 <= user.age <= 120:
                raise ValueError
        except ValueError:
            flash("Age must be between 1 and 120.", "danger")
            return redirect(url_for("dashboard"))
        user.gender = request.form.get("gender", "")
        user.diet_type = request.form.get("diet_type", "balanced")
        user.budget = request.form.get("budget", "moderate")
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("dashboard"))

    assessments = Assessment.query.filter_by(user_id=user.id).order_by(Assessment.created_at.desc()).limit(10).all()
    latest = assessments[0] if assessments else None
    return render_template("dashboard.html", user=user, assessments=assessments, latest=latest)


@app.route("/predict", methods=["POST"])
@login_required
def predict():
    user = db.session.get(User, session["user_id"])
    symptoms = request.form.get("symptoms", "").strip()
    diet_type = request.form.get("diet_type", user.diet_type or "balanced")
    lifestyle = request.form.get("lifestyle", "moderately active")
    lab_values = request.form.get("lab_values", "").strip()
    try:
        fatigue_level = int(request.form.get("fatigue_level", "5"))
        if not 1 <= fatigue_level <= 10:
            raise ValueError
    except ValueError:
        return jsonify({"error": "Fatigue level must be a number from 1 to 10."}), 400
    if not symptoms:
        return jsonify({"error": "Please enter at least one symptom or type 'none'."}), 400

    result = assess_nutritional_risk(symptoms, diet_type, fatigue_level, lifestyle, lab_values)
    record = Assessment(
        user_id=user.id, symptoms=symptoms, diet_type=diet_type,
        fatigue_level=fatigue_level, lifestyle=lifestyle, lab_values=lab_values,
        risk_level=result["risk_level"],
        deficiencies="|".join(result["deficiencies"]),
        recommendations="|".join(result["recommendations"]),
        explanation=result["explanation"]
    )
    db.session.add(record)
    db.session.commit()
    result["id"] = record.id
    result["created_at"] = record.created_at.strftime("%d %b %Y, %I:%M %p")
    result["disclaimer"] = "Educational prototype only; not a diagnosis. Consult a qualified healthcare professional for symptoms or lab interpretation."
    return jsonify(result)


@app.route("/chat", methods=["POST"])
@login_required
def chat():
    message = request.form.get("message", "").strip().lower()
    if not message:
        return jsonify({"reply": "Please type a nutrition question."}), 400
    if any(word in message for word in ["iron", "anemia", "anaemia"]):
        reply = "Affordable iron-containing foods include lentils, beans, chickpeas and leafy greens. Pair plant sources with vitamin-C-rich foods. Persistent fatigue or suspected anemia should be discussed with a clinician."
    elif any(word in message for word in ["b12", "vitamin b12"]):
        reply = "Vitamin B12 is found naturally in animal foods and in some fortified foods. People following vegan diets may need a reliable fortified food or supplement plan; ask a healthcare professional for personal advice."
    elif any(word in message for word in ["vitamin d", "sunlight"]):
        reply = "Vitamin D status depends on several factors. Fortified foods may help, but do not rely on sunlight alone or start high-dose supplements without professional guidance."
    elif any(word in message for word in ["calcium", "bone"]):
        reply = "Calcium sources include dairy, ragi, calcium-set tofu and calcium-fortified alternatives. Needs vary by age and health circumstances."
    elif any(word in message for word in ["meal", "budget", "cheap", "affordable"]):
        reply = "A budget-friendly meal pattern can use rice or other whole grains, dal/beans, seasonal vegetables, fruit when available and an appropriate protein source. Adjust for allergies, culture and personal needs."
    else:
        reply = "I can share general information about iron, B12, vitamin D, calcium and balanced budget-friendly meals. I cannot diagnose deficiencies; discuss concerning symptoms or lab results with a qualified clinician."
    return jsonify({"reply": reply})


@app.route("/admin")
@admin_required
def admin():
    users = User.query.order_by(User.created_at.desc()).all()
    assessments = Assessment.query.order_by(Assessment.created_at.desc()).limit(20).all()
    stats = {
        "users": User.query.count(),
        "assessments": Assessment.query.count(),
        "high": Assessment.query.filter_by(risk_level="High").count(),
        "moderate": Assessment.query.filter_by(risk_level="Moderate").count(),
        "low": Assessment.query.filter_by(risk_level="Low").count()
    }
    return render_template("admin.html", users=users, assessments=assessments, stats=stats)


@app.route("/admin/user/<int:user_id>/role", methods=["POST"])
@admin_required
def change_role(user_id):
    user = db.session.get(User, user_id)
    if not user:
        flash("User not found.", "danger")
    elif user.id == session.get("user_id"):
        flash("You cannot change your own role here.", "warning")
    else:
        role = request.form.get("role")
        if role in ("user", "admin"):
            user.role = role
            db.session.commit()
            flash(f"Updated role for {user.email}.", "success")
    return redirect(url_for("admin"))


@app.cli.command("create-admin")
def create_admin():
    """Create an admin using ADMIN_NAME, ADMIN_EMAIL and ADMIN_PASSWORD environment variables."""
    name = os.environ.get("ADMIN_NAME", "NutriTracker Admin")
    email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    password = os.environ.get("ADMIN_PASSWORD", "")
    if not email or len(password) < 8:
        print("Set ADMIN_EMAIL and ADMIN_PASSWORD (at least 8 characters) before running this command.")
        return
    existing = User.query.filter_by(email=email).first()
    if existing:
        existing.role = "admin"
        existing.password_hash = generate_password_hash(password)
        existing.name = name
    else:
        db.session.add(User(name=name, email=email, password_hash=generate_password_hash(password), role="admin"))
    db.session.commit()
    print(f"Admin account ready: {email}")


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "0") == "1", port=int(os.environ.get("PORT", 5000)))
