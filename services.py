"""Business-logic layer: accounts, snippets, feedback and moderation.

Every function takes an open SQLite connection as its first argument so the
presentation layer owns the request and this module stays free of HTTP.
"""

from datetime import datetime, timedelta

from db import now
from security import hash_password, new_session_id, new_token, verify_password

LANGUAGES = ["Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "SQL",
             "HTML", "CSS", "PHP", "Ruby", "Go", "Rust", "Bash", "Other"]

REPORT_REASONS = ["Spam", "Offensive content", "Broken or wrong code",
                  "Duplicate", "Copyright violation", "Other"]

SESSION_MINUTES = 30

SNIPPET_SELECT = """
SELECT s.*, u.username AS author_name, u.status AS author_status,
       c.name AS category_name,
       (SELECT ROUND(AVG(r.score), 1) FROM ratings r WHERE r.snippet_id = s.id) AS avg_rating,
       (SELECT COUNT(*) FROM ratings r WHERE r.snippet_id = s.id) AS rating_count,
       (SELECT COUNT(*) FROM comments cm WHERE cm.snippet_id = s.id AND cm.status = 'visible') AS comment_count,
       (SELECT GROUP_CONCAT(t.name, ',') FROM snippet_tags st JOIN tags t ON t.id = st.tag_id
        WHERE st.snippet_id = s.id) AS tag_text
FROM snippets s
JOIN users u ON u.id = s.author_id
LEFT JOIN categories c ON c.id = s.category_id
"""


# --------------------------------------------------------------------------- accounts

def parse_dt(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return datetime.now()


def find_user(conn, user_id):
    return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def user_by_email(conn, email):
    return conn.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (email.strip(),)).fetchone()


def register(conn, username, email, password, confirm):
    errors = {}
    username = (username or "").strip()
    email = (email or "").strip()
    if len(username) < 3:
        errors["username"] = "Username must be at least 3 characters."
    elif conn.execute("SELECT 1 FROM users WHERE LOWER(username) = LOWER(?)", (username,)).fetchone():
        errors["username"] = "That username is already taken."
    if "@" not in email or "." not in email.split("@")[-1]:
        errors["email"] = "Enter a valid email address."
    elif user_by_email(conn, email):
        errors["email"] = "An account with that email already exists."
    if len(password or "") < 8:
        errors["password"] = "Password must be at least 8 characters."
    elif password != confirm:
        errors["confirm"] = "The two passwords do not match."
    if errors:
        return None, None, errors

    token = new_token()
    cur = conn.execute(
        """INSERT INTO users (username, email, password_hash, role, status,
                              email_verified, verify_token, bio, created_at)
           VALUES (?, ?, ?, 'developer', 'active', 0, ?, '', ?)""",
        (username, email, hash_password(password), token, now()),
    )
    record_email(conn, email, "Verify your CodeLib account",
                 "Welcome to CodeLib. Open this link to verify your email:\n"
                 "http://localhost:8000/verify?token={}".format(token))
    return cur.lastrowid, token, {}


def verify_email(conn, token):
    if not token:
        return None
    row = conn.execute("SELECT * FROM users WHERE verify_token = ?", (token,)).fetchone()
    if not row:
        return None
    conn.execute("UPDATE users SET email_verified = 1, verify_token = NULL WHERE id = ?", (row["id"],))
    return find_user(conn, row["id"])


def authenticate(conn, email, password):
    """Return (user_row, error_code)."""
    if not email or not password:
        return None, "missing"
    user = user_by_email(conn, email)
    if not user or not verify_password(password, user["password_hash"]):
        return None, "invalid"
    if user["status"] == "blocked":
        return None, "blocked"
    if not user["email_verified"]:
        return user, "unverified"
    return user, None


def create_session(conn, user_id):
    sid = new_session_id()
    stamp = now()
    conn.execute("INSERT INTO sessions (sid, user_id, created_at, last_seen) VALUES (?, ?, ?, ?)",
                 (sid, user_id, stamp, stamp))
    return sid


def session_user(conn, sid):
    if not sid:
        return None
    row = conn.execute("SELECT * FROM sessions WHERE sid = ?", (sid,)).fetchone()
    if not row:
        return None
    last_seen = parse_dt(row["last_seen"])
    if datetime.now() - last_seen > timedelta(minutes=SESSION_MINUTES):
        conn.execute("DELETE FROM sessions WHERE sid = ?", (sid,))
        return None
    user = find_user(conn, row["user_id"])
    if not user or user["status"] == "blocked":
        conn.execute("DELETE FROM sessions WHERE sid = ?", (sid,))
        return None
    conn.execute("UPDATE sessions SET last_seen = ? WHERE sid = ?", (now(), sid))
    return user


def end_session(conn, sid):
    if sid:
        conn.execute("DELETE FROM sessions WHERE sid = ?", (sid,))


def request_reset(conn, email):
    user = user_by_email(conn, email)
    if not user:
        return None
    token = new_token()
    expires = (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE users SET reset_token = ?, reset_expires = ? WHERE id = ?",
                 (token, expires, user["id"]))
    record_email(conn, user["email"], "Reset your CodeLib password",
                 "Open this link within one hour to choose a new password:\n"
                 "http://localhost:8000/reset?token={}".format(token))
    return token


def user_by_reset_token(conn, token):
    if not token:
        return None
    row = conn.execute("SELECT * FROM users WHERE reset_token = ?", (token,)).fetchone()
    if not row or not row["reset_expires"]:
        return None
    if datetime.now() > parse_dt(row["reset_expires"]):
        return None
    return row


def reset_password(conn, token, password, confirm):
    errors = {}
    user = user_by_reset_token(conn, token)
    if not user:
        return None, {"token": "This reset link is invalid or has expired."}
    if len(password or "") < 8:
        errors["password"] = "Password must be at least 8 characters."
    elif password != confirm:
        errors["confirm"] = "The two passwords do not match."
    if errors:
        return None, errors
    conn.execute("UPDATE users SET password_hash = ?, reset_token = NULL, reset_expires = NULL WHERE id = ?",
                 (hash_password(password), user["id"]))
    return user, {}


def update_profile(conn, user_id, username, email, bio, current_password, new_password, confirm):
    errors = {}
    user = find_user(conn, user_id)
    username = (username or "").strip()
    email = (email or "").strip()
    if len(username) < 3:
        errors["username"] = "Username must be at least 3 characters."
    elif conn.execute("SELECT 1 FROM users WHERE LOWER(username) = LOWER(?) AND id <> ?",
                      (username, user_id)).fetchone():
        errors["username"] = "That username is already taken."
    if "@" not in email or "." not in email.split("@")[-1]:
        errors["email"] = "Enter a valid email address."
    elif conn.execute("SELECT 1 FROM users WHERE LOWER(email) = LOWER(?) AND id <> ?",
                      (email, user_id)).fetchone():
        errors["email"] = "Another account already uses that email."

    change_password = bool(new_password)
    if change_password:
        if not verify_password(current_password or "", user["password_hash"]):
            errors["current_password"] = "Your current password is not correct."
        elif len(new_password) < 8:
            errors["new_password"] = "New password must be at least 8 characters."
        elif new_password != confirm:
            errors["confirm"] = "The two passwords do not match."
    if errors:
        return errors
    conn.execute("UPDATE users SET username = ?, email = ?, bio = ? WHERE id = ?",
                 (username, email, (bio or "").strip(), user_id))
    if change_password:
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?",
                     (hash_password(new_password), user_id))
    return {}


# --------------------------------------------------------------------------- snippets

def category_list(conn):
    return conn.execute(
        """SELECT c.*, (SELECT COUNT(*) FROM snippets s
                        WHERE s.category_id = c.id AND s.status = 'visible' AND s.visibility = 'public') AS snippet_count
           FROM categories c ORDER BY c.name""").fetchall()


def tag_list(conn, limit=40):
    return conn.execute(
        """SELECT t.*, COUNT(st.snippet_id) AS snippet_count
           FROM tags t LEFT JOIN snippet_tags st ON st.tag_id = t.id
           GROUP BY t.id HAVING snippet_count > 0
           ORDER BY snippet_count DESC, t.name LIMIT ?""", (limit,)).fetchall()


def _tags_for(conn, snippet_id):
    rows = conn.execute(
        """SELECT t.name FROM snippet_tags st JOIN tags t ON t.id = st.tag_id
           WHERE st.snippet_id = ? ORDER BY t.name""", (snippet_id,)).fetchall()
    return [r["name"] for r in rows]


def _score(row, terms):
    title = (row["title"] or "").lower()
    description = (row["description"] or "").lower()
    code = (row["code"] or "").lower()
    tags = (row["tag_text"] or "").lower()
    score = 0
    for term in terms:
        if term in title:
            score += 6
        if term in tags:
            score += 4
        if term in description:
            score += 3
        if term in code:
            score += 1
    return score


def browse(conn, viewer, q="", language="", category="", tag="", sort="recent"):
    viewer_id = viewer["id"] if viewer else -1
    is_admin = bool(viewer and viewer["role"] == "admin")
    sql = SNIPPET_SELECT + " WHERE (s.status = 'visible' OR ?) "
    params = [1 if is_admin else 0]
    sql += " AND (s.visibility = 'public' OR s.author_id = ?) "
    params.append(viewer_id)
    if language:
        sql += " AND s.language = ? "
        params.append(language)
    if category:
        sql += " AND s.category_id = ? "
        params.append(category)
    if tag:
        sql += " AND s.id IN (SELECT st.snippet_id FROM snippet_tags st JOIN tags t ON t.id = st.tag_id WHERE t.name = ?) "
        params.append(tag)
    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

    terms = [t for t in (q or "").lower().split() if t]
    if terms:
        scored = [(row, _score(row, terms)) for row in rows]
        rows = [row for row, score in scored if score > 0]
        if sort in ("recent", "rating"):
            rows.sort(key=lambda r: (_score(r, terms), r["avg_rating"] or 0), reverse=True)
    if sort == "rating":
        rows.sort(key=lambda r: (r["avg_rating"] or 0, r["rating_count"]), reverse=True)
    elif sort == "views":
        rows.sort(key=lambda r: r["views"], reverse=True)
    elif sort == "recent":
        rows.sort(key=lambda r: r["created_at"], reverse=True)
    for row in rows:
        row["tags"] = _tags_for(conn, row["id"])
    return rows


def get_snippet(conn, snippet_id, viewer=None):
    row = conn.execute(SNIPPET_SELECT + " WHERE s.id = ?", (snippet_id,)).fetchone()
    if not row:
        return None
    snippet = dict(row)
    snippet["tags"] = _tags_for(conn, snippet_id)
    snippet["comments"] = [dict(c) for c in conn.execute(
        """SELECT cm.*, u.username AS author_name FROM comments cm JOIN users u ON u.id = cm.author_id
           WHERE cm.snippet_id = ? AND (cm.status = 'visible' OR ?) ORDER BY cm.created_at, cm.id""",
        (snippet_id, 1 if viewer and viewer["role"] == "admin" else 0)).fetchall()]
    return snippet


def can_view(snippet, viewer):
    if not snippet:
        return False
    if snippet["status"] != "visible":
        return bool(viewer and (viewer["role"] == "admin" or viewer["id"] == snippet["author_id"]))
    if snippet["visibility"] == "private":
        return bool(viewer and viewer["id"] == snippet["author_id"])
    return True


def add_view(conn, snippet_id):
    conn.execute("UPDATE snippets SET views = views + 1 WHERE id = ?", (snippet_id,))


def user_rating(conn, snippet_id, user_id):
    if not user_id:
        return None
    row = conn.execute("SELECT score FROM ratings WHERE snippet_id = ? AND user_id = ?",
                       (snippet_id, user_id)).fetchone()
    return row["score"] if row else None


def _snippet_errors(conn, form):
    errors = {}
    if not (form.get("title") or "").strip():
        errors["title"] = "Title is required."
    elif len(form["title"].strip()) > 120:
        errors["title"] = "Keep the title under 120 characters."
    if not (form.get("code") or "").strip():
        errors["code"] = "The code itself is required."
    if form.get("language") not in LANGUAGES:
        errors["language"] = "Choose a supported language from the list."
    if form.get("visibility", "public") not in ("public", "private"):
        errors["visibility"] = "Visibility must be public or private."
    category = form.get("category_id")
    if category and not conn.execute("SELECT 1 FROM categories WHERE id = ?", (category,)).fetchone():
        errors["category_id"] = "That category no longer exists."
    return errors


def _store_tags(conn, snippet_id, raw):
    names = [n.strip().lower() for n in (raw or "").split(",") if n.strip()]
    seen = []
    for name in names:
        name = name[:24]
        if name and name not in seen:
            seen.append(name)
    conn.execute("DELETE FROM snippet_tags WHERE snippet_id = ?", (snippet_id,))
    for name in seen:
        row = conn.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()
        tag_id = row["id"] if row else conn.execute("INSERT INTO tags (name) VALUES (?)", (name,)).lastrowid
        conn.execute("INSERT OR IGNORE INTO snippet_tags (snippet_id, tag_id) VALUES (?, ?)",
                     (snippet_id, tag_id))


def create_snippet(conn, author_id, form):
    errors = _snippet_errors(conn, form)
    if errors:
        return None, errors
    stamp = now()
    cur = conn.execute(
        """INSERT INTO snippets (author_id, title, description, code, language, category_id,
                                 visibility, status, views, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, 'visible', 0, ?, ?)""",
        (author_id, form["title"].strip(), (form.get("description") or "").strip(),
         form["code"], form["language"], form.get("category_id") or None,
         form.get("visibility", "public"), stamp, stamp))
    _store_tags(conn, cur.lastrowid, form.get("tags", ""))
    return cur.lastrowid, {}


def update_snippet(conn, snippet_id, user, form):
    snippet = conn.execute("SELECT * FROM snippets WHERE id = ?", (snippet_id,)).fetchone()
    if not snippet:
        return {"form": "Snippet not found."}
    if snippet["author_id"] != user["id"] and user["role"] != "admin":
        return {"form": "You can only edit snippets you own."}
    errors = _snippet_errors(conn, form)
    if errors:
        return errors
    conn.execute(
        """UPDATE snippets SET title = ?, description = ?, code = ?, language = ?,
                               category_id = ?, visibility = ?, updated_at = ? WHERE id = ?""",
        (form["title"].strip(), (form.get("description") or "").strip(), form["code"],
         form["language"], form.get("category_id") or None, form.get("visibility", "public"),
         now(), snippet_id))
    _store_tags(conn, snippet_id, form.get("tags", ""))
    return {}


def delete_snippet(conn, snippet_id, user):
    snippet = conn.execute("SELECT * FROM snippets WHERE id = ?", (snippet_id,)).fetchone()
    if not snippet:
        return False
    if snippet["author_id"] != user["id"] and user["role"] != "admin":
        return False
    conn.execute("DELETE FROM snippets WHERE id = ?", (snippet_id,))
    return True


def rate(conn, snippet_id, user_id, score):
    try:
        score = int(score)
    except (TypeError, ValueError):
        return "Choose a rating from 1 to 5."
    if score < 1 or score > 5:
        return "Choose a rating from 1 to 5."
    conn.execute(
        """INSERT INTO ratings (snippet_id, user_id, score, created_at) VALUES (?, ?, ?, ?)
           ON CONFLICT(snippet_id, user_id) DO UPDATE SET score = excluded.score,
                                                          created_at = excluded.created_at""",
        (snippet_id, user_id, score, now()))
    return None


# --------------------------------------------------------------------------- comments

def add_comment(conn, snippet_id, user_id, body):
    body = (body or "").strip()
    if not body:
        return None, "Write something before posting."
    if len(body) > 2000:
        return None, "Keep comments under 2000 characters."
    stamp = now()
    cur = conn.execute(
        """INSERT INTO comments (snippet_id, author_id, body, status, created_at, updated_at)
           VALUES (?, ?, ?, 'visible', ?, ?)""", (snippet_id, user_id, body, stamp, stamp))
    return cur.lastrowid, None


def edit_comment(conn, comment_id, user, body):
    row = conn.execute("SELECT * FROM comments WHERE id = ?", (comment_id,)).fetchone()
    if not row:
        return "Comment not found."
    if row["author_id"] != user["id"] and user["role"] != "admin":
        return "You can only edit your own comments."
    body = (body or "").strip()
    if not body:
        return "The comment cannot be empty."
    conn.execute("UPDATE comments SET body = ?, updated_at = ? WHERE id = ?", (body, now(), comment_id))
    return None


def delete_comment(conn, comment_id, user):
    row = conn.execute("SELECT * FROM comments WHERE id = ?", (comment_id,)).fetchone()
    if not row:
        return False
    if row["author_id"] != user["id"] and user["role"] != "admin":
        return False
    conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
    return True


# --------------------------------------------------------------------------- reporting

def report(conn, reporter_id, target_type, target_id, reason, details):
    if target_type not in ("snippet", "comment"):
        return "Unknown content type."
    if reason not in REPORT_REASONS:
        return "Choose a reason from the list."
    table = "snippets" if target_type == "snippet" else "comments"
    if not conn.execute("SELECT 1 FROM {} WHERE id = ?".format(table), (target_id,)).fetchone():
        return "That content no longer exists."
    duplicate = conn.execute(
        """SELECT 1 FROM reports WHERE reporter_id = ? AND target_type = ? AND target_id = ?
           AND status = 'pending'""", (reporter_id, target_type, target_id)).fetchone()
    if duplicate:
        return "You already reported this item. The moderator is still reviewing it."
    conn.execute(
        """INSERT INTO reports (reporter_id, target_type, target_id, reason, details, status, created_at)
           VALUES (?, ?, ?, ?, ?, 'pending', ?)""",
        (reporter_id, target_type, target_id, reason, (details or "").strip()[:1000], now()))
    return None


def report_rows(conn, status):
    return conn.execute(
        """SELECT r.*, u.username AS reporter_name,
                  CASE WHEN r.target_type = 'snippet' THEN (SELECT s.title FROM snippets s WHERE s.id = r.target_id)
                       ELSE (SELECT substr(c.body, 1, 90) FROM comments c WHERE c.id = r.target_id) END AS target_label,
                  CASE WHEN r.target_type = 'snippet' THEN (SELECT s.status FROM snippets s WHERE s.id = r.target_id)
                       ELSE (SELECT c.status FROM comments c WHERE c.id = r.target_id) END AS target_status,
                  (SELECT username FROM users WHERE id = (SELECT author_id FROM snippets WHERE id = r.target_id AND r.target_type = 'snippet')) AS snippet_author
           FROM reports r JOIN users u ON u.id = r.reporter_id
           WHERE r.status = ? ORDER BY r.created_at DESC""", (status,)).fetchall()


def resolve_report(conn, report_id, admin, action):
    row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    if not row:
        return "Report not found."
    if action not in ("remove", "restore", "dismiss"):
        return "Unknown moderation action."
    table = "snippets" if row["target_type"] == "snippet" else "comments"
    target = conn.execute("SELECT * FROM {} WHERE id = ?".format(table), (row["target_id"],)).fetchone()
    if action == "dismiss":
        conn.execute("""UPDATE reports SET status = 'dismissed', resolved_at = ?, resolved_by = ?,
                        resolution = 'dismissed' WHERE id = ?""", (now(), admin["id"], report_id))
        log(conn, admin["id"], "dismiss report", row["target_type"], row["target_id"],
            "Report #{} dismissed".format(report_id))
        return None
    if not target:
        return "The reported item was deleted already."
    status = "removed" if action == "remove" else "visible"
    conn.execute("UPDATE {} SET status = ? WHERE id = ?".format(table), (status, row["target_id"]))
    conn.execute("""UPDATE reports SET status = 'resolved', resolved_at = ?, resolved_by = ?,
                    resolution = ? WHERE id = ?""", (now(), admin["id"], action, report_id))
    log(conn, admin["id"], "{} content".format(action), row["target_type"], row["target_id"],
        "Report #{}: {}".format(report_id, row["reason"]))
    if action == "remove" and row["target_type"] == "snippet" and target:
        author = conn.execute("SELECT email, username FROM users WHERE id = ?", (target["author_id"],)).fetchone()
        if author:
            record_email(conn, author["email"], "Your snippet was removed",
                         "Hello {},\n\nYour snippet \"{}\" was removed after a moderation review.\n"
                         "Reason reported: {}\n\n- CodeLib moderation".format(
                             author["username"], target["title"], row["reason"]))
    return None


def log(conn, admin_id, action, target_type, target_id, note=""):
    conn.execute("""INSERT INTO moderation_log (admin_id, action, target_type, target_id, note, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)""", (admin_id, action, target_type, target_id, note, now()))


def activity(conn, limit=100):
    return conn.execute(
        """SELECT m.*, u.username AS admin_name FROM moderation_log m JOIN users u ON u.id = m.admin_id
           ORDER BY m.created_at DESC, m.id DESC LIMIT ?""", (limit,)).fetchall()


# --------------------------------------------------------------------------- users & categories

def user_rows(conn):
    return conn.execute(
        """SELECT u.*, (SELECT COUNT(*) FROM snippets s WHERE s.author_id = u.id) AS snippet_count
           FROM users u ORDER BY u.role, u.username""").fetchall()


def set_blocked(conn, user_id, blocked, admin):
    user = find_user(conn, user_id)
    if not user:
        return "User not found."
    if user["id"] == admin["id"]:
        return "You cannot block your own account."
    status = "blocked" if blocked else "active"
    conn.execute("UPDATE users SET status = ? WHERE id = ?", (status, user_id))
    if blocked:
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
    log(conn, admin["id"], "block user" if blocked else "unblock user", "user", user_id, user["username"])
    return None


def add_category(conn, name, description):
    name = (name or "").strip()
    if not name:
        return "Category name is required."
    if conn.execute("SELECT 1 FROM categories WHERE LOWER(name) = LOWER(?)", (name,)).fetchone():
        return "That category already exists."
    conn.execute("INSERT INTO categories (name, description) VALUES (?, ?)",
                 (name, (description or "").strip()))
    return None


def rename_category(conn, category_id, name):
    name = (name or "").strip()
    if not name:
        return "Category name is required."
    if conn.execute("SELECT 1 FROM categories WHERE LOWER(name) = LOWER(?) AND id <> ?",
                    (name, category_id)).fetchone():
        return "Another category already uses that name."
    conn.execute("UPDATE categories SET name = ? WHERE id = ?", (name, category_id))
    return None


def delete_category(conn, category_id, admin):
    row = conn.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
    if not row:
        return "Category not found."
    conn.execute("UPDATE snippets SET category_id = NULL WHERE category_id = ?", (category_id,))
    conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    log(conn, admin["id"], "delete category", "category", category_id, row["name"])
    return None


def delete_tag(conn, tag_id, admin):
    row = conn.execute("SELECT * FROM tags WHERE id = ?", (tag_id,)).fetchone()
    if not row:
        return "Tag not found."
    conn.execute("DELETE FROM tags WHERE id = ?", (tag_id,))
    log(conn, admin["id"], "delete tag", "tag", tag_id, row["name"])
    return None


# --------------------------------------------------------------------------- mail & stats

def record_email(conn, to_address, subject, body):
    conn.execute("INSERT INTO email_outbox (to_address, subject, body, created_at) VALUES (?, ?, ?, ?)",
                 (to_address, subject, body, now()))


def outbox(conn, limit=25):
    return conn.execute("SELECT * FROM email_outbox ORDER BY id DESC LIMIT ?", (limit,)).fetchall()


def stats(conn):
    return {
        "users": conn.execute("SELECT COUNT(*) c FROM users").fetchone()["c"],
        "snippets": conn.execute("SELECT COUNT(*) c FROM snippets WHERE status = 'visible'").fetchone()["c"],
        "comments": conn.execute("SELECT COUNT(*) c FROM comments WHERE status = 'visible'").fetchone()["c"],
        "pending": conn.execute("SELECT COUNT(*) c FROM reports WHERE status = 'pending'").fetchone()["c"],
        "ratings": conn.execute("SELECT COUNT(*) c FROM ratings").fetchone()["c"],
    }


def my_snippets(conn, user_id):
    rows = conn.execute(
        SNIPPET_SELECT + " WHERE s.author_id = ? ORDER BY s.updated_at DESC", (user_id,)).fetchall()
    out = []
    for row in rows:
        item = dict(row)
        item["tags"] = _tags_for(conn, item["id"])
        out.append(item)
    return out
