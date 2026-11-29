# Job Portal

A web application where **anyone can post a job** and **job seekers can apply**.
One account does both. Built for the CSE 3206 open-ended project.

## What it does

| Who | Can |
|---|---|
| Visitor | Search and read open jobs |
| Member (any logged-in user) | Fill a profile, upload a PDF resume, save jobs, apply, withdraw, track status |
| Member who is hiring | Add a hiring profile, post jobs, publish or close them, review applicants, shortlist, schedule interviews, hire or reject |
| Admin | Remove bad job posts, block users, approve or reject hiring profiles, see totals |

Every status change sends the applicant an in-app notice and an email.

## Run it

Needs **Python 3.12 or newer**.

```bash
python -m venv venv
source venv/bin/activate         # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
python -m scripts.seed_demo      # optional sample jobs and accounts
python -m scripts.create_admin   # optional admin account
uvicorn app.main:app --reload
```

Then open <http://127.0.0.1:8000>. The API documentation is at `/docs`.

Sample accounts after `seed_demo` (the password is `DEMO_PASSWORD` in `scripts/seed_demo.py`):

| Email | Use |
|---|---|
| `rahim@example.com` | A job seeker with a resume |
| `nusrat@example.com` | Someone who has posted jobs |
| `admin@example.com` | The administrator |

Delete the `data` folder to start over.

## Tests

```bash
pytest                       # unit and API tests
pytest -m e2e                # browser tests, need Chrome installed
pytest --cov=app --cov-report=term-missing
```

## How it is built

Requests go **routes → services → repositories → database**. Routes never query the
database, so services are tested with mock repositories.

```
app/
  main.py            creates the application
  routes/            one file per module, plus pages.py for the web pages
  services/          business rules and the four design patterns
  repositories/      every database query
  models/            the eight tables
  templates/  static/
tests/   unit/  api/  e2e/
```

### Design patterns

| Pattern | Where | What it solves |
|---|---|---|
| Strategy | `services/ranking.py` | Three ways to order search results, without an if/else chain |
| Observer | `services/observers.py` | A status change notifies the applicant and the log; a new reaction is a new class |
| Factory Method | `services/notifications.py` | Each channel (in-app, email) creates its own sender |
| Adapter | `services/email.py` | `EmailGateway` hides `smtplib`, so tests use a mock |

### Security

Argon2 password hashes · signed `HttpOnly` session cookies · a CSRF token on every
change · role and ownership checked on the server · ORM queries only · templates
escape output · resumes are PDF-only, 2 MB maximum, stored outside the public folder
under random names and served only to the applicant and the person who posted the
job · failed logins limited to 5 per 15 minutes · no admin sign-up page.

## Notes

- SQLite and local file storage suit one machine. A busy site would need PostgreSQL and object storage.
- Emails print in the terminal until `SMTP_HOST` is set.
- Deadlines and interview times use the server's local time.
- Set `COOKIE_SECURE=true` when the site is served over HTTPS.
