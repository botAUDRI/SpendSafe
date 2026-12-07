# SpendSafe – Secure Expense Tracker

SpendSafe is a Django web application where employees submit business expense claims and managers approve or reject them. It was built for the Secure Web Development module and it follows a secure software development life cycle.

## Roles

| Role | Can do |
|------|--------|
| Employee | Create, view, edit and delete their own expenses while they are pending |
| Manager | Everything an employee can, plus approve or reject other people's claims |
| Administrator | Everything a manager can, plus change user roles and read the audit log |

## Security controls

| Threat (OWASP Top 10) | Control |
|---|---|
| A01 Broken access control / IDOR | Every expense query is filtered by owner (404 for other users), role checks with `role_required` (403), no self-approval, approved claims are locked |
| A01 Mass assignment | Forms only accept listed fields; owner, status and role are set on the server |
| A02 Cryptographic failures | Argon2 password hashing, secret key in `.env`, HTTPS/HSTS and Secure cookies when `DJANGO_USE_HTTPS=True` |
| A03 Injection (SQL, XSS) | Django ORM parameterised queries, template auto-escaping, Content-Security-Policy without inline scripts |
| A05 Security misconfiguration | `DEBUG` off by default, `ALLOWED_HOSTS`, custom 403/404 pages, admin moved to `/secure-admin/`, `check --deploy` passes |
| A06 Vulnerable components | `pip-audit` in CI |
| A07 Authentication failures | 12-character minimum and common-password checks, lockout after 5 failed logins, generic login error, 15-minute idle timeout, POST-only logout |
| A08 / CSRF | CSRF token on every form, `SameSite=Strict` cookies, state changes only through POST |
| A09 Logging failures | Read-only audit log of logins, failures, lockouts, approvals and role changes, with log-injection protection |
| Clickjacking | `X-Frame-Options: DENY` and CSP `frame-ancestors 'none'` |

## Running locally (Windows PowerShell)

powershell
git clone https://github.com/botAUDRI/SpendSafe.git
cd SpendSafe
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"

Paste the printed value into `DJANGO_SECRET_KEY` in `.env` and set `DJANGO_DEBUG=True` for local development. Then:

powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver

Open http://127.0.0.1:8000

## Testing

```powershell
pip install -r requirements-dev.txt
python manage.py test
bandit -r accounts expenses config -x "*/tests.py,*/migrations/*"
pip-audit -r requirements.txt
```

The same checks run automatically on every push with GitHub Actions.


## How to use

1. Register an account. New accounts are always Employees.
2. Go to My expenses and click + New expense to submit a claim.
3. Log in as a Manager and open Review claims to approve or reject it.
4. Log in as an Administrator and open Manage users to change roles.
5. Administrators can read the audit log at /secure-admin/.

## My contributions

This is an individual project. I was responsible for all of it:

- **Planning and design:** requirements, use cases, threat model (DFD + STRIDE) and misuse cases.
- **Development:** Django project setup, custom User model with three roles, expense CRUD, manager approval workflow, admin role management, dashboard and UI.
- **Security controls:** Argon2 hashing, account lockout, owner-based access control (IDOR), role checks, self-approval block, CSRF and cookie hardening, Content-Security-Policy, HTTPS/HSTS switch, read-only audit log with log-injection protection, protected admin login.
- **Testing:** 22 automated security tests, manual attack testing, Bandit (SAST) and pip-audit scans.
- **DevSecOps:** GitHub Actions pipeline running tests and security scans on every push.
- **Documentation:** this README and the project report.