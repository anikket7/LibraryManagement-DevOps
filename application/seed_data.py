"""
Seed script to populate initial sample data for the Athena Library Management System.
Inserts sample books, students, and circulation records into MongoDB.
Safe to run multiple times without creating duplicate records.
"""

from datetime import datetime, timedelta
from database import get_db, get_collections, init_indexes, init_validators

SAMPLE_BOOKS = [
    {
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "isbn": "9780132350884",
        "category": "Computer Science",
        "publication_year": 2008,
        "total_copies": 5,
        "available_copies": 5,
        "shelf_location": "CS-A101"
    },
    {
        "title": "The Pragmatic Programmer",
        "author": "Andrew Hunt, David Thomas",
        "isbn": "9780135957059",
        "category": "Computer Science",
        "publication_year": 1999,
        "total_copies": 4,
        "available_copies": 4,
        "shelf_location": "CS-A102"
    },
    {
        "title": "Introduction to Algorithms",
        "author": "Thomas H. Cormen",
        "isbn": "9780262033848",
        "category": "Computer Science",
        "publication_year": 2009,
        "total_copies": 3,
        "available_copies": 3,
        "shelf_location": "CS-B201"
    },
    {
        "title": "Atomic Habits",
        "author": "James Clear",
        "isbn": "9780735211292",
        "category": "Self-Help",
        "publication_year": 2018,
        "total_copies": 4,
        "available_copies": 4,
        "shelf_location": "SH-C301"
    },
    {
        "title": "The Alchemist",
        "author": "Paulo Coelho",
        "isbn": "9780061122415",
        "category": "Fiction",
        "publication_year": 1988,
        "total_copies": 5,
        "available_copies": 5,
        "shelf_location": "FIC-D101"
    },
    {
        "title": "To Kill a Mockingbird",
        "author": "Harper Lee",
        "isbn": "9780060935467",
        "category": "Fiction",
        "publication_year": 1960,
        "total_copies": 3,
        "available_copies": 3,
        "shelf_location": "FIC-D102"
    },
    {
        "title": "A Brief History of Time",
        "author": "Stephen Hawking",
        "isbn": "9780553380163",
        "category": "Science",
        "publication_year": 1988,
        "total_copies": 3,
        "available_copies": 3,
        "shelf_location": "SCI-E201"
    },
    {
        "title": "Sapiens: A Brief History of Humankind",
        "author": "Yuval Noah Harari",
        "isbn": "9780062316097",
        "category": "History",
        "publication_year": 2011,
        "total_copies": 3,
        "available_copies": 3,
        "shelf_location": "HIST-F101"
    },
    {
        "title": "Wings of Fire",
        "author": "A. P. J. Abdul Kalam",
        "isbn": "9788173711466",
        "category": "Biography",
        "publication_year": 1999,
        "total_copies": 4,
        "available_copies": 4,
        "shelf_location": "BIO-G101"
    },
    {
        "title": "Steve Jobs",
        "author": "Walter Isaacson",
        "isbn": "9781451648539",
        "category": "Biography",
        "publication_year": 2011,
        "total_copies": 2,
        "available_copies": 2,
        "shelf_location": "BIO-G102"
    }
]

SAMPLE_STUDENTS = [
    {
        "student_id": "1000000001",
        "name": "Rahul Sharma",
        "email": "rahul.sharma@college.edu",
        "course": "B.Tech Computer Science",
        "contact": "9876543210"
    },
    {
        "student_id": "1000000002",
        "name": "Priya Verma",
        "email": "priya.verma@college.edu",
        "course": "BCA",
        "contact": "9876543211"
    },
    {
        "student_id": "1000000003",
        "name": "Aman Kumar",
        "email": "aman.kumar@college.edu",
        "course": "B.Tech Information Technology",
        "contact": "9876543212"
    },
    {
        "student_id": "1000000004",
        "name": "Neha Singh",
        "email": "neha.singh@college.edu",
        "course": "MCA",
        "contact": "9876543213"
    },
    {
        "student_id": "1000000005",
        "name": "Rohan Das",
        "email": "rohan.das@college.edu",
        "course": "BBA",
        "contact": "9876543214"
    }
]


def seed_database():
    """Seed books, students, and initial loan records."""
    print("=" * 60)
    print("Athena Library Management System - Seeding Database")
    print("=" * 60)

    db = get_db()
    init_indexes(db)
    init_validators(db)

    books_col, students_col, issued_col = get_collections()

    # 1. Seed Books
    inserted_books = 0
    for book in SAMPLE_BOOKS:
        if not books_col.find_one({"isbn": book["isbn"]}):
            books_col.insert_one(dict(book))
            inserted_books += 1
    print(f"[*] Books: {inserted_books} inserted, {books_col.count_documents({})} total.")

    # 2. Seed Students
    inserted_students = 0
    for student in SAMPLE_STUDENTS:
        if not students_col.find_one({"student_id": student["student_id"]}):
            students_col.insert_one(dict(student))
            inserted_students += 1
    print(f"[*] Students: {inserted_students} inserted, {students_col.count_documents({})} total.")

    # 3. Seed Circulation Records (Repeat-safe check using student_id and isbn)
    now = datetime.now()
    sample_loans = [
        {
            "student_id": "1000000001",
            "isbn": "9780132350884",  # Clean Code
            "issue_days_ago": 3,
            "due_days_ahead": 11,
            "status": "Issued"
        },
        {
            "student_id": "1000000002",
            "isbn": "9780061122415",  # The Alchemist (Overdue for testing)
            "issue_days_ago": 20,
            "due_days_ahead": -6,
            "status": "Issued"
        },
        {
            "student_id": "1000000003",
            "isbn": "9780735211292",  # Atomic Habits (Returned)
            "issue_days_ago": 15,
            "due_days_ahead": -1,
            "status": "Returned",
            "returned_days_ago": 2
        }
    ]

    inserted_loans = 0
    for loan in sample_loans:
        student = students_col.find_one({"student_id": loan["student_id"]})
        book = books_col.find_one({"isbn": loan["isbn"]})

        if not student or not book:
            continue

        existing = issued_col.find_one({
            "student_ref": student["_id"],
            "book_ref": book["_id"],
            "status": loan["status"]
        })

        if not existing:
            issue_date = now - timedelta(days=loan["issue_days_ago"])
            due_date = now + timedelta(days=loan["due_days_ahead"])
            return_date = (now - timedelta(days=loan["returned_days_ago"])) if loan["status"] == "Returned" else None

            loan_record = {
                "student_ref": student["_id"],
                "student_id": student["student_id"],
                "student_name": student["name"],
                "book_ref": book["_id"],
                "book_title": book["title"],
                "book_isbn": book["isbn"],
                "issue_date": issue_date,
                "due_date": due_date,
                "return_date": return_date,
                "status": loan["status"]
            }

            # Decrement available count if currently active loan
            if loan["status"] == "Issued" and book["available_copies"] > 0:
                books_col.update_one(
                    {"_id": book["_id"], "available_copies": {"$gt": 0}},
                    {"$inc": {"available_copies": -1}}
                )

            issued_col.insert_one(loan_record)
            inserted_loans += 1

    print(f"[*] Loans: {inserted_loans} inserted, {issued_col.count_documents({})} total.")
    print("=" * 60)
    print("Seeding complete! You can now run 'python app.py'")
    print("=" * 60)


if __name__ == "__main__":
    seed_database()
