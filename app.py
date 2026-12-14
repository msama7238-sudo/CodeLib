#!/usr/bin/env python3
"""CodeLib - Online Code Library System (prototype).

Standard library only: http.server for the web layer, sqlite3 for storage.
Run with:  python app.py
"""

import http.cookies
import http.server
import mimetypes
import os
import re
import sys
import threading
import traceback
import urllib.parse
import webbrowser

import db
import services
import views

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
SESSION_COOKIE = "codelib_sid"
FLASH_COOKIE = "codelib_flash"

ROUTES = []


def route(method, pattern):
    def register(fn):
        ROUTES.append((method, re.compile("^" + pattern + "$"), fn.__name__))
        return fn
    return register


class App(http.server.BaseHTTPRequestHandler):
    server_version = "CodeLib/1.0"
    protocol_version = "HTTP/1.1"

    # ------------------------------------------------------------------ plumbing

    def log_message(self, fmt, *args):
        if os.environ.get("CODELIB_QUIET"):
            return
        sys.stderr.write("  %s  %s\n" % (self.address_string(), fmt % args))

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def dispatch(self, method):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        self.query = {k: v[0] for k, v in urllib.parse.parse_qs(parsed.query).items()}
        self.form = self.read_form() if method == "POST" else {}
        self.extra_cookies = []
        self.sid = None
        self.user = None
        self.notice = None
        self.conn = db.connect()
        self.failed = False
        try:
            if path.startswith("/static/"):
                return self.serve_static(path)
            self.load_session()
            self.read_flash()
            for wanted, regex, name in ROUTES:
                if wanted != method:
                    continue
                match = regex.match(path)
                if match:
                    return getattr(self, name)(**match.groupdict())
            return self.send_page(views.error_page(404, "Page not found", self.user), 404)
        except BrokenPipeError:
            return
        except Exception:
            self.failed = True
            traceback.print_exc()
            try:
                self.send_page(views.error_page(500, "Something went wrong", self.user), 500)
            except Exception:
                pass
        finally:
            try:
                self.conn.rollback() if self.failed else self.conn.commit()
            except Exception:
                pass
            self.conn.close()

    def read_form(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length else b""
        ctype = self.headers.get("Content-Type", "")
        if "application/x-www-form-urlencoded" in ctype:
            parsed = urllib.parse.parse_qs(raw.decode("utf-8", "replace"), keep_blank_values=True)
            return {k: v[0] for k, v in parsed.items()}
        return {}

    def cookie_jar(self):
        raw = self.headers.get("Cookie")
        if not raw:
            return {}
        jar = http.cookies.SimpleCookie()
        try:
            jar.load(raw)
        except http.cookies.CookieError:
            return {}
        return {key: morsel.value for key, morsel in jar.items()}

    def load_session(self):
        self.sid = self.cookie_jar().get(SESSION_COOKIE)
        if self.sid:
            self.user = services.session_user(self.conn, self.sid)

    def read_flash(self):
        jar = self.cookie_jar()
        if FLASH_COOKIE in jar:
            self.notice = urllib.parse.unquote(jar[FLASH_COOKIE])
            self.set_cookie(FLASH_COOKIE, "", max_age=0)

    def set_cookie(self, name, value, max_age=None, http_only=True):
        parts = ["{}={}".format(name, value), "Path=/", "SameSite=Lax"]
        if http_only:
            parts.append("HttpOnly")
        if max_age is not None:
            parts.append("Max-Age={}".format(max_age))
        self.extra_cookies.append("; ".join(parts))

    def send_page(self, body, status=200):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for cookie in self.extra_cookies:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, location, notice=None):
        if notice:
            self.set_cookie(FLASH_COOKIE, urllib.parse.quote(notice), max_age=60)
        self.send_response(303)
        self.send_header("Location", location)
        for cookie in self.extra_cookies:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def serve_static(self, path):
        rel = urllib.parse.unquote(path[len("/static/"):])
        full = os.path.normpath(os.path.join(STATIC_DIR, rel))
        if not full.startswith(STATIC_DIR + os.sep) or not os.path.isfile(full):
            return self.send_page(views.error_page(404, "File not found", self.user), 404)
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        with open(full, "rb") as fh:
            data = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "max-age=300")
        for cookie in self.extra_cookies:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(data)

    def require_user(self):
        if not self.user:
            self.redirect("/login", "Log in to continue.")
            return False
        return True

    def require_admin(self):
        if not self.user:
            self.redirect("/login", "Log in as an administrator to open that page.")
            return False
        if self.user["role"] != "admin":
            self.send_page(views.error_page(403, "Administrators only", self.user), 403)
            return False
        return True

    # ------------------------------------------------------------------ browse

    @route("GET", r"/")
    def home(self):
        snippets = services.browse(
            self.conn, self.user, q=self.query.get("q", ""), language=self.query.get("language", ""),
            category=self.query.get("category", ""), tag=self.query.get("tag", ""),
            sort=self.query.get("sort", "recent"))
        self.send_page(views.home(
            self.user, snippets, services.category_list(self.conn), services.tag_list(self.conn),
            services.stats(self.conn), q=self.query.get("q", ""), language=self.query.get("language", ""),
            category=self.query.get("category", ""), tag=self.query.get("tag", ""),
            sort=self.query.get("sort", "recent")), )

    @route("GET", r"/snippets/(?P<snippet_id>\d+)")
    def show_snippet(self, snippet_id):
        snippet = services.get_snippet(self.conn, int(snippet_id), self.user)
        if not snippet or not services.can_view(snippet, self.user):
            return self.send_page(views.error_page(404, "Snippet not found", self.user), 404)
        services.add_view(self.conn, snippet["id"])
        snippet = services.get_snippet(self.conn, int(snippet_id), self.user)
        author = services.find_user(self.conn, snippet["author_id"])
        snippet["author_bio"] = author["bio"] if author else ""
        mine = services.user_rating(self.conn, snippet["id"], self.user["id"] if self.user else None)
        self.send_page(views.snippet_detail(snippet, self.user, mine, notice=self.notice))

    # ------------------------------------------------------------------ snippet forms

    @route("GET", r"/snippets/new")
    def new_snippet_form(self):
        if not self.require_user():
            return
        self.send_page(views.snippet_form(self.user, {}, {}, services.category_list(self.conn)))

    @route("POST", r"/snippets/new")
    def create_snippet(self):
        if not self.require_user():
            return
        values = dict(self.form)
        snippet_id, errors = services.create_snippet(self.conn, self.user["id"], values)
        if errors:
            return self.send_page(views.snippet_form(self.user, values, errors,
                                                     services.category_list(self.conn)), 400)
        self.redirect("/snippets/{}".format(snippet_id), "Snippet published.")

    @route("GET", r"/snippets/(?P<snippet_id>\d+)/edit")
    def edit_snippet_form(self, snippet_id):
        if not self.require_user():
            return
        snippet = services.get_snippet(self.conn, int(snippet_id), self.user)
        if not snippet:
            return self.send_page(views.error_page(404, "Snippet not found", self.user), 404)
        if snippet["author_id"] != self.user["id"] and self.user["role"] != "admin":
            return self.send_page(views.error_page(403, "You can only edit your own snippets", self.user), 403)
        values = {"title": snippet["title"], "description": snippet["description"], "code": snippet["code"],
                  "language": snippet["language"], "category_id": snippet["category_id"] or "",
                  "tags": ", ".join(snippet["tags"]), "visibility": snippet["visibility"]}
        self.send_page(views.snippet_form(self.user, values, {}, services.category_list(self.conn),
                                          mode="edit", snippet=snippet))

    @route("POST", r"/snippets/(?P<snippet_id>\d+)/edit")
    def update_snippet(self, snippet_id):
        if not self.require_user():
            return
        snippet = services.get_snippet(self.conn, int(snippet_id), self.user)
        if not snippet:
            return self.send_page(views.error_page(404, "Snippet not found", self.user), 404)
        if snippet["author_id"] != self.user["id"] and self.user["role"] != "admin":
            return self.send_page(views.error_page(403, "You can only edit your own snippets", self.user), 403)
        values = dict(self.form)
        errors = services.update_snippet(self.conn, snippet["id"], self.user, values)
        if errors:
            return self.send_page(views.snippet_form(self.user, values, errors,
                                                     services.category_list(self.conn),
                                                     mode="edit", snippet=snippet), 400)
        self.redirect("/snippets/{}".format(snippet_id), "Changes saved.")

    @route("POST", r"/snippets/(?P<snippet_id>\d+)/delete")
    def delete_snippet(self, snippet_id):
        if not self.require_user():
            return
        ok = services.delete_snippet(self.conn, int(snippet_id), self.user)
        self.redirect("/dashboard", "Snippet deleted." if ok else "That snippet could not be deleted.")

    @route("POST", r"/snippets/(?P<snippet_id>\d+)/rate")
    def rate_snippet(self, snippet_id):
        if not self.require_user():
            return
        problem = services.rate(self.conn, int(snippet_id), self.user["id"], self.form.get("score"))
        self.redirect("/snippets/{}".format(snippet_id), problem or "Thanks, your rating was saved.")

    # ------------------------------------------------------------------ comments

    @route("POST", r"/snippets/(?P<snippet_id>\d+)/comments")
    def add_comment(self, snippet_id):
        if not self.require_user():
            return
        comment_id, problem = services.add_comment(self.conn, int(snippet_id), self.user["id"],
                                                   self.form.get("body"))
        self.redirect("/snippets/{}#comments".format(snippet_id), problem or "Comment posted.")

    @route("POST", r"/comments/(?P<comment_id>\d+)/edit")
    def edit_comment(self, comment_id):
        if not self.require_user():
            return
        row = self.conn.execute("SELECT snippet_id FROM comments WHERE id = ?", (int(comment_id),)).fetchone()
        problem = services.edit_comment(self.conn, int(comment_id), self.user, self.form.get("body"))
        target = "/snippets/{}".format(row["snippet_id"]) if row else "/"
        self.redirect(target, problem or "Comment updated.")

    @route("POST", r"/comments/(?P<comment_id>\d+)/delete")
    def delete_comment(self, comment_id):
        if not self.require_user():
            return
        row = self.conn.execute("SELECT snippet_id FROM comments WHERE id = ?", (int(comment_id),)).fetchone()
        ok = services.delete_comment(self.conn, int(comment_id), self.user)
        target = "/snippets/{}".format(row["snippet_id"]) if row else "/"
        self.redirect(target, "Comment deleted." if ok else "That comment could not be deleted.")

    # ------------------------------------------------------------------ reporting

    @route("GET", r"/report")
    def report_form(self):
        if not self.require_user():
            return
        target_type = self.query.get("type", "snippet")
        try:
            target_id = int(self.query.get("id", "0"))
        except ValueError:
            target_id = 0
        label = self.target_label(target_type, target_id)
        if not label:
            return self.send_page(views.error_page(404, "Nothing to report", self.user), 404)
        self.send_page(views.report_form(self.user, target_type, target_id, label, {}, {}))

    def target_label(self, target_type, target_id):
        if target_type == "snippet":
            row = self.conn.execute("SELECT title FROM snippets WHERE id = ?", (target_id,)).fetchone()
            return row["title"] if row else None
        if target_type == "comment":
            row = self.conn.execute("SELECT body FROM comments WHERE id = ?", (target_id,)).fetchone()
            return (row["body"][:70] + "...") if row else None
        return None

    @route("POST", r"/report")
    def submit_report(self):
        if not self.require_user():
            return
        target_type = self.form.get("type", "snippet")
        try:
            target_id = int(self.form.get("id", "0"))
        except ValueError:
            target_id = 0
        problem = services.report(self.conn, self.user["id"], target_type, target_id,
                                  self.form.get("reason"), self.form.get("details"))
        label = self.target_label(target_type, target_id) or "the item"
        if problem:
            return self.send_page(views.report_form(self.user, target_type, target_id, label,
                                                    self.form, {"form": problem}), 400)
        if target_type == "snippet":
            back = "/snippets/{}".format(target_id)
        else:
            row = self.conn.execute("SELECT snippet_id FROM comments WHERE id = ?", (target_id,)).fetchone()
            back = "/snippets/{}".format(row["snippet_id"]) if row else "/"
        self.redirect(back, "Report sent. An administrator will review it.")

    # ------------------------------------------------------------------ accounts

    @route("GET", r"/login")
    def login_page(self):
        if self.user:
            return self.redirect("/dashboard")
        self.send_page(views.login({}, {}, notice=self.notice, verified=self.query.get("verified") == "1"))

    @route("POST", r"/login")
    def login_submit(self):
        email = self.form.get("email", "")
        password = self.form.get("password", "")
        user, problem = services.authenticate(self.conn, email, password)
        if problem == "unverified":
            return self.send_page(views.verify_pending(user["verify_token"] or "", user["email"]))
        if problem:
            messages = {"missing": "Enter your email and password.",
                        "invalid": "That email and password do not match an account.",
                        "blocked": "This account is blocked. Contact the administrator."}
            return self.send_page(views.login({"email": email}, {"form": messages.get(problem, "Could not log you in.")}), 401)
        services.end_session(self.conn, self.sid)
        sid = services.create_session(self.conn, user["id"])
        self.set_cookie(SESSION_COOKIE, sid)
        self.redirect("/dashboard", "Welcome back, {}.".format(user["username"]))

    @route("GET", r"/register")
    def register_page(self):
        if self.user:
            return self.redirect("/dashboard")
        self.send_page(views.register({}, {}))

    @route("POST", r"/register")
    def register_submit(self):
        values = dict(self.form)
        user_id, token, errors = services.register(
            self.conn, values.get("username", ""), values.get("email", ""),
            values.get("password", ""), values.get("confirm", ""))
        if errors:
            return self.send_page(views.register(values, errors), 400)
        self.send_page(views.verify_pending(token, values.get("email", "")))

    @route("GET", r"/verify")
    def verify(self):
        token = self.query.get("token", "")
        user = services.verify_email(self.conn, token)
        if user:
            return self.redirect("/login?verified=1", None)
        self.send_page(views.message_page("Verify email", "That link is not valid",
                                          "The verification link is wrong or has already been used.",
                                          "/login", "Go to login", tone="err"), 400)

    @route("GET", r"/forgot")
    def forgot_page(self):
        self.send_page(views.forgot({}, {}))

    @route("POST", r"/forgot")
    def forgot_submit(self):
        email = self.form.get("email", "")
        token = services.request_reset(self.conn, email)
        link = "/reset?token={}".format(token) if token else None
        values = {"email": email}
        if not token:
            return self.send_page(views.forgot(values, {"form": "No account uses that email address."}), 400)
        self.send_page(views.forgot(values, {}, demo_link=link))

    @route("GET", r"/reset")
    def reset_page(self):
        token = self.query.get("token", "")
        if not services.user_by_reset_token(self.conn, token):
            return self.send_page(views.message_page("Reset password", "That link has expired",
                                                     "Request a new password reset link.",
                                                     "/forgot", "Request a new link", tone="err"), 400)
        self.send_page(views.reset_form(token, {}))

    @route("POST", r"/reset")
    def reset_submit(self):
        token = self.query.get("token", "")
        user, errors = services.reset_password(self.conn, token, self.form.get("password", ""),
                                               self.form.get("confirm", ""))
        if errors:
            return self.send_page(views.reset_form(token, errors), 400)
        self.redirect("/login", "Password updated. Log in with your new password.")

    @route("GET", r"/logout")
    def logout(self):
        services.end_session(self.conn, self.sid)
        self.set_cookie(SESSION_COOKIE, "", max_age=0)
        self.redirect("/", "You are logged out.")

    @route("GET", r"/profile")
    def profile_page(self):
        if not self.require_user():
            return
        values = {"username": self.user["username"], "email": self.user["email"], "bio": self.user["bio"]}
        count = len(services.my_snippets(self.conn, self.user["id"]))
        self.send_page(views.profile(self.user, values, {}, count))

    @route("POST", r"/profile")
    def profile_submit(self):
        if not self.require_user():
            return
        values = dict(self.form)
        errors = services.update_profile(self.conn, self.user["id"], values.get("username", ""),
                                         values.get("email", ""), values.get("bio", ""),
                                         values.get("current_password", ""), values.get("new_password", ""),
                                         values.get("confirm", ""))
        count = len(services.my_snippets(self.conn, self.user["id"]))
        if errors:
            return self.send_page(views.profile(self.user, values, errors, count), 400)
        self.redirect("/profile", "Profile saved.")

    @route("GET", r"/dashboard")
    def dashboard(self):
        if not self.require_user():
            return
        snippets = services.my_snippets(self.conn, self.user["id"])
        self.send_page(views.dashboard(self.user, snippets, services.stats(self.conn)))

    # ------------------------------------------------------------------ admin

    @route("GET", r"/admin")
    def admin_reports(self):
        if not self.require_admin():
            return
        self.send_page(views.admin_reports(
            self.user, services.report_rows(self.conn, "pending"),
            services.report_rows(self.conn, "resolved") + services.report_rows(self.conn, "dismissed"),
            services.stats(self.conn)))

    @route("POST", r"/admin/reports/(?P<report_id>\d+)/resolve")
    def resolve_report(self, report_id):
        if not self.require_admin():
            return
        problem = services.resolve_report(self.conn, int(report_id), self.user, self.form.get("action", ""))
        self.redirect("/admin", problem or "Decision recorded.")

    @route("GET", r"/admin/users")
    def admin_users(self):
        if not self.require_admin():
            return
        self.send_page(views.admin_users(self.user, services.user_rows(self.conn), services.stats(self.conn)))

    @route("POST", r"/admin/users/(?P<user_id>\d+)/block")
    def block_user(self, user_id):
        if not self.require_admin():
            return
        problem = services.set_blocked(self.conn, int(user_id), True, self.user)
        self.redirect("/admin/users", problem or "Account blocked.")

    @route("POST", r"/admin/users/(?P<user_id>\d+)/unblock")
    def unblock_user(self, user_id):
        if not self.require_admin():
            return
        problem = services.set_blocked(self.conn, int(user_id), False, self.user)
        self.redirect("/admin/users", problem or "Account unblocked.")

    @route("GET", r"/admin/categories")
    def admin_categories(self):
        if not self.require_admin():
            return
        self.send_page(views.admin_categories(self.user, services.category_list(self.conn),
                                              services.tag_list(self.conn, limit=200),
                                              services.stats(self.conn)))

    @route("POST", r"/admin/categories/add")
    def add_category(self):
        if not self.require_admin():
            return
        problem = services.add_category(self.conn, self.form.get("name", ""), self.form.get("description", ""))
        self.redirect("/admin/categories", problem or "Category added.")

    @route("POST", r"/admin/categories/(?P<category_id>\d+)/rename")
    def rename_category(self, category_id):
        if not self.require_admin():
            return
        problem = services.rename_category(self.conn, int(category_id), self.form.get("name", ""))
        self.redirect("/admin/categories", problem or "Category renamed.")

    @route("POST", r"/admin/categories/(?P<category_id>\d+)/delete")
    def delete_category(self, category_id):
        if not self.require_admin():
            return
        problem = services.delete_category(self.conn, int(category_id), self.user)
        self.redirect("/admin/categories", problem or "Category deleted. Its snippets are now uncategorised.")

    @route("POST", r"/admin/tags/(?P<tag_id>\d+)/delete")
    def delete_tag(self, tag_id):
        if not self.require_admin():
            return
        problem = services.delete_tag(self.conn, int(tag_id), self.user)
        self.redirect("/admin/categories", problem or "Tag deleted.")

    @route("GET", r"/admin/activity")
    def admin_activity(self):
        if not self.require_admin():
            return
        self.send_page(views.admin_activity(self.user, services.activity(self.conn), services.stats(self.conn)))

    @route("GET", r"/admin/outbox")
    def admin_outbox(self):
        if not self.require_admin():
            return
        self.send_page(views.admin_outbox(self.user, services.outbox(self.conn), services.stats(self.conn)))

    @route("GET", r"/favicon.ico")
    def favicon(self):
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()


def main():
    db.init_db()
    port = int(os.environ.get("PORT", "8000"))
    httpd = None
    for candidate in range(port, port + 20):
        try:
            httpd = http.server.ThreadingHTTPServer(("127.0.0.1", candidate), App)
            port = candidate
            break
        except OSError:
            continue
    if httpd is None:
        print("Could not find a free port between {} and {}.".format(port, port + 19))
        sys.exit(1)
    httpd.daemon_threads = True
    url = "http://localhost:{}".format(port)
    print("")
    print("  CodeLib is running at  {}".format(url))
    print("  Administrator: admin@codelib.dev / Admin12345")
    print("  Developer:     samaa@codelib.dev / Samaa12345")
    print("  Press Ctrl+C to stop the server.")
    print("")
    if "--no-browser" not in sys.argv and not os.environ.get("CODELIB_NO_BROWSER"):
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")


if __name__ == "__main__":
    main()
