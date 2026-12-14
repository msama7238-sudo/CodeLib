# CodeLib - demo script for the discussion

About four minutes. Every line is what you say; the bold part is what you click.

Before you start: open the terminal in the CodeLib folder, run `python app.py`,
let the browser open, and make sure you are logged out (top right says "Log in").

---

## 1. The problem (20 seconds, no clicking)

> "Students write the same code over and over, and the good answers get lost in
> group chats. CodeLib is a searchable library where developers publish reusable
> snippets, and where ratings and comments tell you which one is actually worth
> using. It is the system in my SRS: a browser front end, an application layer and
> a relational database."

## 2. Browse as a visitor (30 seconds)

**Scroll the home page slowly, then type `sql` in the search box and press Search.**

> "A visitor can search by keyword, or filter by language, category or tag,
> without an account. Search covers the title, the description, the code itself
> and the tags, and the results are ranked by relevance."

**Click a tag on the left of a card, for example `#python`.**

> "Tags are the third way in. This is process 3, search and browse, from the DFD."

## 3. Log in and upload (70 seconds)

**Click Log in, use `samaa@codelib.dev` / `Samaa12345`.**

> "Logging in starts a session that expires after thirty minutes of inactivity."

**Click Upload. Press Publish with everything empty first.**

> "The server validates before it saves: each missing field gets its own message
> and my input is kept, which is FR-08."

**Fill it in: title "Reverse a string in Python", language Python, category
Utilities, tags `python, strings`, and paste:**

```python
def reverse(text):
    return text[::-1]
```

**Press Publish snippet.**

> "This is the sequence in my sequence diagram: the form sends the request, the
> controller checks the session and validates, the repository writes the snippet
> and its tags, and the page confirms. It is also process 2 in the level-1 DFD."

## 4. Rate and comment (40 seconds)

**On the new snippet page, click the fifth star.**

> "One rating per developer per snippet, and the average is recomputed
> immediately."

**Type a comment: "Shorter than a loop, and faster." - Post comment.**

> "Comments are listed oldest first, and I can edit or delete my own."

**Click Report, choose Spam, send it, and go back.**

> "Any developer can report a snippet or a comment. It goes into the moderation
> queue, not straight off the site."

## 5. Moderate as the administrator (60 seconds)

**Log out, log in as `admin@codelib.dev` / `Admin12345`, open Admin.**

> "The administrator sees the queue with the reported item, the reason and who
> reported it. The decision is one click: remove the content, or dismiss the
> report."

**Press Remove content on one report.**

> "The snippet disappears from the public library at once, the decision is
> recorded, and the author gets a notice. Here is the activity log, and here is
> the outbox with the email that was generated."

**Click the Users tab.**

> "Blocking an account stops that user from logging in. Unblocking restores it."

**Click Categories & tags, rename a category.**

> "Renaming keeps every snippet attached to the category, because the link is by
> id, not by name. Deleting a category moves its snippets to Uncategorised rather
> than deleting them."

## 6. Close (20 seconds)

> "So the prototype covers the flows the SRS requires: registration, upload,
> search, rating, commenting and moderation, with the SQL schema included. The
> code is split into presentation, business logic and data access, and the
> database tables match the data stores and the classes in my diagrams."

---

## If time is short (90 seconds)

Home page and one search, log in, upload one snippet, rate it, then switch to the
admin queue and remove one report. Skip the register, profile and category parts.

## Questions they may ask

**"Where is the database?"** - A SQLite file, `codelib.db`, created on first run
from `schema.sql`. Eleven tables, the same stores as the DFD.

**"Why SQLite and not MySQL?"** - The SRS asks for a relational database and an SQL
schema. SQLite needs no server, so the project runs with one command and no
installation. The schema is plain SQL and ports to MySQL with small type changes.

**"Is the email real?"** - No. The SRS names an external email provider. To keep
the prototype runnable offline, every message is written to an outbox table the
administrator can open, and the same call site would hand it to an SMTP server.

**"Are passwords safe?"** - Salted PBKDF2-SHA256 with 120,000 iterations, never
plain text. bcrypt is the production choice but it is a third-party package.

**"What is not implemented?"** - Exactly what the SRS puts out of scope: running
uploaded code, payments, a native mobile app, real-time collaboration.

**"How does this match your diagrams?"** - The five DFD processes are the five
areas of the app (accounts, snippets, search, feedback, moderation); the class
diagram is the schema; the sequence and collaboration diagrams are the upload
flow you just saw.
