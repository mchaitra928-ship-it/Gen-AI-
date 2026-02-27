from flask import Flask, render_template, request, redirect, url_for, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import requests, io

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch

app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3"

# ---------------- DATABASE ----------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True)
    password = db.Column(db.String(150))

class Curriculum(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- AUTH ----------------
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        hashed = generate_password_hash(request.form["password"])
        new_user = User(username=request.form["username"], password=hashed)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form["username"]).first()
        if user and check_password_hash(user.password, request.form["password"]):
            login_user(user)
            return redirect(url_for("dashboard"))
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

# ---------------- DASHBOARD ----------------
@app.route("/")
@login_required
def dashboard():
    saved = Curriculum.query.filter_by(user_id=current_user.id).all()
    return render_template("dashboard.html", saved=saved)

@app.route("/generate")
@login_required
def generate():
    return render_template("generate.html")

@app.route("/preview/<int:id>")
@login_required
def preview(id):
    curriculum = Curriculum.query.get_or_404(id)
    return render_template("preview.html", curriculum=curriculum)

# ---------------- AI GENERATION ----------------
@app.route("/api/generate", methods=["POST"])
@login_required
def generate_api():
    data = request.json

    prompt = f"""
Create a structured semester-wise professional curriculum.

Skill: {data['skill']}
Level: {data['level']}
Semesters: {data['semesters']}
Weekly Hours: {data['weekly_hours']}
Industry Focus: {data['industry']}

Format clearly:

Semester 1
Course Name
- Topic
  Short explanation (1-2 lines)

Include final Capstone Project section.
Do NOT return JSON.
"""

    payload = {"model": MODEL_NAME, "prompt": prompt, "stream": False}
    response = requests.post(OLLAMA_URL, json=payload)
    output = response.json()["response"]

    new_curriculum = Curriculum(content=output, user_id=current_user.id)
    db.session.add(new_curriculum)
    db.session.commit()

    return jsonify({"content": output, "id": new_curriculum.id})

# ---------------- PDF ----------------
@app.route("/download/<int:id>")
@login_required
def download(id):
    curriculum = Curriculum.query.get_or_404(id)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    for line in curriculum.content.split("\n"):
        elements.append(Paragraph(line, styles["Normal"]))
        elements.append(Spacer(1, 0.2 * inch))

    doc.build(elements)
    buffer.seek(0)

    return send_file(buffer, as_attachment=True,
                     download_name="curriculum.pdf",
                     mimetype="application/pdf")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)