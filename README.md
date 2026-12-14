# CodeLib - Online Code Library System

A working prototype of the system described in the CF313 Software Requirements
Specification. Developers publish reusable code snippets; anyone can search and
read them; registered developers rate, comment and report; an administrator keeps
the library clean.

Built with the **Python standard library only**. There is nothing to install, no
`pip`, no `npm`, no database server. One command starts it.

- Course: CF313 - Software Engineering
- Student: Samaa Mohamed Abdel Moneim - 24030075
- Deliverable: prototype (source code + SQL schema), part of the project deliverables in section 7 of the SRS

---

## 1. How to run it

1. Unzip the folder `CodeLib` anywhere (for example on the Desktop).
2. Open a terminal in that folder.
   - Windows: open the folder, click the address bar, type `cmd` and press Enter.
   - macOS / Linux: right-click the folder, "Open in Terminal".
3. Start the server:

   ```
   python app.py
   ```

   If `python` is not recognised on Windows, use `py app.py`.
   On macOS or Linux use `python3 app.py`.

4. The browser opens by itself at **http://localhost:8000**.
   If it does not, open that address yourself.
5. Stop the server with `Ctrl+C` in the terminal.

The first run creates the database file `codelib.db` next to `app.py` and fills it
with the sample data. Nothing else is needed.

To start again from clean sample data: stop the server, delete `codelib.db`, run
`python app.py` again.

## 2. Accounts to log in with

| Role | Email | Password |
| --- | --- | --- |
| Administrator | `admin@codelib.dev` | `Admin12345` |
| Developer | `samaa@codelib.dev` | `Samaa12345` |
| Developer | `omar@codelib.dev` | `Omar12345` |
| Developer | `lina@codelib.dev` | `Lina12345` |
| Developer | `yara@codelib.dev` | `Yara12345` |

Or register a new account from the **Create account** button. Registration is
followed by an email-verification step; the prototype has no mail server, so the
verification link is shown on the page and stored in the simulated outbox.

## 3. What you can do

**Guest** - browse the library, search by keyword, filter by language, category
or tag, sort by newest, best rated or most viewed, read any public snippet.

**Developer** - everything above, plus: upload a snippet (title, description,
code, language, category, tags, public or private), edit or delete only your own
snippets, give one rating from 1 to 5, comment and edit your own comments, report
a snippet or a comment, and edit your profile and password.

**Administrator** - review the moderation queue, remove or restore reported
content, dismiss reports, block and unblock accounts, add / rename / delete
categories and delete tags, and read the activity log and the simulated email
outbox.

## 4. How the requirements are covered

| Requirement | Where it lives |
| --- | --- |
| FR-01 registration, unique username/email, password >= 8 | `services.register` |
| FR-02 email verification before activation | `services.verify_email`, `/verify` |
| FR-03 login, 30-minute idle session | `services.authenticate`, `services.session_user` |
| FR-04 password reset by link | `services.request_reset`, `services.reset_password` |
| FR-05 profile update (username, email, password) | `services.update_profile`, `/profile` |
| FR-06 create a snippet with all fields | `services.create_snippet`, `/snippets/new` |
| FR-07 edit/delete only your own snippets | `services.update_snippet`, `services.delete_snippet` |
| FR-08 specific errors for empty title, empty code, unsupported language | `services._snippet_errors` |
| FR-09 keyword search across title, description, code and tags, ranked | `services.browse` (`_score`) |
| FR-10 browse by category, language or tag | `services.browse` filters |
| FR-11 snippet page with author, rating, comments, view counter | `views.snippet_detail` |
| FR-12 one rating per developer per snippet, average recomputed | `services.rate` |
| FR-13 comments in chronological order, edit and delete your own | `services.add_comment`, `services.edit_comment`, `services.delete_comment` |
| FR-14 report a snippet or comment with a reason | `services.report` |
| FR-15 moderation queue with remove / restore / dismiss | `services.resolve_report`, `/admin` |
| FR-16 removed content hidden immediately, decision recorded | `services.resolve_report`, `moderation_log` |
| FR-17 block and unblock users; blocked users cannot log in | `services.set_blocked`, `services.authenticate` |
| FR-18 add, rename, delete categories; snippets keep their link on rename | `services.add_category`, `rename_category`, `delete_category` |
| FR-19 guests and non-administrators denied | `App.require_user`, `App.require_admin` |
| FR-20 email the author when a snippet is removed | `services.resolve_report` + `email_outbox` |
| FR-21 author, creation and update dates stored | `schema.sql`, `services.now()` |
| FR-22 every moderation action recorded with admin, action, target, time | `moderation_log`, `/admin/activity` |

Non-functional notes: all SQL uses parameters (NFR-06), every value is HTML
escaped before it reaches the page (NFR-06), passwords are salted PBKDF2-SHA256
hashes and never stored in clear text (NFR-04), the session id is regenerated at
login (NFR-05), every form keeps the values already entered and shows field-level
errors (NFR-08), and the layout works down to a 360 px phone screen (NFR-11).

## 5. How the code is organised

```
CodeLib/
  app.py            web layer: routes, sessions, form parsing, one connection per request
  services.py       business rules: accounts, snippets, ratings, comments, reports, moderation
  db.py             data-access layer: SQLite connection, schema creation, seeding
  security.py       password hashing and random tokens
  seed.py           the sample users, snippets, ratings, comments and reports
  schema.sql        the relational schema (11 tables, indexes, constraints)
  views.py          HTML templates rendered as plain strings
  static/style.css  the whole design system, responsive
  static/app.js     copy-to-clipboard on the code block
  screenshots/      pictures of the running system
```

That split is the presentation / business-logic / data-access separation asked
for in NFR-10.

## 6. Database schema

Eleven tables: `users`, `sessions`, `categories`, `tags`, `snippets`,
`snippet_tags`, `ratings`, `comments`, `reports`, `moderation_log`,
`email_outbox`. They match the data stores in the level-0 data flow diagram
(D1 users, D2 snippets, D3 categories and tags, D4 ratings, D5 comments,
D6 reports) and the classes in the class diagram. `schema.sql` is plain SQL and
reads as documentation on its own.

## 7. Honest limitations

These are deliberate, and worth saying out loud at the discussion rather than
being caught by them:

- **Email is simulated.** The SRS names an external email provider. A prototype
  that must run offline cannot send real mail, so every message (verification,
  password reset, removal notice) is stored in the `email_outbox` table and can be
  read in the administrator's "Email outbox" tab.
- **SQLite instead of MySQL.** The course asks for a relational database and an
  SQL schema; SQLite is relational and needs no server, which is what makes
  "unzip and run one command" possible. The schema is ordinary SQL and maps to
  MySQL with small type changes (`INTEGER PRIMARY KEY AUTOINCREMENT` becomes
  `AUTO_INCREMENT`).
- **PBKDF2 instead of bcrypt.** bcrypt is a third-party package; PBKDF2-SHA256
  with 120,000 iterations and a random salt is the standard-library equivalent
  and is what NFR-04 is protecting against.
- **HTTP on localhost, not HTTPS.** TLS belongs to deployment, not to the
  prototype.
- **Out of scope, exactly as the SRS says:** compiling or running uploaded code,
  payments, native mobile apps, real-time collaborative editing.

## 8. If something goes wrong

- `python: command not found` - use `py app.py` (Windows) or `python3 app.py`.
- Port already in use - the server tries the next port automatically and prints
  the address it chose; read the line that starts with "CodeLib is running at".
- The page looks unstyled - `static/` must stay next to `app.py`; unzip the whole
  folder, not just the Python files.
- Start over - delete `codelib.db` and run again.
