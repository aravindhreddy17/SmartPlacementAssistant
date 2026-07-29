from flask import Flask, render_template, request, redirect, session, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from werkzeug.utils import secure_filename
from reportlab.pdfgen import canvas
import os

app = Flask(__name__)

app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USERNAME"] = "YOUR_GMAIL@gmail.com"
app.config["MAIL_PASSWORD"] = "YOUR_APP_PASSWORD"

mail = Mail(app)

app.secret_key = "your_secret_key"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///placement.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# -------------------- STUDENT --------------------

class Student(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100))

    email = db.Column(db.String(100), unique=True)

    password = db.Column(db.String(100))


# -------------------- COMPANY --------------------

class Company(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    company_name = db.Column(db.String(100))

    package = db.Column(db.String(50))

    location = db.Column(db.String(100))


# -------------------- APPLICATION --------------------

class Application(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    student_email = db.Column(db.String(100))

    company_name = db.Column(db.String(100))


# -------------------- RESUME --------------------

class Resume(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    student_email = db.Column(db.String(100))

    filename = db.Column(db.String(200))


with app.app_context():
    db.create_all()


# -------------------- LOGIN --------------------

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        student = Student.query.filter_by(
            email=email,
            password=password
        ).first()

        if student:

            session["email"] = student.email
            session["name"] = student.name

            return redirect("/dashboard")

        else:

            flash("Invalid Email or Password", "danger")
            return redirect("/")

    return render_template("login.html")


# -------------------- REGISTER --------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        email = request.form["email"]

        existing = Student.query.filter_by(email=email).first()

        if existing:

            flash("Email already registered. Please Login.", "warning")
            return redirect("/register")

        student = Student(

            name=request.form["name"],
            email=email,
            password=request.form["password"]

        )

        db.session.add(student)
        db.session.commit()

        flash("Registration Successful! Please Login.", "success")

        return redirect("/")

    return render_template("register.html")

# -------------------- DASHBOARD --------------------

@app.route("/dashboard")
def dashboard():

    if "email" not in session:
        return redirect("/")

    total_companies = Company.query.count()

    total_applications = Application.query.filter_by(
        student_email=session["email"]
    ).count()

    resume = Resume.query.filter_by(
        student_email=session["email"]
    ).first()

    if resume:
        resume_status = "Uploaded ✅"
    else:
        resume_status = "Not Uploaded ❌"

    return render_template(
        "student_dashboard.html",
        name=session["name"],
        total_companies=total_companies,
        total_applications=total_applications,
        resume_status=resume_status
    )


# -------------------- COMPANIES --------------------

@app.route("/companies")
def companies():

    if "email" not in session:
        return redirect("/")

    search = request.args.get("search", "")
    location = request.args.get("location", "")
    package = request.args.get("package", "")

    query = Company.query

    if search:
        query = query.filter(
            Company.company_name.contains(search)
        )

    if location:
        query = query.filter(
            Company.location.contains(location)
        )

    if package:
        query = query.filter(
            Company.package.contains(package)
        )

    all_companies = query.all()

    return render_template(
        "companies.html",
        companies=all_companies,
        search=search,
        location=location,
        package=package
    )

# -------------------- APPLY JOB --------------------
@app.route("/apply/<int:id>")
def apply(id):

    if "email" not in session:
        return redirect("/")

    company = Company.query.get(id)

    already = Application.query.filter_by(
        student_email=session["email"],
        company_name=company.company_name
    ).first()

    if already:
        return "Already Applied"

    application = Application(
        student_email=session["email"],
        company_name=company.company_name
    )

    db.session.add(application)
    db.session.commit()

    try:

        msg = Message(
            subject="Application Submitted Successfully",
            sender=app.config["MAIL_USERNAME"],
            recipients=[session["email"]]
        )

        msg.body = f"""
Hello {session['name']},

Your application has been submitted successfully.

Company : {company.company_name}
Package : {company.package}
Location : {company.location}

Thank you for using Smart Placement Assistant.

Best Wishes!
"""

        mail.send(msg)

    except Exception as e:

        print("Mail Error:", e)

    return redirect("/my_applications")


# -------------------- MY APPLICATIONS --------------------

@app.route("/my_applications")
def my_applications():

    if "email" not in session:
        return redirect("/")

    apps = Application.query.filter_by(
        student_email=session["email"]
    ).all()

    return render_template(
        "applications.html",
        applications=apps
    )


# -------------------- SAMPLE COMPANIES --------------------

@app.route("/add_sample")
def add_sample():

    if Company.query.count() == 0:

        companies = [

            Company(
                company_name="TCS",
                package="4 LPA",
                location="Hyderabad"
            ),

            Company(
                company_name="Infosys",
                package="5 LPA",
                location="Bangalore"
            ),

            Company(
                company_name="Accenture",
                package="6 LPA",
                location="Chennai"
            ),

            Company(
                company_name="Wipro",
                package="4.5 LPA",
                location="Pune"
            ),

            Company(
                company_name="Capgemini",
                package="5.5 LPA",
                location="Hyderabad"
            )

        ]

        db.session.add_all(companies)
        db.session.commit()

    return redirect("/companies")

# -------------------- RESUME UPLOAD --------------------

@app.route("/resume", methods=["GET", "POST"])
def resume():

    if "email" not in session:
        return redirect("/")

    if request.method == "POST":

        file = request.files["resume"]

        if file.filename != "":

            filename = secure_filename(file.filename)

            os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

            file.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    filename
                )
            )

            r = Resume(
                student_email=session["email"],
                filename=filename
            )

            db.session.add(r)
            db.session.commit()

            flash("Resume Uploaded Successfully!", "success")

            return redirect("/dashboard")

    return render_template("resume.html")

# -------------------- ADMIN LOGIN --------------------

@app.route("/admin", methods=["GET", "POST"])
def admin():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":

            session["admin"] = True
            flash("Admin Login Successful!", "success")
            return redirect("/admin_dashboard")

        flash("Invalid Admin Credentials", "danger")

    return render_template("admin_login.html")

# -------------------- ADMIN DASHBOARD --------------------

@app.route("/admin_dashboard")
def admin_dashboard():

    if "admin" not in session:
        return redirect("/admin")

    search = request.args.get("search", "")

    if search:

        students = Student.query.filter(
            (Student.name.contains(search)) |
            (Student.email.contains(search))
        ).all()

    else:

        students = Student.query.all()

    companies = Company.query.all()
    applications = Application.query.all()
    resumes = Resume.query.all()

    total_students = Student.query.count()
    total_companies = Company.query.count()
    total_applications = Application.query.count()
    total_resumes = Resume.query.count()

    return render_template(
        "admin_dashboard.html",
        students=students,
        companies=companies,
        applications=applications,
        resumes=resumes,
        search=search,
        total_students=total_students,
        total_companies=total_companies,
        total_applications=total_applications,
        total_resumes=total_resumes
    )

# -------------------- ADD COMPANY --------------------

@app.route("/add_company", methods=["GET", "POST"])
def add_company():

    if "admin" not in session:
        return redirect("/admin")

    if request.method == "POST":

        company = Company(

            company_name=request.form["company_name"],

            package=request.form["package"],

            location=request.form["location"]

        )

        db.session.add(company)

        db.session.commit()

        return redirect("/admin_dashboard")

    return render_template("add_company.html")

# -------------------- EDIT COMPANY --------------------

@app.route("/edit_company/<int:id>", methods=["GET", "POST"])
def edit_company(id):

    if "admin" not in session:
        return redirect("/admin")

    company = Company.query.get_or_404(id)

    if request.method == "POST":

        company.company_name = request.form["company_name"]
        company.package = request.form["package"]
        company.location = request.form["location"]

        db.session.commit()

        flash("Company Updated Successfully!", "success")

        return redirect("/admin_dashboard")

    return render_template(
        "edit_company.html",
        company=company
    )

# -------------------- DELETE COMPANY --------------------

@app.route("/delete_company/<int:id>")
def delete_company(id):

    if "admin" not in session:
        return redirect("/admin")

    company = Company.query.get(id)

    if company:

        db.session.delete(company)

        db.session.commit()

    return redirect("/admin_dashboard")

# -------------------- DELETE STUDENT --------------------

@app.route("/delete_student/<int:id>")
def delete_student(id):

    if "admin" not in session:
        return redirect("/admin")

    student = Student.query.get(id)

    if student:

        Application.query.filter_by(
            student_email=student.email
        ).delete()

        Resume.query.filter_by(
            student_email=student.email
        ).delete()

        db.session.delete(student)
        db.session.commit()

    return redirect("/admin_dashboard")

# -------------------- PROFILE --------------------

@app.route("/profile")
def profile():

    if "email" not in session:
        return redirect("/")

    student = Student.query.filter_by(
        email=session["email"]
    ).first()

    total_applications = Application.query.filter_by(
        student_email=session["email"]
    ).count()

    resume = Resume.query.filter_by(
        student_email=session["email"]
    ).first()

    return render_template(
        "profile.html",
        student=student,
        total_applications=total_applications,
        resume=resume
    )

# -------------------- EDIT PROFILE --------------------

@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():

    if "email" not in session:
        return redirect("/")

    student = Student.query.filter_by(
        email=session["email"]
    ).first()

    if request.method == "POST":

        student.name = request.form["name"]

        student.password = request.form["password"]

        db.session.commit()

        session["name"] = student.name

        return redirect("/profile")

    return render_template(
        "edit_profile.html",
        student=student
    )

# -------------------- DOWNLOAD RESUME --------------------

@app.route("/download_resume/<filename>")
def download_resume(filename):

    if "admin" not in session:
        return redirect("/admin")

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename,
        as_attachment=True
    )

# -------------------- CHANGE PASSWORD --------------------

@app.route("/change_password", methods=["GET", "POST"])
def change_password():

    if "email" not in session:
        return redirect("/")

    if request.method == "POST":

        current = request.form["current"]
        new = request.form["new"]

        student = Student.query.filter_by(
            email=session["email"],
            password=current
        ).first()

        if not student:

            flash("Current Password is Incorrect!", "danger")

            return redirect("/change_password")

        student.password = new

        db.session.commit()

        flash("Password Changed Successfully!", "success")

        return redirect("/dashboard")

    return render_template("change_password.html")

# -------------------- PDF EXPORT --------------------

@app.route("/export_students_pdf")
def export_students_pdf():

    if "admin" not in session:
        return redirect("/admin")

    pdf_file = "students_report.pdf"

    c = canvas.Canvas(pdf_file)

    c.setFont("Helvetica-Bold", 16)
    c.drawString(180, 800, "Students Report")

    c.setFont("Helvetica", 12)

    y = 760

    students = Student.query.all()

    for student in students:

        c.drawString(
            50,
            y,
            f"{student.name} - {student.email}"
        )

        y -= 20

        if y < 50:
            c.showPage()
            y = 800

    c.save()

    return send_file(
        pdf_file,
        as_attachment=True
    )


# -------------------- LOGOUT --------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


# -------------------- RUN APP --------------------

if __name__ == "__main__":

    app.run(debug=True)