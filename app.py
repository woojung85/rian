from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
from datetime import datetime, date
import os
from werkzeug.middleware.proxy_fix import ProxyFix
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app)

# Config
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///electricerp.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET", "dev-secret")

db = SQLAlchemy(app)

# --- Models ---
class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    client = db.Column(db.String(200))
    phone = db.Column(db.String(50))
    address = db.Column(db.String(300))
    type = db.Column(db.String(100)) # ex) 증설, 조명, 간판, 누전 등
    status = db.Column(db.String(50), default="상담")
    estimate = db.Column(db.Float, default=0.0)  # 견적금액
    deposit = db.Column(db.Float, default=0.0)   # 선금/계약금
    received = db.Column(db.Float, default=0.0)  # 누적 입금
    due_date = db.Column(db.Date)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    materials = db.relationship("Material", backref="project", cascade="all, delete-orphan")

    @property
    def material_cost(self):
        return sum((m.unit_cost or 0.0) * (m.quantity or 0.0) for m in self.materials)

    @property
    def margin(self):
        return (self.estimate or 0.0) - self.material_cost

class Material(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    spec = db.Column(db.String(200))   # 규격/모델
    vendor = db.Column(db.String(200))
    quantity = db.Column(db.Float, default=1.0)
    unit_cost = db.Column(db.Float, default=0.0)
    note = db.Column(db.String(300))

# --- Auth (very simple single-password auth) ---
def is_authed():
    return session.get("authed") is True

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        pw = request.form.get("password", "")
        expected = os.environ.get("APP_PASSWORD", "changeme")
        if pw == expected:
            session["authed"] = True
            flash("로그인 성공", "success")
            return redirect(url_for("index"))
        else:
            flash("비밀번호가 올바르지 않습니다.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("로그아웃 되었습니다.", "info")
    return redirect(url_for("login"))

# --- Routes ---
@app.route("/")
def index():
    if not is_authed():
        return redirect(url_for("login"))
    # Summary KPIs
    total_projects = db.session.scalar(db.select(func.count(Project.id)))
    total_estimate = db.session.scalar(db.select(func.coalesce(func.sum(Project.estimate), 0.0)))
    total_received = db.session.scalar(db.select(func.coalesce(func.sum(Project.received), 0.0)))
    total_materials = db.session.scalar(db.select(func.coalesce(func.sum(Material.unit_cost * Material.quantity), 0.0)))
    return render_template("index.html",
                           total_projects=total_projects or 0,
                           total_estimate=total_estimate or 0.0,
                           total_received=total_received or 0.0,
                           total_materials=total_materials or 0.0)

@app.route("/projects")
def projects():
    if not is_authed():
        return redirect(url_for("login"))
    q = request.args.get("q", "").strip()
    query = db.select(Project).order_by(Project.created_at.desc())
    if q:
        like = f"%{q}%"
        query = query.filter(Project.name.ilike(like) | Project.client.ilike(like) | Project.address.ilike(like))
    items = db.session.scalars(query).all()
    return render_template("projects.html", items=items, q=q)

@app.route("/projects/new", methods=["GET", "POST"])
def project_new():
    if not is_authed():
        return redirect(url_for("login"))
    if request.method == "POST":
        p = Project(
            name=request.form.get("name") or "무제 프로젝트",
            client=request.form.get("client"),
            phone=request.form.get("phone"),
            address=request.form.get("address"),
            type=request.form.get("type"),
            status=request.form.get("status") or "상담",
            estimate=float(request.form.get("estimate") or 0.0),
            deposit=float(request.form.get("deposit") or 0.0),
            received=float(request.form.get("received") or 0.0),
            due_date=datetime.strptime(request.form.get("due_date"), "%Y-%m-%d").date() if request.form.get("due_date") else None,
            notes=request.form.get("notes"),
        )
        db.session.add(p)
        db.session.commit()
        flash("프로젝트가 생성되었습니다.", "success")
        return redirect(url_for("projects"))
    return render_template("project_form.html", item=None)

@app.route("/projects/<int:pid>/edit", methods=["GET", "POST"])
def project_edit(pid):
    if not is_authed():
        return redirect(url_for("login"))
    p = db.get_or_404(Project, pid)
    if request.method == "POST":
        p.name = request.form.get("name") or p.name
        p.client = request.form.get("client")
        p.phone = request.form.get("phone")
        p.address = request.form.get("address")
        p.type = request.form.get("type")
        p.status = request.form.get("status") or p.status
        p.estimate = float(request.form.get("estimate") or 0.0)
        p.deposit = float(request.form.get("deposit") or 0.0)
        p.received = float(request.form.get("received") or 0.0)
        p.due_date = datetime.strptime(request.form.get("due_date"), "%Y-%m-%d").date() if request.form.get("due_date") else None
        p.notes = request.form.get("notes")
        db.session.commit()
        flash("프로젝트가 수정되었습니다.", "success")
        return redirect(url_for("projects"))
    return render_template("project_form.html", item=p)

@app.route("/projects/<int:pid>/delete", methods=["POST"])
def project_delete(pid):
    if not is_authed():
        return redirect(url_for("login"))
    p = db.get_or_404(Project, pid)
    db.session.delete(p)
    db.session.commit()
    flash("프로젝트가 삭제되었습니다.", "warning")
    return redirect(url_for("projects"))

# Materials
@app.route("/projects/<int:pid>/materials", methods=["GET", "POST"])
def materials(pid):
    if not is_authed():
        return redirect(url_for("login"))
    p = db.get_or_404(Project, pid)
    if request.method == "POST":
        m = Material(
            project_id=pid,
            name=request.form.get("name") or "자재",
            spec=request.form.get("spec"),
            vendor=request.form.get("vendor"),
            quantity=float(request.form.get("quantity") or 1.0),
            unit_cost=float(request.form.get("unit_cost") or 0.0),
            note=request.form.get("note")
        )
        db.session.add(m)
        db.session.commit()
        flash("자재가 추가되었습니다.", "success")
        return redirect(url_for("materials", pid=pid))
    mats = db.session.scalars(db.select(Material).where(Material.project_id == pid).order_by(Material.id.desc())).all()
    return render_template("materials.html", p=p, mats=mats)

@app.route("/materials/<int:mid>/delete", methods=["POST"])
def material_delete(mid):
    if not is_authed():
        return redirect(url_for("login"))
    m = db.get_or_404(Material, mid)
    pid = m.project_id
    db.session.delete(m)
    db.session.commit()
    flash("자재가 삭제되었습니다.", "warning")
    return redirect(url_for("materials", pid=pid))

# Init DB
@app.cli.command("init-db")
def init_db():
    db.create_all()
    print("DB initialized")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=int(os.environ.get("FLASK_RUN_PORT", 5000)))
