from flask import Blueprint, render_template, request, redirect, url_for, send_file
from app import db
from models import Project, Material, Photo, Checklist, Customer
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# 한글 폰트 등록
pdfmetrics.registerFont(TTFont("NanumGothic", "static/fonts/NanumGothic.ttf"))

project_bp = Blueprint("project", __name__)

@project_bp.route("/")
def dashboard():
    projects = Project.query.all()
    return render_template("dashboard.html", projects=projects)

@project_bp.route("/projects/new", methods=["GET","POST"])
def project_new():
    customers = Customer.query.all()
    if request.method=="POST":
        customer_id = request.form.get("customer_id")
        p = Project(
            name=request.form.get("name"),
            type=request.form.get("type"),
            amount=int(request.form.get("amount") or 0),
            paid=int(request.form.get("paid") or 0),
            status=request.form.get("status"),
            customer_id=int(customer_id) if customer_id else None
        )
        db.session.add(p)
        db.session.commit()
        for item in ["접지 시공","절연저항 측정","누전차단기 설치","안전기기 비치"]:
            db.session.add(Checklist(project_id=p.id, item=item, done=False))
        db.session.commit()
        return redirect(url_for("project.dashboard"))
    return render_template("project_form.html", customers=customers)

@project_bp.route("/projects/<int:pid>")
def project_detail(pid):
    p = Project.query.get_or_404(pid)
    return render_template("project_detail.html", p=p)

@project_bp.route("/projects/<int:pid>/pdf")
def project_pdf(pid):
    p = Project.query.get_or_404(pid)
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    c.setFont("NanumGothic",16)
    c.drawString(50, height-50, f"견적서 - {p.name}")
    c.setFont("NanumGothic",12)
    if p.customer:
        c.drawString(50, height-80, f"고객: {p.customer.name} ({p.customer.phone})")
        c.drawString(50, height-100, f"주소: {p.customer.address}")
    c.drawString(50, height-120, f"공사종류: {p.type}")
    c.drawString(50, height-140, f"견적금액: {p.amount:,} 원")
    c.drawString(50, height-160, f"입금액: {p.paid:,} 원")
    c.drawString(50, height-180, f"미수금: {p.balance:,} 원")

    y = height-220
    c.drawString(50,y,"자재 내역:")
    y -= 20
    for m in p.materials:
        c.drawString(60,y,f"{m.name} x{m.quantity} = {m.price*m.quantity:,} 원")
        y -= 20

    c.showPage()
    c.save()
    buffer.seek(0)
    return send_file(buffer, as_attachment=True,
                     download_name=f"project_{p.id}.pdf",
                     mimetype="application/pdf")
