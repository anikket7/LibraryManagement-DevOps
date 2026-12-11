# 📚 Athena Library Management System

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0%2B-black.svg?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Community%20Server-green.svg?logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![PyMongo](https://img.shields.io/badge/PyMongo-4.6%2B-brightgreen.svg?logo=mongodb&logoColor=white)](https://pymongo.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A modern, full-featured **Library Management System** built with **Python (Flask)** and **MongoDB (PyMongo)**. Designed for demonstration and practical evaluations, the project features direct document-level **NoSQL CRUD operations**, strict **MongoDB `$jsonSchema` validators**, **atomic copy tracking**, and an **aggregation pipeline** — wrapped in an elegant, responsive web interface.

---

## 📑 Table of Contents

- [Features](#-features)
- [Technology Stack](#-technology-stack)
- [Project Structure](#-project-structure)
- [Authentication & Default Credentials](#-authentication--default-credentials)
- [Database & Collection Design](#-database--collection-design)
- [PyMongo CRUD Operations in Code](#-pymongo-crud-operations-in-code)
- [MongoDB Aggregation Pipeline](#-mongodb-aggregation-pipeline)
- [Installation & Quickstart Guide](#-installation--quickstart-guide)
- [Configuration (.env)](#-configuration-env)
- [Common Troubleshooting](#-common-troubleshooting)
- [Viva & Technical Interview Q&A](#-viva--technical-interview-qa)
- [License](#-license)

---

## ✨ Features

- 🔐 **Librarian Authentication**: Secure session-based login protecting all administrative routes.
- 📖 **Book Catalog Management**: Complete CRUD operations (Add, View, Live Search, Edit, and Delete) with unique ISBN index.
- 🎓 **Student Directory**: Student registration with unique 10-digit numeric ID generation and duplicate detection.
- 🔄 **Circulation (Issue & Return)**:
  - Instant book issue with atomic stock decrement (`$inc: -1`).
  - Safe book returns with automatic stock restoration (`$inc: +1`).
  - Active loan protection — prevents deleting books or students currently in circulation.
- 📊 **Analytics & Reports Dashboard**:
  - Live inventory cards (Total Titles, Total Copies, Available, Issued).
  - Category breakdown powered by MongoDB **Aggregation Pipeline** (`$group`, `$sort`).
  - Real-time overdue tracker highlighting overdue loans with day calculations.
  - Interactive Chart.js category visualization.
- 🛡️ **Database-Level Data Integrity**: Strict MongoDB `$jsonSchema` validators enforcing types, regex patterns, and numeric ranges.

---

## 🛠️ Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Backend Framework** | Python 3 + Flask 3 | Route handling, session management, and template rendering |
| **Database** | MongoDB Community Server / Atlas | Document-oriented NoSQL storage |
| **Database Driver** | PyMongo 4 | Direct MongoDB queries, operators, and aggregation pipelines |
| **Frontend** | HTML5, CSS3, JavaScript | Responsive dashboard, search filters, and modal dialogs |
| **Visuals & Icons** | Font Awesome 6 + Chart.js | Modern UI typography, indicators, and analytics chart |

---

## 📂 Project Structure

```text
Library/
│
├── app.py                      # Flask routes, authentication guard, circulation logic
├── database.py                 # MongoDB connection, strict $jsonSchema validators, unique indexes
├── seed_data.py                # Preloaded dataset (10 books, 5 students, 3 loans)
├── requirements.txt            # Required Python packages (Flask, PyMongo)
├── .env.example                # Configuration template (MongoDB URI, secret keys)
├── .gitignore                  # Git exclusions for Python cache, envs, and OS artifacts
├── .gitattributes              # Git line-ending normalization (LF)
├── README.md                   # Full documentation, setup instructions, and viva prep
│
├── templates/                  # Jinja2 HTML Templates
│   ├── base.html               # Shared layout, navbar, librarian session info & alerts
│   ├── login.html              # Dedicated Librarian Login Portal
│   ├── dashboard.html          # Overview metric cards, category chart & recent activity
│   ├── books.html              # Books catalog: Add, View, Search, Edit, Fast Issue, Delete
│   ├── students.html           # Students directory: Register, Search, ID Generator, Edit, Delete
│   ├── issue_books.html        # Circulation: Issue, Return, ISBN Search, Restricted Edit
│   └── reports.html            # Aggregation analytics and overdue reports
│
└── static/                     # Static Assets
    ├── style.css               # Clean, modern responsive stylesheet
    └── script.js               # Modal dialog handlers, live search, and auto-dismiss alerts
```

---

## 🔐 Authentication & Default Credentials

All dashboard, student, and book routes are protected by a session guard:

- **Login URL:** `http://127.0.0.1:5000/login`
- **Default Email:** `your-librarian-email@example.com`
- **Default Password:** `set-a-strong-unique-password`

> [!TIP]
> Credentials can also be configured via environment variables in `.env` (`DEFAULT_LIBRARIAN_EMAIL` and `DEFAULT_LIBRARIAN_PASSWORD`).

---

## 🗄️ Database & Collection Design

- **Database Name:** `library_db`
- **Connection URI:** `mongodb://localhost:27017/` (or MongoDB Atlas URI)

### 1. `books` Collection
```json
{
  "_id": ObjectId("..."),
  "title": "Clean Code",
  "author": "Robert C. Martin",
  "isbn": "9780132350884",
  "category": "Computer Science",
  "publication_year": 2008,
  "total_copies": 5,
  "available_copies": 4,
  "shelf_location": "CS-A101"
}
```
*Index:* Unique index on `isbn`.

### 2. `students` Collection
```json
{
  "_id": ObjectId("..."),
  "student_id": "1000000001",
  "name": "Rahul Sharma",
  "email": "rahul.sharma@college.edu",
  "course": "B.Tech Computer Science",
  "contact": "9876543210"
}
```
*Indexes:* Unique indexes on `student_id`, `email`, and `contact`.
*Validation:* 10-digit numeric `student_id` and 10-digit `contact`.

### 3. `issued_books` Collection
```json
{
  "_id": ObjectId("..."),
  "student_ref": ObjectId("..."),
  "student_id": "1000000001",
  "student_name": "Rahul Sharma",
  "book_ref": ObjectId("..."),
  "book_title": "Clean Code",
  "book_isbn": "9780132350884",
  "issue_date": ISODate("2026-10-24T00:00:00Z"),
  "due_date": ISODate("2026-11-07T00:00:00Z"),
  "return_date": null,
  "status": "Issued"
}
```

---

## ⚡ PyMongo CRUD Operations in Code

| Action | PyMongo Method | Implementation in `app.py` |
| :--- | :--- | :--- |
| **Add Book** | `insert_one()` | `books_col.insert_one(book_data)` |
| **List / Search Books** | `find()` | `books_col.find(query).sort("title", 1)` |
| **Find Specific Book** | `find_one()` | `books_col.find_one({"_id": ObjectId(book_id)})` |
| **Edit Book Details** | `update_one()` | `books_col.update_one({"_id": oid}, {"$set": update_data})` |
| **Delete Book** | `delete_one()` | `books_col.delete_one({"_id": oid})` |
| **Issue Book (Atomic)** | `insert_one()` + `update_one()` | Decrement stock: `books_col.update_one({"_id": b_oid}, {"$inc": {"available_copies": -1}})` |
| **Return Book (Atomic)** | `update_one()` + `update_one()` | Increment stock: `books_col.update_one({"_id": b_oid}, {"$inc": {"available_copies": 1}})` |
| **Category Summary** | `aggregate()` | Pipeline: `books_col.aggregate(pipeline)` |

---

## 🔬 MongoDB Aggregation Pipeline

On the **Reports** page, book distribution across genres is computed dynamically in MongoDB:

```python
pipeline = [
    # Stage 1: Group books by category and calculate total titles, copies, and availability
    {
        "$group": {
            "_id": "$category",
            "titles_count": {"$sum": 1},
            "total_copies": {"$sum": "$total_copies"},
            "available_copies": {"$sum": "$available_copies"}
        }
    },
    # Stage 2: Sort categories by number of titles in descending order
    {
        "$sort": {"titles_count": -1}
    }
]

category_reports = list(books_col.aggregate(pipeline))
```

---

## 💻 Installation & Quickstart Guide

### Prerequisites
- **Python 3.10+** installed ([python.org](https://www.python.org/downloads/))
- **MongoDB** Community Server running locally, or a **MongoDB Atlas** cluster URI

---

### Step 1: Clone the Repository

```bash
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>
```

---

### Step 2: Set Up Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

---

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

---

### Step 4: Configure Environment (Optional)

Create your `.env` file from the provided template:

```powershell
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

*(Defaults point to local `mongodb://localhost:27017/` and port `5000`, so running without modification works out of the box).*

---

### Step 5: Start MongoDB

**Windows:**
```powershell
net start MongoDB
```

**macOS (Homebrew):**
```bash
brew services start mongodb-community
```

**Linux (systemd):**
```bash
sudo systemctl start mongod
```

---

### Step 6: Load Sample Data

Run the repeat-safe seed script to initialize collections, indexes, and populate sample books, students, and active/returned loans:

```bash
python seed_data.py
```

---

### Step 7: Launch the Application

```bash
python app.py
```

Open your web browser and navigate to:
👉 **`http://127.0.0.1:5000`**

Log in using:
- **Email:** `your-librarian-email@example.com`
- **Password:** `set-a-strong-unique-password`

---

## ⚙️ Configuration (.env)

The following parameters can be customized via `.env`:

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `SECRET_KEY` | `generate-a-unique-secret-for-your-deployment` | Flask session encryption secret |
| `MONGO_URI` | `mongodb://localhost:27017/` | Local MongoDB or MongoDB Atlas URI |
| `DB_NAME` | `library_db` | Target MongoDB database name |
| `FLASK_PORT` | `5000` | Port for the local Flask web server |
| `FLASK_DEBUG` | `False` | Enable debug mode during development |
| `DEFAULT_LIBRARIAN_EMAIL` | `your-librarian-email@example.com` | Initial admin account email |
| `DEFAULT_LIBRARIAN_PASSWORD` | `set-a-strong-unique-password` | Initial admin account password |

---

## ⚠️ Common Troubleshooting

| Issue | Likely Cause | Solution |
| :--- | :--- | :--- |
| `ServerSelectionTimeoutError` | MongoDB service is stopped. | Run `net start MongoDB` (Windows) or `sudo systemctl start mongod` (Linux). |
| `DuplicateKeyError` | Duplicate ISBN, Student ID, Email, or Contact. | Enter unique identifiers or use the 🎲 button on the Students page. |
| `Cannot delete book/student` | Active circulation loan exists. | Return the book first under **Issue & Return Books** before deleting. |
| `Port 5000 in use` | Another Flask process is running. | Close other running Python terminal processes or set `FLASK_PORT=5001` in `.env`. |

---

## 🎓 Viva & Technical Interview Q&A

<details>
<summary><b>1. What is MongoDB and how does it differ from traditional SQL?</b></summary>
<br>
MongoDB is a document-oriented NoSQL database. Instead of storing data in rigid tabular relations with fixed schemas, MongoDB stores data in flexible, JSON-like BSON (Binary JSON) documents. This provides easy schema evolution and hierarchical nested documents.
</details>

<details>
<summary><b>2. What is PyMongo?</b></summary>
<br>
PyMongo is the official Python driver for MongoDB. It provides direct access to MongoDB query primitives, commands, and aggregation operators without overhead from an Object-Document Mapper (ODM).
</details>

<details>
<summary><b>3. What is an ObjectId in MongoDB?</b></summary>
<br>
An <code>ObjectId</code> is a 12-byte BSON primary key type automatically generated for the <code>_id</code> field. It consists of a 4-byte timestamp, a 5-byte random value, and a 3-byte incrementing counter, ensuring global uniqueness and chronological sorting.
</details>

<details>
<summary><b>4. How does this project prevent duplicate records?</b></summary>
<br>
By creating unique indexes in MongoDB:
<ul>
  <li><code>books.create_index("isbn", unique=True)</code></li>
  <li><code>students.create_index("student_id", unique=True)</code></li>
  <li><code>students.create_index("email", unique=True)</code></li>
  <li><code>students.create_index("contact", unique=True)</code></li>
</ul>
Attempting to insert a duplicate raises a <code>DuplicateKeyError</code>, which Flask intercepts and displays as a user-friendly alert.
</details>

<details>
<summary><b>5. Why is $inc used instead of Python calculations for copy counts?</b></summary>
<br>
<code>$inc</code> operates atomically inside the MongoDB database engine. If multiple librarians issue or return books concurrently, atomic increment/decrement prevents race conditions and ensures accurate stock numbers.
</details>

<details>
<summary><b>6. How is referential integrity enforced without foreign keys?</b></summary>
<br>
Application-level checks verify dependencies before destructive actions:
Before deleting a student or book, the application queries <code>issued_books.count_documents({"status": "Issued"})</code>. If active loans exist, the deletion is rejected with a flash error message.
</details>

<details>
<summary><b>7. How does the aggregation pipeline work on the Reports page?</b></summary>
<br>
It executes a multi-stage pipeline:
<ol>
  <li><code>$group</code>: Groups documents by the <code>$category</code> key and aggregates title counts and copy metrics using <code>{"$sum": 1}</code> and <code>{"$sum": "$total_copies"}</code>.</li>
  <li><code>$sort</code>: Orders results in descending order by title volume.</li>
</ol>
</details>

<details>
<summary><b>8. How are dates handled and compared in MongoDB queries?</b></summary>
<br>
Dates are stored as native BSON Date objects using Python's <code>datetime</code> class. This enables direct comparison queries, such as filtering overdue records using <code>{"status": "Issued", "due_date": {"$lt": datetime.now()}}</code>.
</details>

---

## 📜 License

This project is licensed under the [MIT License](LICENSE). You are free to use, modify, and distribute it for academic or personal projects.
