"""Library Management System Flask application and database operations."""

import os
import hmac
import random
from datetime import datetime, date, timedelta
from bson import ObjectId
from pymongo.errors import DuplicateKeyError, WriteError, OperationFailure
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_collections, check_connection, get_db

app = Flask(__name__)
secret_key = os.getenv("SECRET_KEY")

if not secret_key:
    raise RuntimeError("SECRET_KEY environment variable must be set.")

app.secret_key = secret_key

# Authentication Guard & Context Processors
@app.before_request
def require_login():
    """Require librarian login for protected routes."""
    public_paths = ["/login", "/static"]
    if any(request.path.startswith(p) for p in public_paths):
        return None
    if not session.get("logged_in"):
        return redirect(url_for("login"))


# Template Helper Filters
@app.template_filter("pretty_date")
def pretty_date(val):
    """Format datetime for clean display in HTML tables."""
    if isinstance(val, (datetime, date)):
        return val.strftime("%b %d, %Y")
    return str(val)[:10] if val else "—"


@app.template_filter("format_date")
def format_date(val):
    """Format date for HTML date inputs (YYYY-MM-DD)."""
    if isinstance(val, (datetime, date)):
        return val.strftime("%Y-%m-%d")
    return str(val)[:10] if val else ""


@app.context_processor
def inject_status():
    """Provides system online status and librarian session info to base.html on every page."""
    connected, _ = check_connection()
    return {
        "db_connected": connected,
        "current_user_email": session.get("user_email", ""),
        "current_user_name": session.get("user_name", "Librarian")
    }


# Librarian Authentication (Login & Logout)
@app.route("/login", methods=["GET", "POST"])
def login():
    """Librarian login page."""
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        # Find the librarian by email and verify the stored password securely.
        db = get_db()
        librarian = db["librarians"].find_one({"email": email})
        password_valid = False

        if librarian:
            stored_password = librarian.get("password", "")

            if stored_password.startswith(("scrypt:", "pbkdf2:")):
                password_valid = check_password_hash(stored_password, password)

            elif stored_password and hmac.compare_digest(stored_password, password):
                # Upgrade an existing plain-text password after successful login.
                db["librarians"].update_one(
                    {"_id": librarian["_id"], "password": stored_password},
                    {"$set": {"password": generate_password_hash(password)}}
                )
                password_valid = True

        if password_valid:
            session["logged_in"] = True
            session["user_email"] = email
            session["user_name"] = librarian.get("name", "Librarian")
            flash(f"Welcome back, {session['user_name']}!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid email or password. Access is restricted to authorized librarians.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Clear librarian session and redirect to login."""
    session.clear()
    flash("You have been signed out of the Librarian portal.", "info")
    return redirect(url_for("login"))


# Dashboard Route
@app.route("/")
def home():
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
def dashboard():
    books_col, students_col, issued_col = get_collections()
    now = datetime.now()

    # 1. MongoDB count_documents for key metrics
    total_books = books_col.count_documents({})
    total_students = students_col.count_documents({})
    issued_count = issued_col.count_documents({"status": "Issued"})
    overdue_count = issued_col.count_documents({"status": "Issued", "due_date": {"$lt": now}})

    # 2. MongoDB aggregation to sum copy totals directly in database
    copies_agg = list(books_col.aggregate([
        {
            "$group": {
                "_id": None,
                "total_stock": {"$sum": "$total_copies"},
                "total_available": {"$sum": "$available_copies"}
            }
        }
    ]))
    total_copies_stock = copies_agg[0]["total_stock"] if copies_agg else 0
    available_copies = copies_agg[0]["total_available"] if copies_agg else 0

    # 3. Recent records using find(), sort(), and limit()
    recent_books = list(books_col.find().sort("_id", -1).limit(5))
    recent_issues = list(issued_col.find().sort("_id", -1).limit(5))

    # 4. Aggregation pipeline for category summary chart
    pipeline = [
        {"$group": {"_id": "$category", "count": {"$sum": 1}, "total_copies": {"$sum": "$total_copies"}}},
        {"$sort": {"count": -1}}
    ]
    categories_agg = list(books_col.aggregate(pipeline))

    return render_template(
        "dashboard.html",
        total_books=total_books,
        total_students=total_students,
        available_copies=available_copies,
        total_copies_stock=total_copies_stock,
        issued_count=issued_count,
        overdue_count=overdue_count,
        recent_books=recent_books,
        recent_issues=recent_issues,
        categories_agg=categories_agg
    )


# Books Management (CRUD)
@app.route("/books")
def books_list():
    books_col, students_col, _ = get_collections()
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()

    # Build MongoDB query filter
    query = {}
    if category and category != "All":
        query["category"] = category
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"author": {"$regex": search, "$options": "i"}},
            {"isbn": {"$regex": search, "$options": "i"}}
        ]

    books = list(books_col.find(query).sort("title", 1))
    categories = sorted(books_col.distinct("category"))
    students = list(students_col.find().sort("name", 1))

    return render_template(
        "books.html",
        books=books,
        categories=categories,
        students=students,
        search_query=search,
        selected_category=category,
        today_date=date.today().strftime("%Y-%m-%d"),
        default_due_date=(date.today() + timedelta(days=14)).strftime("%Y-%m-%d")
    )


@app.route("/books/add", methods=["POST"])
def add_book():
    books_col, _, _ = get_collections()

    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    isbn = request.form.get("isbn", "").strip()
    category = request.form.get("category", "").strip()
    shelf_location = request.form.get("shelf_location", "").strip()
    year_str = request.form.get("publication_year", "")
    copies_str = request.form.get("total_copies", "")

    # Parse numeric values
    try:
        publication_year = int(year_str)
        total_copies = int(copies_str)
    except (ValueError, TypeError):
        flash("Publication year and total copies must be valid numbers.", "error")
        return redirect(url_for("books_list"))

    book_data = {
        "title": title,
        "author": author,
        "isbn": isbn,
        "category": category,
        "publication_year": publication_year,
        "year": publication_year,
        "total_copies": total_copies,
        "available_copies": total_copies,
        "shelf_location": shelf_location
    }

    # Insert record and let MongoDB $jsonSchema & unique index validate
    try:
        books_col.insert_one(book_data)
        flash(f"Book '{title}' added successfully!", "success")
    except DuplicateKeyError:
        flash(f"This ISBN '{isbn}' is already registered and already exists in the catalog.", "error")
    except (WriteError, OperationFailure):
        flash("Book details are invalid. Please check required fields, publication year (>= 1000), and total copies (>= 1).", "error")

    return redirect(url_for("books_list"))


@app.route("/books/edit/<book_id>", methods=["POST"])
def edit_book(book_id):
    books_col, _, issued_col = get_collections()
    try:
        obj_id = ObjectId(book_id)
    except Exception:
        flash("Invalid book ID.", "error")
        return redirect(url_for("books_list"))

    current_book = books_col.find_one({"_id": obj_id})
    if not current_book:
        flash("Book not found.", "error")
        return redirect(url_for("books_list"))

    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    isbn = request.form.get("isbn", "").strip()
    category = request.form.get("category", "").strip()
    shelf_location = request.form.get("shelf_location", "").strip()
    year_str = request.form.get("publication_year", "")
    copies_str = request.form.get("total_copies", "")

    try:
        publication_year = int(year_str)
        new_total = int(copies_str)
    except (ValueError, TypeError):
        flash("Publication year and total copies must be valid numbers.", "error")
        return redirect(url_for("books_list"))

    # Business rule: Cannot reduce total copies below currently issued count
    issued = current_book.get("total_copies", 0) - current_book.get("available_copies", 0)
    if new_total < issued:
        flash(f"Cannot set total copies to {new_total}. {issued} copy(ies) are currently issued.", "error")
        return redirect(url_for("books_list"))

    new_available = new_total - issued

    update_data = {
        "title": title,
        "author": author,
        "isbn": isbn,
        "category": category,
        "publication_year": publication_year,
        "year": publication_year,
        "total_copies": new_total,
        "available_copies": new_available,
        "shelf_location": shelf_location
    }

    try:
        books_col.update_one({"_id": obj_id}, {"$set": update_data})
        # Synchronise updated book title and ISBN across loan records
        issued_col.update_many(
            {"book_ref": obj_id},
            {"$set": {"book_title": title, "book_isbn": isbn}}
        )
        flash(f"Book '{title}' updated successfully!", "success")
    except DuplicateKeyError:
        flash(f"This ISBN '{isbn}' is already registered and already exists in the catalog.", "error")
    except (WriteError, OperationFailure):
        flash("Book details are invalid. Publication year must be at least 1000 and total copies at least 1.", "error")

    return redirect(url_for("books_list"))


@app.route("/books/delete/<book_id>", methods=["GET", "POST"])
def delete_book(book_id):
    books_col, _, issued_col = get_collections()
    try:
        obj_id = ObjectId(book_id)
    except Exception:
        flash("Invalid book ID.", "error")
        return redirect(url_for("books_list"))

    book = books_col.find_one({"_id": obj_id})
    if not book:
        flash("Book not found.", "error")
        return redirect(url_for("books_list"))

    # Clean up any associated circulation records for this book to maintain referential cleanliness
    issued_col.delete_many({"$or": [{"book_ref": obj_id}, {"book_title": book.get("title", "")}]})

    result = books_col.delete_one({"_id": obj_id})
    if result.deleted_count > 0:
        flash(f"Book '{book.get('title')}' deleted successfully.", "success")
    else:
        flash("Book could not be deleted.", "error")
    return redirect(url_for("books_list"))


# Students Management (CRUD)
def generate_student_id(students_col=None):
    """Generate a unique 10-digit numeric student ID."""
    if students_col is None:
        _, students_col, _ = get_collections()
    while True:
        candidate_id = str(random.randint(1000000000, 9999999999))
        if not students_col.find_one({"student_id": candidate_id}):
            return candidate_id


@app.route("/api/check_student_id")
def check_student_id():
    """Check if a student ID already exists in MongoDB."""
    _, students_col, _ = get_collections()
    sid = request.args.get("student_id", "").strip()
    if not sid:
        return jsonify({"exists": False})
    exists = students_col.count_documents({"student_id": sid}) > 0
    return jsonify({"exists": exists})


@app.route("/students")
def students_list():
    _, students_col, _ = get_collections()
    search = request.args.get("search", "").strip()

    query = {}
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"student_id": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}},
            {"course": {"$regex": search, "$options": "i"}}
        ]

    students = list(students_col.find(query).sort("name", 1))
    new_student_id = generate_student_id(students_col)

    return render_template(
        "students.html",
        students=students,
        search_query=search,
        new_student_id=new_student_id,
        form_data={},
        student_id_error=None,
        open_add_modal=False
    )


@app.route("/students/add", methods=["POST"])
def add_student():
    _, students_col, _ = get_collections()

    name = request.form.get("name", "").strip()
    student_id = request.form.get("student_id", "").strip()
    email = request.form.get("email", "").strip()
    course = request.form.get("course", "").strip()
    contact = request.form.get("contact", "").strip()

    # Generate random unique 10-digit ID if empty
    if not (student_id and student_id.isdigit() and len(student_id) == 10):
        student_id = generate_student_id(students_col)

    student_data = {
        "student_id": student_id,
        "name": name,
        "email": email,
        "course": course,
        "contact": contact
    }

    form_cache = {
        "student_id": student_id,
        "name": name,
        "email": email,
        "course": course,
        "contact": contact
    }

    # Pre-check if Student ID already exists in MongoDB
    if students_col.count_documents({"student_id": student_id}) > 0:
        students = list(students_col.find().sort("name", 1))
        return render_template(
            "students.html",
            students=students,
            search_query="",
            new_student_id=generate_student_id(students_col),
            open_add_modal=True,
            form_data=form_cache,
            student_id_error=f"Student ID '{student_id}' already exists! Please enter a different ID or click 🔄 to generate one."
        )

    try:
        students_col.insert_one(student_data)
        flash(f"Student '{name}' registered with 10-digit ID {student_id}!", "success")
        return redirect(url_for("students_list"))
    except DuplicateKeyError as err:
        err_msg = str(err)
        students = list(students_col.find().sort("name", 1))
        if "student_id" in err_msg:
            return render_template(
                "students.html",
                students=students,
                search_query="",
                new_student_id=generate_student_id(students_col),
                open_add_modal=True,
                form_data=form_cache,
                student_id_error=f"Student ID '{student_id}' already exists! Please enter a different ID or click 🔄."
            )
        elif "email" in err_msg:
            flash(f"Email '{email}' is already registered to another student.", "error")
            return render_template(
                "students.html",
                students=students,
                search_query="",
                new_student_id=generate_student_id(students_col),
                open_add_modal=True,
                form_data=form_cache,
                student_id_error=None
            )
        elif "contact" in err_msg:
            flash(f"Phone number '{contact}' is already registered to another student.", "error")
            return render_template(
                "students.html",
                students=students,
                search_query="",
                new_student_id=generate_student_id(students_col),
                open_add_modal=True,
                form_data=form_cache,
                student_id_error=None
            )
        else:
            flash("Duplicate information entered.", "error")
            return redirect(url_for("students_list"))
    except (WriteError, OperationFailure):
        flash("Student details are invalid: Phone number must be exactly 10 digits and email must contain '@'.", "error")
        return redirect(url_for("students_list"))


@app.route("/students/edit/<student_id>", methods=["POST"])
def edit_student(student_id):
    _, students_col, issued_col = get_collections()
    try:
        obj_id = ObjectId(student_id)
    except Exception:
        flash("Invalid student ID.", "error")
        return redirect(url_for("students_list"))

    existing_student = students_col.find_one({"_id": obj_id})
    if not existing_student:
        flash("Student not found.", "error")
        return redirect(url_for("students_list"))

    # Student ID is permanent once generated and cannot be modified
    fixed_sid = existing_student.get("student_id")
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    course = request.form.get("course", "").strip()
    contact = request.form.get("contact", "").strip()

    update_data = {
        "student_id": fixed_sid,
        "name": name,
        "email": email,
        "course": course,
        "contact": contact
    }

    try:
        students_col.update_one({"_id": obj_id}, {"$set": update_data})
        # Synchronise student details in active loans
        issued_col.update_many(
            {"student_ref": obj_id, "status": "Issued"},
            {"$set": {"student_id": fixed_sid, "student_name": name}}
        )
        flash(f"Student '{name}' updated successfully!", "success")
    except DuplicateKeyError as err:
        err_msg = str(err)
        if "email" in err_msg:
            flash(f"Email '{email}' is already registered to another student.", "error")
        elif "contact" in err_msg:
            flash(f"Phone number '{contact}' is already registered to another student.", "error")
        else:
            flash("Duplicate information entered.", "error")
    except (WriteError, OperationFailure):
        flash("Student details are invalid: Phone number must be exactly 10 digits and email must contain '@'.", "error")

    return redirect(url_for("students_list"))


@app.route("/students/delete/<student_id>", methods=["GET", "POST"])
def delete_student(student_id):
    _, students_col, issued_col = get_collections()
    try:
        obj_id = ObjectId(student_id)
    except Exception:
        flash("Invalid student ID.", "error")
        return redirect(url_for("students_list"))

    # Referential integrity: check active loans using count_documents()
    active_loans = issued_col.count_documents({"student_ref": obj_id, "status": "Issued"})
    if active_loans > 0:
        flash(f"Cannot delete student: {active_loans} book(s) are currently issued to them.", "error")
        return redirect(url_for("students_list"))

    result = students_col.delete_one({"_id": obj_id})
    if result.deleted_count > 0:
        flash("Student deleted successfully.", "success")
    else:
        flash("Student not found.", "error")
    return redirect(url_for("students_list"))


# Issued Books Management (Circulation & Full CRUD)
@app.route("/issues")
def issues_list():
    books_col, students_col, issued_col = get_collections()
    now = datetime.now()
    status_filter = request.args.get("status", "All").strip()
    search = request.args.get("search", "").strip()

    # Build status query
    query = {}
    if status_filter == "Issued":
        query["status"] = "Issued"
    elif status_filter == "Returned":
        query["status"] = "Returned"
    elif status_filter == "Overdue":
        query["status"] = "Issued"
        query["due_date"] = {"$lt": now}

    # Search filter matching student, book title, or ISBN
    if search:
        matching_books = list(books_col.find(
            {"$or": [
                {"isbn": {"$regex": search, "$options": "i"}},
                {"title": {"$regex": search, "$options": "i"}}
            ]},
            {"_id": 1}
        ))
        matching_book_ids = [b["_id"] for b in matching_books]

        query["$or"] = [
            {"student_name": {"$regex": search, "$options": "i"}},
            {"student_id": {"$regex": search, "$options": "i"}},
            {"book_title": {"$regex": search, "$options": "i"}},
            {"book_isbn": {"$regex": search, "$options": "i"}},
            {"book_ref": {"$in": matching_book_ids}}
        ]

    issues = list(issued_col.find(query).sort("issue_date", -1))
    books = list(books_col.find().sort("title", 1))
    books_isbn_map = {b["_id"]: b.get("isbn", "") for b in books}

    for iss in issues:
        due = iss.get("due_date")
        iss["is_overdue"] = (iss.get("status") == "Issued" and isinstance(due, datetime) and due < now)
        iss["days_overdue"] = max(1, (now - due).days) if iss["is_overdue"] else 0
        if not iss.get("book_isbn") and iss.get("book_ref") in books_isbn_map:
            iss["book_isbn"] = books_isbn_map[iss["book_ref"]]

    students = list(students_col.find().sort("name", 1))

    return render_template(
        "issue_books.html",
        issues=issues,
        students=students,
        books=books,
        selected_status=status_filter,
        search_query=search,
        today_date=date.today().strftime("%Y-%m-%d"),
        default_due_date=(date.today() + timedelta(days=14)).strftime("%Y-%m-%d")
    )


@app.route("/issues/add", methods=["POST"])
def add_issue():
    books_col, students_col, issued_col = get_collections()
    student_ref = request.form.get("student_ref")
    book_ref = request.form.get("book_ref")
    issue_date_str = request.form.get("issue_date")
    due_date_str = request.form.get("due_date")
    redirect_target = request.form.get("redirect_to", "issues")

    dest_url = url_for("books_list") if redirect_target == "books" else url_for("issues_list")

    try:
        student_obj = ObjectId(student_ref)
        book_obj = ObjectId(book_ref)
        issue_date = datetime.strptime(issue_date_str, "%Y-%m-%d")
        due_date = datetime.strptime(due_date_str, "%Y-%m-%d")
    except (ValueError, TypeError):
        flash("Please provide valid student, book, and dates.", "error")
        return redirect(dest_url)

    student = students_col.find_one({"_id": student_obj})
    book = books_col.find_one({"_id": book_obj})

    if not student or not book:
        flash("Student or book record not found.", "error")
        return redirect(dest_url)

    # 1. Use conditional MongoDB update to reserve an available copy atomically
    reserve_result = books_col.update_one(
        {
            "_id": book["_id"],
            "available_copies": {"$gt": 0}
        },
        {
            "$inc": {"available_copies": -1}
        }
    )

    if reserve_result.modified_count == 0:
        flash(f"No copies of '{book['title']}' are currently available for issue.", "error")
        return redirect(dest_url)

    # 2. Insert loan record
    issue_data = {
        "student_ref": student["_id"],
        "student_id": student["student_id"],
        "student_name": student["name"],
        "book_ref": book["_id"],
        "book_title": book["title"],
        "book_isbn": book.get("isbn", ""),
        "issue_date": issue_date,
        "due_date": due_date,
        "return_date": None,
        "status": "Issued"
    }

    try:
        issued_col.insert_one(issue_data)
        flash(f"Book '{book['title']}' issued to {student['name']} ({student['student_id']})!", "success")
    except Exception as err:
        # Rollback copy reservation if issue insertion fails
        books_col.update_one({"_id": book["_id"]}, {"$inc": {"available_copies": 1}})
        flash(f"Could not issue book: Document failed validation. ({err})", "error")

    return redirect(dest_url)


@app.route("/issues/return/<issue_id>", methods=["POST"])
def return_issue(issue_id):
    books_col, _, issued_col = get_collections()
    try:
        obj_id = ObjectId(issue_id)
    except Exception:
        flash("Invalid loan record ID.", "error")
        return redirect(url_for("issues_list"))

    # Atomically mark as Returned only if currently Issued
    issue = issued_col.find_one_and_update(
        {
            "_id": obj_id,
            "status": "Issued"
        },
        {
            "$set": {
                "status": "Returned",
                "return_date": datetime.now()
            }
        }
    )

    if not issue:
        flash("This book is already returned or record was not found.", "error")
        return redirect(url_for("issues_list"))

    # Increase available copies only because status update succeeded
    books_col.update_one({"_id": issue["book_ref"]}, {"$inc": {"available_copies": 1}})
    flash(f"Book '{issue['book_title']}' returned successfully!", "success")
    return redirect(url_for("issues_list"))


@app.route("/issues/edit/<issue_id>", methods=["POST"])
def edit_issue(issue_id):
    books_col, _, issued_col = get_collections()
    try:
        obj_id = ObjectId(issue_id)
        due_date = datetime.strptime(request.form.get("due_date", ""), "%Y-%m-%d")
        new_status = request.form.get("status", "Issued")
    except (ValueError, TypeError):
        flash("Please provide a valid due date.", "error")
        return redirect(url_for("issues_list"))

    issue = issued_col.find_one({"_id": obj_id})
    if not issue:
        flash("Loan record not found.", "error")
        return redirect(url_for("issues_list"))

    old_status = issue.get("status", "Issued")
    book_id = issue.get("book_ref")

    # Maintain copy counts using conditional updates and $inc:
    # 1. Issued -> Returned: restore 1 copy
    if old_status == "Issued" and new_status == "Returned":
        books_col.update_one({"_id": book_id}, {"$inc": {"available_copies": 1}})
        return_date = datetime.now()

    # 2. Returned -> Issued: reserve 1 copy
    elif old_status == "Returned" and new_status == "Issued":
        res = books_col.update_one(
            {"_id": book_id, "available_copies": {"$gt": 0}},
            {"$inc": {"available_copies": -1}}
        )
        if res.modified_count == 0:
            flash(f"Cannot set to Issued: No copies currently available for '{issue.get('book_title')}'.", "error")
            return redirect(url_for("issues_list"))
        return_date = None

    else:
        return_date = issue.get("return_date")
        if new_status == "Returned" and not return_date:
            return_date = datetime.now()

    updated_data = {
        "due_date": due_date,
        "return_date": return_date,
        "status": new_status
    }

    try:
        issued_col.update_one({"_id": obj_id}, {"$set": updated_data})
        flash("Loan record updated successfully!", "success")
    except (WriteError, OperationFailure) as err:
        flash(f"Could not update loan: Document failed validation. ({err})", "error")

    return redirect(url_for("issues_list"))


@app.route("/issues/delete/<issue_id>", methods=["GET", "POST"])
def delete_issue(issue_id):
    books_col, _, issued_col = get_collections()
    try:
        obj_id = ObjectId(issue_id)
    except Exception:
        flash("Invalid loan record ID.", "error")
        return redirect(url_for("issues_list"))

    # Atomically remove issue record
    issue = issued_col.find_one_and_delete({"_id": obj_id})
    if not issue:
        flash("Loan record not found.", "error")
        return redirect(url_for("issues_list"))

    # If the deleted loan was active (Issued), restore the copy
    if issue.get("status") == "Issued":
        books_col.update_one({"_id": issue["book_ref"]}, {"$inc": {"available_copies": 1}})

    flash("Loan record deleted successfully.", "success")
    return redirect(url_for("issues_list"))


# Reports Route (Simple MongoDB Aggregation)
@app.route("/reports")
def reports():
    books_col, _, issued_col = get_collections()
    now = datetime.now()

    # 1. MongoDB Aggregation Pipeline: Group books by category
    pipeline = [
        {
            "$group": {
                "_id": "$category",
                "titles_count": {"$sum": 1},
                "total_copies": {"$sum": "$total_copies"},
                "available_copies": {"$sum": "$available_copies"}
            }
        },
        {"$sort": {"titles_count": -1}}
    ]
    category_reports = list(books_col.aggregate(pipeline))
    for c in category_reports:
        c["issued_copies"] = c["total_copies"] - c["available_copies"]

    # 2. MongoDB Aggregation for overall stock summary
    stock_agg = list(books_col.aggregate([
        {
            "$group": {
                "_id": None,
                "total_copies": {"$sum": "$total_copies"},
                "total_available": {"$sum": "$available_copies"}
            }
        }
    ]))
    total_copies = stock_agg[0]["total_copies"] if stock_agg else 0
    total_available = stock_agg[0]["total_available"] if stock_agg else 0
    total_issued = total_copies - total_available

    # 3. Overdue and returned lists with MongoDB query filters
    overdue_issues = list(issued_col.find({"status": "Issued", "due_date": {"$lt": now}}).sort("due_date", 1))
    for o in overdue_issues:
        due = o.get("due_date")
        o["days_overdue"] = max(1, (now - due).days) if isinstance(due, datetime) else 0

    recently_returned = list(issued_col.find({"status": "Returned"}).sort("return_date", -1).limit(10))

    return render_template(
        "reports.html",
        category_reports=category_reports,
        total_copies=total_copies,
        total_available=total_available,
        total_issued=total_issued,
        overdue_issues=overdue_issues,
        recently_returned=recently_returned
    )


# Application Startup
if __name__ == "__main__":
    from database import init_indexes, init_validators, get_db
    db = get_db()
    init_indexes(db)
    init_validators(db)
    port = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "False").lower() in ("true", "1", "t")
    print("=" * 60)
    print("Library Management System (Flask + PyMongo)")
    print(f"Running on http://127.0.0.1:{port}")
    print("=" * 60)
    app.run(host="127.0.0.1", port=port, debug=debug)
