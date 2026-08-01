# Spendly – Personal Expense Tracker

A simple, beginner‑friendly web application for tracking personal expenses.  
Built with **Flask**, **SQLite**, and plain HTML/CSS/JavaScript, Spendly lets users register, log in, view a dashboard with spending summaries, add/edit/delete expenses, and see category‑wise breakdowns.

---

## Table of Contents
- [Project Overview](#project-overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Installation & Setup](#installation--setup)
- [Running the Application](#running-the-application)
- [Folder Structure](#folder-structure)
- [API / Routes Overview](#api--routes-overview)
- [How to Contribute](#how-to-contribute)
- [License](#license)
- [Contact & Support](#contact--support)

---

## Project Overview
Spendly is created as a learning/exercise project to demonstrate core web‑development concepts:
- User authentication (registration, login, logout) with secure password hashing.
- Server‑side rendering using Flask & Jinja2 templates.
- Persistent data storage with SQLite.
- Clean, responsive design using custom CSS (no frameworks).
- Extensible structure (blueprints ready for future growth).

The app is intentionally simple so newcomers can read, modify, and extend it without dealing with heavy tooling.

---

## Features
- **User Registration** – name, email, password (minimum 8 characters).  
- **Secure Login** – password verified with Werkzeug’s `hashpbkdf2_sha256`.  
- **Session‑based authentication** – Flask signed cookies.  
- **Dashboard (/profile)** – shows:
  - Logged‑in user’s name & email.  
  - Total spent this month, transaction count, top spending category.  
  - Recent transactions table (date, description, category, amount).  
  - Category‑wise bar chart (pure CSS).  
- **Expense Management** – add, edit, delete expenses (placeholder routes ready for implementation).  
- **Static Pages** – Home, Terms of Service, Privacy Policy.  
- **Responsive Layout** – works on mobile & desktop.  
- **Easy to Extend** – clear separation of concerns (routes, DB helpers, templates, static assets).  

---

## Tech Stack
| Layer | Technology |
|-------|------------|
| **Backend** | Python 3.11, Flask 3.1.3 |
| **Template Engine** | Jinja2 (bundled with Flask) |
| **Database** | SQLite 3 (file‑based) |
| **Authentication** | Werkzeug security utilities |
| **Frontend** | HTML5, CSS3 (custom), Google Fonts (DM Serif Display & DM Sans), vanilla JavaScript |
| **Tooling** | `pip` for dependencies, `venv` for virtual environment |
| **Version Control** | Git |

---

## Prerequisites
- **Python 3.8+** (tested with 3.11)  
- **pip** (Python package installer)  
- **Git** (optional, for cloning the repo)  
- A working terminal / command prompt  

No external services (e.g., PostgreSQL, Redis) are required.

---

## Installation & Setup
Follow these steps to get a copy running locally.

1. **Clone the repository**  
   ```bash
   git clone https://github.com/LearningGallery/Agentic-AI_Learning.git
   cd Agentic-AI_Learning/expense-tracker
   ```

2. **Create a virtual environment** (recommended)  
   ```bash
   # On macOS / Linux
   python3 -m venv venv
   source venv/bin/activate

   # On Windows
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies**  
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the database**  
   The application creates and seeds the SQLite database automatically on first run:
   ```bash
   python app.py
   ```
   You’ll see output indicating that `init_db()` and `seed_db()` have run.  
   *(You can stop the server with `Ctrl+C` after seeing the startup messages.)*

5. **Verify the database file**  
   A file named `spendly.db` should appear in the project root.

---

## Running the Application
```bash
# Ensure the virtual environment is active
source venv/bin/activate   # or .\venv\Scripts\activate on Windows

# Start the Flask development server
python app.py
```
The app will be available at **http://127.0.0.1:5001**.  
Open that URL in your browser.

**Demo credentials** (pre‑seeded):
- **Email:** `demo@spendly.com`  
- **Password:** `demo123`

You can also register a new user via the **Register** link.

---

## Folder Structure
```
expense-tracker/
├─ app.py                 # Main Flask application (routes, app factory)
├─ requirements.txt       # Python dependencies
├─ spendly.db             # SQLite database (created automatically)
├─ .gitignore
├─ README.md              # You are reading this
│
├─ database/              # Data‑access layer
│   ├─ __init__.py
│   └─ db.py              # SQLite connection helpers & seed data
│
├─ templates/             # Jinja2 HTML templates
│   ├─ base.html          # Common layout (navbar, footer)
│   ├─ landing.html
│   ├─ register.html
│   ├─ login.html
│   ├─ profile.html
│   ├─ terms.html
│   └─ privacy.html
│
├─ static/                # Static assets
│   ├─ css/
│   │   └─ style.css      # All custom styling & responsive rules
│   └─ js/
│       └─ main.js        # Placeholder for future client‑side logic
│
└─ .claude/               # Project‑specific helper scripts & specs
    ├─ commands/          # Slash‑command scripts (e.g., seed‑expense)
    ├─ specs/             # Feature specifications
    └─ plans/             # Implementation plans
```

---

## API / Routes Overview
All routes render HTML pages (no JSON API yet).  

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Landing page (home) |
| `GET`/`POST` | `/register` | Show registration form / create new user |
| `GET`/`POST` | `/login` | Show login form / authenticate user |
| `GET` | `/logout` | Clear session & redirect to home |
| `GET` | `/profile` | User dashboard (requires login) |
| `GET` | `/terms` | Terms of Service page |
| `GET` | `/privacy` | Privacy Policy page |
| `GET` | `/expenses/add` | *Placeholder* – add expense form (to be implemented) |
| `GET` | `/expenses/<int:id>/edit` | *Placeholder* – edit expense form |
| `GET` | `/expenses/<int:id>/delete` | *Placeholder* – delete expense action |

Future work can replace the placeholders with full CRUD implementation.

---

## How to Contribute
We welcome contributions! Please follow these simple steps:

1. **Fork the repository** on GitHub.  
2. **Create a new branch** for your feature or fix:  
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Make your changes**, keeping the code style consistent with the existing files.  
4. **Test locally** (run the app, verify your changes work).  
5. **Commit** with a clear message:  
   ```bash
   git commit -m "Add feature: short description"
   ```
6. **Push** to your fork:  
   ```bash
   git push origin feature/your-feature-name
   ```
7. **Open a Pull Request** against the `main` branch of the original repo.  
   Please include a brief description of what your PR does and any relevant screenshots.

**Code style hints** (optional but appreciated):
- Follow PEP 8 for Python.
- Keep HTML indentation at 2 spaces.
- Use descriptive variable/function names.
- Add docstrings to new functions.

---

## License
This project is released under the **MIT License** – see the `LICENSE` file (if present) for details. Feel free to use, modify, and distribute it for learning or commercial purposes.

---

## Contact & Support
- **GitHub Issues:** https://github.com/LearningGallery/Agentic-AI_Learning/issues  
- **Maintainer:** LearningGallery Team  

If you run into trouble, check the troubleshooting tips below or open an issue.

---

## Troubleshooting Quick Tips
| Symptom | Likely Cause | Fix |
|---------|--------------|-----|
| `ModuleNotFoundError: No module named 'flask'` | Dependencies not installed | Run `pip install -r requirements.txt` inside the activated venv |
| Database file not created / `sqlite3.OperationalError: no such table` | App didn’t run initialization | Delete `spendly.db` (if exists) and restart `python app.py` – the `init_db()` will recreate tables. |
| Cannot log in with demo credentials | Database not seeded or corrupted | Delete `spendly.db` and restart the app; the seed routine runs on startup. |
| Pages look unstyled | CSS not loading | Ensure you’re serving from the Flask `static` folder; clear browser cache. |
| Server fails to start (`Address already in use`) | Another process on port 5001 | Stop the other process or change the port in `app.py` (`port=5002`). |

---

Enjoy building and learning with Spendly! 🎉