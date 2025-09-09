import os
from flask import Flask, render_template, request, redirect, url_for, send_file
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from io import BytesIO

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///electricerp.db'
app.config['UPLOAD_FOLDER'] = os.path.join('static','uploads')
app.secret_key = "secret-key"

db = SQLAlchemy(app)

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    type = db.Column(db.String(50))
    amount = db.Column(db.Integer)
    paid = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default="상담")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    materials = db.relationship("Material", backref="project", cascade="all,delete-orphan")
    photos = db.relationship("Photo", backref="project", cascade="all,delete-orphan")
    checklists = db.relationship("Checklist", backref="project", cascade="all,delete-orphan")

    @property
    def balance(self):
        return (self.amount or 0) - (self.paid or 0)

class Material(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"))
    name = db.Column(db.String(100))
    quantity = db.Column(db.Integer, default=1)
    price = db.Column(db.Integer, default=0)

class Photo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"))
    filename = db.Column(db.String(200))
    category = db.Column(db.String(20))

class Checklist(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"))
    item = db.Column(db.String(100))
    done = db.Column(db.Boolean, default=False)

@app.route("/")
def dashboard():
    projects = Project.query.order_by(Project.created_at.desc()).all()
    return render_template("dashboard.html", projects=projects)

@app.route("/projects/new", methods=["GET","POST"])
def project_new():
    if request.method=="POST":
        p = Project(
            name=request.form.get("name"),
            type=request.form.get("type"),
            amount=int(request.form.get("amount") or 0),
            paid=int(request.form.get("paid") or 0),
            status=request.form.get("status")
        )
        db.session.add(p)
        db.session.commit()
        for item in ["접지 시공","절연저항 측정","누전차단기 설치","안전기기 비치"]:
            db.session.add(Checklist(project_id=p.id, item=item, done=False))
        db.session.commit()
        return redirect(url_for("dashboard"))
    return render_template("project_form.html")

@app.route("/projects/<int:pid>")
def project_detail(pid):
    p = Project.query.get_or_404(pid)
    return render_template("project_detail.html", p=p)

@app.route("/projects/<int:pid>/add_material", methods=["POST"])
def add_material(pid):
    m = Material(project_id=pid,
                 name=request.form.get("name"),
                 quantity=int(request.form.get("quantity") or 1),
                 price=int(request.form.get("price") or 0))
    db.session.add(m)
    db.session.commit()
    return redirect(url_for("project_detail", pid=pid))

@app.route("/projects/<int:pid>/upload_photo", methods=["POST"])
def upload_photo(pid):
    f = request.files.get("photo")
    category = request.form.get("category","before")
    if f:
        filename = f"{pid}_{category}_{f.filename}"
        path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        f.save(path)
        db.session.add(Photo(project_id=pid, filename=filename, category=category))
        db.session.commit()
    return redirect(url_for("project_detail", pid=pid))

@app.route("/checklist/<int:cid>/toggle")
def toggle_check(cid):
    c = Checklist.query.get_or_404(cid)
    c.done = not c.done
    db.session.commit()
    return redirect(url_for("project_detail", pid=c.project_id))

@app.route("/projects/<int:pid>/pdf")
def project_pdf(pid):
    p = Project.query.get_or_404(pid)
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    c.setFont("Helvetica-Bold",16)
    c.drawString(50, height-50, f"견적서 - {p.name}")
    c.setFont("Helvetica",12)
    c.drawString(50, height-80, f"공사종류: {p.type}")
    c.drawString(50, height-100, f"견적금액: {p.amount}원")
    c.drawString(50, height-120, f"입금액: {p.paid}원")
    c.drawString(50, height-140, f"미수금: {p.balance}원")

    y = height-180
    c.drawString(50,y,"자재 내역:")
    y -= 20
    for m in p.materials:
        c.drawString(60,y,f"{m.name} x{m.quantity} = {m.price*m.quantity}원")
        y -= 20

    c.showPage()
    c.save()
    buffer.seek(0)
    return send_file(buffer, as_attachment=True,
                     download_name=f"project_{p.id}.pdf",
                     mimetype="application/pdf")

if __name__=="__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
