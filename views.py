"""Presentation layer: HTML templates rendered as plain strings."""

import html

from services import LANGUAGES, REPORT_REASONS


def e(value):
    return html.escape("" if value is None else str(value))


def stars(avg, count=None, size=""):
    if avg is None:
        return '<span class="stars empty">No ratings yet</span>'
    filled = int(round(float(avg)))
    marks = "".join('<span class="on">&#9733;</span>' if i < filled else '<span class="off">&#9733;</span>'
                    for i in range(5))
    extra = ' <span class="muted">({} rating{})</span>'.format(count, "" if count == 1 else "s") if count else ""
    return '<span class="stars {}">{}</span><span class="rating-num">{}</span>{}'.format(
        size, marks, ("%.1f" % float(avg)), extra)


def badge(language):
    key = (language or "Other").lower().replace("#", "s").replace("+", "p").replace(" ", "-")
    return '<span class="badge lang-{}">{}</span>'.format(e(key), e(language))


def tag_chips(tags):
    return "".join('<a class="chip" href="/?tag={}">#{}</a>'.format(e(t), e(t)) for t in tags)


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fmt_date(stamp):
    try:
        year, month, day = (stamp or "")[:10].split("-")
        return "{} {} {}".format(int(day), MONTHS[int(month) - 1], year)
    except (ValueError, IndexError):
        return (stamp or "")[:10]


def nav(user, active):
    def link(href, label, key):
        cls = "nav-link active" if key == active else "nav-link"
        return '<a class="{}" href="{}">{}</a>'.format(cls, href, label)

    items = [link("/", "Browse", "browse")]
    if user:
        items.append(link("/snippets/new", "Upload", "upload"))
        items.append(link("/dashboard", "My snippets", "dashboard"))
    if user and user["role"] == "admin":
        items.append(link("/admin", "Admin", "admin"))
    return "".join(items)


def account_area(user):
    if not user:
        return ('<a class="btn btn-ghost btn-sm" href="/login">Log in</a>'
                '<a class="btn btn-primary btn-sm" href="/register">Create account</a>')
    initial = e((user["username"] or "?")[0].upper())
    admin_tag = '<span class="pill">admin</span>' if user["role"] == "admin" else ""
    return """
    <div class="user-chip">
      <span class="avatar">{initial}</span>
      <a class="user-name" href="/profile">{name}</a>{admin_tag}
      <form method="post" action="/logout" class="inline"><button class="link-btn">Log out</button></form>
    </div>""".format(initial=initial, name=e(user["username"]), admin_tag=admin_tag)


def page(title, body, user=None, active="", notice=None, error=None):
    flash = ""
    if notice:
        flash = '<div class="flash ok">{}</div>'.format(e(notice))
    if error:
        flash += '<div class="flash err">{}</div>'.format(e(error))
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} &middot; CodeLib</title>
<link rel="stylesheet" href="/static/style.css">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%234f46e5'/%3E%3Ctext x='16' y='22' font-size='14' text-anchor='middle' fill='white' font-family='monospace'%3E%3C/%3E%3C/text%3E%3C/svg%3E">
</head>
<body>
<header class="topbar">
  <div class="wrap topbar-inner">
    <a class="brand" href="/"><span class="brand-mark">&lt;/&gt;</span><span>CodeLib</span></a>
    <nav class="nav">{nav}</nav>
    <div class="account">{account}</div>
  </div>
</header>
<main class="wrap main">
{flash}
{body}
</main>
<footer class="footer">
  <div class="wrap footer-inner">
    <span><strong>CodeLib</strong> &middot; CF313 Software Engineering project</span>
    <span>Samaa Mohamed Abdel Moneim &middot; 24030075</span>
    <span class="muted">Prototype &middot; email delivery simulated</span>
  </div>
</footer>
<script src="/static/app.js"></script>
</body>
</html>""".format(title=e(title), nav=nav(user, active), account=account_area(user), flash=flash, body=body)


def field(name, label, value="", error=None, kind="text", hint=None, placeholder=""):
    cls = "field" + (" has-error" if error else "")
    hint_html = '<p class="hint">{}</p>'.format(e(hint)) if hint else ""
    err_html = '<p class="error">{}</p>'.format(e(error)) if error else ""
    return """<div class="{cls}">
  <label for="{name}">{label}</label>
  <input id="{name}" name="{name}" type="{kind}" value="{value}" placeholder="{ph}">
  {hint}{err}
</div>""".format(cls=cls, name=e(name), label=e(label), kind=e(kind), value=e(value),
                 ph=e(placeholder), hint=hint_html, err=err_html)


# --------------------------------------------------------------------------- browse

def snippet_card(s):
    private = ' <span class="pill pill-warn">private</span>' if s["visibility"] == "private" else ""
    removed = ' <span class="pill pill-danger">removed</span>' if s["status"] == "removed" else ""
    return """<article class="card">
  <div class="card-top">{badge}{private}{removed}<span class="muted small">{cat}</span></div>
  <h3 class="card-title"><a href="/snippets/{id}">{title}</a></h3>
  <p class="card-desc">{desc}</p>
  <div class="chips">{tags}</div>
  <div class="card-foot">
    <span class="muted small">by {author}</span>
    {stars}
    <span class="muted small">{views} views</span>
  </div>
</article>""".format(badge=badge(s["language"]), private=private, removed=removed,
                    cat=e(s["category_name"] or "Uncategorised"), id=s["id"], title=e(s["title"]),
                    desc=e((s["description"] or "")[:150]), tags=tag_chips(s["tags"]),
                    author=e(s["author_name"]), stars=stars(s["avg_rating"], s["rating_count"]),
                    views=s["views"])


def home(user, snippets, categories, tags, stats, q="", language="", category="", tag="", sort="recent"):
    lang_opts = "".join('<option value="{0}"{1}>{0}</option>'.format(e(l), " selected" if l == language else "")
                        for l in LANGUAGES)
    cat_opts = "".join('<option value="{0}"{1}>{2}</option>'.format(c["id"], " selected" if str(c["id"]) == str(category) else "", e(c["name"]))
                       for c in categories)
    sort_opts = "".join('<option value="{0}"{1}>{2}</option>'.format(v, " selected" if v == sort else "", label)
                        for v, label in [("recent", "Newest first"), ("rating", "Best rated"), ("views", "Most viewed")])
    active_filters = []
    if language:
        active_filters.append("language: " + language)
    if category:
        name = next((c["name"] for c in categories if str(c["id"]) == str(category)), category)
        active_filters.append("category: " + name)
    if tag:
        active_filters.append("tag: #" + tag)
    clear = ' <a class="clear" href="/">clear filters</a>' if active_filters else ""
    cat_side = "".join(
        '<li><a href="/?category={0}"><span>{1}</span><span class="count">{2}</span></a></li>'.format(
            c["id"], e(c["name"]), c["snippet_count"]) for c in categories)
    tag_side = "".join('<a class="chip" href="/?tag={0}">#{0}</a>'.format(e(t["name"])) for t in tags)

    body = """
<section class="hero">
  <p class="eyebrow">Online code library</p>
  <h1>Find the code you need.<br>Share the code you love.</h1>
  <p class="hero-sub">A searchable library of reusable snippets, rated and discussed by developers.</p>
  <form class="searchbar" method="get" action="/">
    <input type="search" name="q" value="{q}" placeholder="Search titles, code, tags...">
    <select name="language">{langs}</select>
    <select name="category"><option value="">All categories</option>{cats}</select>
    <select name="sort">{sorts}</select>
    <button class="btn btn-primary">Search</button>
  </form>
  <div class="hero-stats">
    <span><strong>{n_snippets}</strong> snippets</span>
    <span><strong>{n_users}</strong> developers</span>
    <span><strong>{n_ratings}</strong> ratings</span>
  </div>
</section>

<div class="browse">
  <section class="results">
    <div class="results-head">
      <h2>{heading}</h2>
      <span class="muted small">{count} result{plural} &middot; {filters}{clear}</span>
    </div>
    <div class="cards">{cards}</div>
  </section>
  <aside class="sidebar">
    <div class="panel">
      <h3>Categories</h3>
      <ul class="cat-list">{cat_side}</ul>
    </div>
    <div class="panel">
      <h3>Popular tags</h3>
      <div class="chips">{tag_side}</div>
    </div>
    <div class="panel panel-accent">
      <h3>New here?</h3>
      <p class="small">Create an account to upload snippets, rate the ones that helped you and leave a comment.</p>
      <a class="btn btn-primary btn-sm" href="/register">Create an account</a>
    </div>
  </aside>
</div>""".format(
        q=e(q), langs='<option value="">All languages</option>' + lang_opts, cats=cat_opts, sorts=sort_opts,
        n_snippets=stats["snippets"], n_users=stats["users"], n_ratings=stats["ratings"],
        heading="Search results" if (q or active_filters) else "Latest snippets",
        count=len(snippets), plural="" if len(snippets) == 1 else "s",
        filters=e("; ".join(active_filters)) if active_filters else "everything",
        clear=clear,
        cards="".join(snippet_card(s) for s in snippets) or
              '<div class="empty"><p>No snippets matched that search.</p><a class="btn btn-ghost btn-sm" href="/">Show everything</a></div>',
        cat_side=cat_side, tag_side=tag_side)
    return page("Browse", body, user, "browse")


# --------------------------------------------------------------------------- snippet detail

def snippet_detail(snippet, user, my_rating=None, notice=None, error=None):
    s = snippet
    can_edit = bool(user and (user["id"] == s["author_id"] or user["role"] == "admin"))
    removed_banner = ('<div class="flash err">This snippet is removed from the public library. '
                      'Only you and the administrator can see it.</div>') if s["status"] == "removed" else ""
    private_banner = ('<div class="flash warn">This snippet is private. Only you can see it.</div>'
                      if s["visibility"] == "private" else "")

    if user:
        buttons = "".join(
            '<form method="post" action="/snippets/{}/rate" class="inline"><button class="star-btn {}" name="score" value="{}" title="Rate {} of 5">&#9733;</button></form>'.format(
                s["id"], "on" if my_rating and i <= my_rating else "", i, i) for i in range(1, 6))
        rate_block = """<div class="rate-box">
  <div><strong>Rate this snippet</strong><p class="muted small">{your}</p></div>
  <div class="star-row">{buttons}</div>
</div>""".format(your=("Your rating: {} of 5".format(my_rating) if my_rating else "You have not rated this one yet."),
                 buttons=buttons)
        comment_form = """<form method="post" action="/snippets/{id}/comments" class="comment-form">
  <label for="body">Add a comment</label>
  <textarea id="body" name="body" rows="3" placeholder="Share a fix, a question or a thank you..."></textarea>
  <button class="btn btn-primary btn-sm">Post comment</button>
</form>""".format(id=s["id"])
    else:
        rate_block = ('<div class="rate-box"><p class="muted"><a href="/login">Log in</a> to rate this snippet.</p></div>')
        comment_form = ('<p class="muted"><a href="/login">Log in</a> to join the discussion.</p>')

    comments_html = []
    for c in s["comments"]:
        own = bool(user and (c["author_id"] == user["id"] or user["role"] == "admin"))
        removed_cls = " removed" if c["status"] == "removed" else ""
        actions = ""
        if own:
            actions += ('<form method="post" action="/comments/{}/delete" class="inline">'
                        '<button class="link-btn danger">Delete</button></form>').format(c["id"])
        if user:
            actions += '<a class="link-quiet" href="/report?type=comment&amp;id={}">Report</a>'.format(c["id"])
        edit_block = ""
        if user and c["author_id"] == user["id"]:
            edit_block = """<details class="edit-comment"><summary>Edit</summary>
  <form method="post" action="/comments/{id}/edit">
    <textarea name="body" rows="3">{body}</textarea>
    <button class="btn btn-sm">Save</button>
  </form>
</details>""".format(id=c["id"], body=e(c["body"]))
        comments_html.append("""<li class="comment{removed_cls}">
  <div class="comment-head">
    <span class="avatar small">{initial}</span><strong>{author}</strong>
    <span class="muted small">{date}</span>{removed_pill}
    <span class="comment-actions">{actions}</span>
  </div>
  <p class="comment-body">{body}</p>
  {edit}
</li>""".format(removed_cls=removed_cls, initial=e(c["author_name"][0].upper()), author=e(c["author_name"]),
                date=e(fmt_date(c["created_at"])), actions=actions, body=e(c["body"]), edit=edit_block,
                removed_pill=' <span class="pill pill-danger">removed</span>' if c["status"] == "removed" else ""))

    side_actions = ""
    if can_edit:
        side_actions += ('<a class="btn btn-ghost btn-sm" href="/snippets/{}/edit">Edit</a>'
                         '<form method="post" action="/snippets/{}/delete" class="inline" '
                         'onsubmit="return confirm(\'Delete this snippet for good?\');">'
                         '<button class="btn btn-danger btn-sm">Delete</button></form>').format(s["id"], s["id"])
    if user:
        side_actions += '<a class="btn btn-ghost btn-sm" href="/report?type=snippet&amp;id={}">Report</a>'.format(s["id"])

    body = """{removed}{private}
<article class="snippet">
  <div class="snippet-head">
    <p class="crumbs"><a href="/">Browse</a> / <a href="/?category={cat_id}">{cat}</a></p>
    <h1>{title}</h1>
    <div class="meta-row">
      <span class="avatar small">{initial}</span>
      <span>by <a href="/?q={author_q}">{author}</a></span>
      <span class="dot">&middot;</span>{badge}
      <span class="dot">&middot;</span><span class="muted">{date}</span>
      <span class="dot">&middot;</span><span class="muted">{views} views</span>
    </div>
  </div>
  <div class="snippet-grid">
    <div class="snippet-main">
      <p class="lead">{description}</p>
      <div class="codeblock">
        <div class="codeblock-head"><span>{language}</span><button class="copy-btn" data-copy>Copy</button></div>
        <pre><code id="snippet-code">{code}</code></pre>
      </div>
      {rate}
      <section class="comments">
        <h2>Comments <span class="muted">({count})</span></h2>
        <ul class="comment-list">{comments}</ul>
        {comment_form}
      </section>
    </div>
    <aside class="snippet-side">
      <div class="panel">
        <div class="author-row"><span class="avatar">{initial}</span>
          <div><strong>{author}</strong><br><span class="muted small">{author_bio}</span></div>
        </div>
      </div>
      <div class="panel">
        <h3>Details</h3>
        <dl class="facts">
          <dt>Rating</dt><dd>{stars}</dd>
          <dt>Category</dt><dd>{cat}</dd>
          <dt>Visibility</dt><dd>{visibility}</dd>
          <dt>Views</dt><dd>{views}</dd>
          <dt>Created</dt><dd>{date}</dd>
          <dt>Updated</dt><dd>{updated}</dd>
        </dl>
      </div>
      <div class="panel">
        <h3>Tags</h3>
        <div class="chips">{tags}</div>
      </div>
      {actions_panel}
    </aside>
  </div>
</article>""".format(removed=removed_banner, private=private_banner, cat_id=s["category_id"] or "",
                    cat=e(s["category_name"] or "Uncategorised"), title=e(s["title"]),
                    initial=e(s["author_name"][0].upper()), author=e(s["author_name"]), author_q=e(s["author_name"]),
                    badge=badge(s["language"]), date=e(fmt_date(s["created_at"])), views=s["views"],
                    description=e(s["description"] or "No description provided."), language=e(s["language"]),
                    code=e(s["code"]), rate=rate_block, count=len([c for c in s["comments"] if c["status"] == "visible"]),
                    comments="".join(comments_html) or '<li class="muted">No comments yet. Be the first.</li>',
                    comment_form=comment_form, author_bio=e(s.get("author_bio") or "CodeLib member"),
                    stars=stars(s["avg_rating"], s["rating_count"]), visibility=e(s["visibility"]),
                    updated=e(fmt_date(s["updated_at"])), tags=tag_chips(s["tags"]),
                    actions_panel='<div class="panel actions">{}</div>'.format(side_actions) if side_actions else "")
    return page(s["title"], body, user, "browse", notice=notice, error=error)


# --------------------------------------------------------------------------- forms

def snippet_form(user, values, errors, categories, mode="new", snippet=None):
    action = "/snippets/new" if mode == "new" else "/snippets/{}/edit".format(snippet["id"])
    heading = "Upload a snippet" if mode == "new" else "Edit snippet"
    sub = ("Paste code you have the right to share. CodeLib stores it as text and never runs it."
           if mode == "new" else "Changes are visible as soon as you save.")
    lang_opts = "".join('<option value="{0}"{1}>{0}</option>'.format(e(l), " selected" if values.get("language") == l else "")
                        for l in LANGUAGES)
    cat_opts = '<option value="">Uncategorised</option>' + "".join(
        '<option value="{0}"{1}>{2}</option>'.format(c["id"], " selected" if str(values.get("category_id")) == str(c["id"]) else "", e(c["name"]))
        for c in categories)
    vis_opts = "".join('<option value="{0}"{1}>{2}</option>'.format(v, " selected" if values.get("visibility", "public") == v else "", label)
                       for v, label in [("public", "Public - anyone can find and read it"),
                                        ("private", "Private - only me")])

    def err(name):
        return errors.get(name)

    body = """
<section class="form-page">
  <div class="form-head"><h1>{heading}</h1><p class="muted">{sub}</p></div>
  {form_error}
  <form method="post" action="{action}" class="panel form">
    {title}
    <div class="field {cls_desc}">
      <label for="description">Short description</label>
      <textarea id="description" name="description" rows="3" placeholder="What does this snippet do, and when would someone use it?">{description}</textarea>
      <p class="hint">One or two sentences is enough.</p>
    </div>
    <div class="row-2">
      <div class="field {cls_lang}">
        <label for="language">Language</label>
        <select id="language" name="language"><option value="">Choose a language</option>{langs}</select>
        {lang_err}
      </div>
      <div class="field">
        <label for="category_id">Category</label>
        <select id="category_id" name="category_id">{cats}</select>
        {cat_err}
      </div>
    </div>
    <div class="row-2">
      <div class="field">
        <label for="tags">Tags</label>
        <input id="tags" name="tags" type="text" value="{tags}" placeholder="python, sorting, recursion">
        <p class="hint">Comma separated. Tags help other developers find it.</p>
      </div>
      <div class="field">
        <label for="visibility">Visibility</label>
        <select id="visibility" name="visibility">{vis}</select>
      </div>
    </div>
    <div class="field {cls_code}">
      <label for="code">Code</label>
      <textarea id="code" name="code" rows="14" class="code-input" spellcheck="false" placeholder="Paste your code here">{code}</textarea>
      {code_err}
    </div>
    <div class="form-actions">
      <button class="btn btn-primary">{submit}</button>
      <a class="btn btn-ghost" href="{cancel}">Cancel</a>
    </div>
  </form>
</section>""".format(
        heading=heading, sub=sub,
        form_error='<div class="flash err">{}</div>'.format(e(errors["form"])) if errors.get("form") else "",
        action=action,
        title=field("title", "Title", values.get("title", ""), err("title"),
                    hint="A clear title such as 'Debounce a function in Python'.", placeholder="What does this snippet do?"),
        cls_desc="has-error" if err("description") else "",
        description=e(values.get("description", "")), cls_lang="has-error" if err("language") else "",
        langs=lang_opts, lang_err='<p class="error">{}</p>'.format(e(err("language"))) if err("language") else "",
        cats=cat_opts, cat_err='<p class="error">{}</p>'.format(e(err("category_id"))) if err("category_id") else "",
        tags=e(values.get("tags", "")), vis=vis_opts,
        cls_code="has-error" if err("code") else "", code=e(values.get("code", "")),
        code_err='<p class="error">{}</p>'.format(e(err("code"))) if err("code") else "",
        submit="Publish snippet" if mode == "new" else "Save changes",
        cancel="/dashboard" if mode != "new" else "/")
    return page(heading, body, user, "upload")


def login(values, errors, notice=None, verified=False):
    body = """
<section class="auth">
  <div class="panel form">
    <h1>Welcome back</h1>
    <p class="muted">Log in to upload, rate and comment.</p>
    {verified}
    {form_error}
    <form method="post" action="/login">
      {email}
      {password}
      <button class="btn btn-primary btn-block">Log in</button>
    </form>
    <p class="small muted">Forgot your password? <a href="/forgot">Reset it</a>. New here? <a href="/register">Create an account</a>.</p>
  </div>
  <div class="panel demo-card">
    <h3>Demo accounts</h3>
    <p class="small muted">Seeded with the sample data so you can show every role.</p>
    <table class="mini-table">
      <tr><td><strong>Administrator</strong></td><td>admin@codelib.dev</td><td>Admin12345</td></tr>
      <tr><td><strong>Developer</strong></td><td>samaa@codelib.dev</td><td>Samaa12345</td></tr>
      <tr><td><strong>Developer</strong></td><td>omar@codelib.dev</td><td>Omar12345</td></tr>
    </table>
  </div>
</section>""".format(
        verified='<div class="flash ok">Your email is verified. You can log in now.</div>' if verified else "",
        form_error='<div class="flash err">{}</div>'.format(e(errors["form"])) if errors.get("form") else "",
        email=field("email", "Email", values.get("email", ""), errors.get("email"), kind="email"),
        password=field("password", "Password", "", errors.get("password"), kind="password"))
    return page("Log in", body, None, "", notice=notice)


def register(values, errors, demo_link=None):
    body = """
<section class="auth">
  <div class="panel form">
    <h1>Create your account</h1>
    <p class="muted">Free, and it takes about thirty seconds.</p>
    {form_error}
    <form method="post" action="/register">
      {username}
      {email}
      {password}
      {confirm}
      <button class="btn btn-primary btn-block">Create account</button>
    </form>
    <p class="small muted">Already registered? <a href="/login">Log in</a>.</p>
  </div>
  <div class="panel demo-card">
    <h3>What you get</h3>
    <ul class="tick-list">
      <li>Upload and manage your own snippets</li>
      <li>Rate and comment on other developers' work</li>
      <li>Report content that does not belong here</li>
      <li>A profile page with everything you published</li>
    </ul>
    <p class="small muted">Email verification is simulated in this prototype: the link is shown on the next page instead of being sent.</p>
  </div>
</section>""".format(
        form_error='<div class="flash err">{}</div>'.format(e(errors["form"])) if errors.get("form") else "",
        username=field("username", "Username", values.get("username", ""), errors.get("username"),
                       hint="This is the name shown on your snippets."),
        email=field("email", "Email", values.get("email", ""), errors.get("email"), kind="email"),
        password=field("password", "Password", "", errors.get("password"), kind="password",
                       hint="At least 8 characters."),
        confirm=field("confirm", "Confirm password", "", errors.get("confirm"), kind="password"))
    return page("Create account", body)


def message_page(title, heading, text, link_href=None, link_label=None, tone="ok"):
    link = '<a class="btn btn-primary" href="{}">{}</a>'.format(e(link_href), e(link_label)) if link_href else ""
    body = """<section class="centered"><div class="panel form">
  <div class="flash {tone}">{text}</div>
  <h1>{heading}</h1>
  {link}
</div></section>""".format(tone=tone, text=e(text), heading=e(heading), link=link)
    return page(title, body)


def verify_pending(token, email):
    body = """<section class="centered"><div class="panel form">
  <h1>Check your email</h1>
  <p>We sent a verification link to <strong>{email}</strong>. Your account is not active until you open it.</p>
  <div class="demo-note">
    <p class="small"><strong>Demo mode:</strong> this prototype has no mail server, so the link is shown here and
    also recorded in the simulated outbox.</p>
    <a class="btn btn-primary" href="/verify?token={token}">Verify my email</a>
  </div>
</div></section>""".format(email=e(email), token=e(token))
    return page("Verify your email", body)


def forgot(values, errors, demo_link=None):
    demo = ""
    if demo_link:
        demo = """<div class="demo-note"><p class="small"><strong>Demo mode:</strong> the reset link was written to the
simulated outbox instead of being emailed.</p><a class="btn btn-sm" href="{link}">Open the reset link</a></div>""".format(
            link=e(demo_link))
    body = """<section class="centered"><div class="panel form">
  <h1>Reset your password</h1>
  <p class="muted">Enter the email on your account and we will send a reset link.</p>
  {form_error}
  <form method="post" action="/forgot">
    {email}
    <button class="btn btn-primary btn-block">Send reset link</button>
  </form>
  {demo}
  <p class="small muted"><a href="/login">Back to login</a></p>
</div></section>""".format(
        form_error='<div class="flash err">{}</div>'.format(e(errors["form"])) if errors.get("form") else "",
        email=field("email", "Email", values.get("email", ""), errors.get("email"), kind="email"), demo=demo)
    return page("Reset password", body)


def reset_form(token, errors, values=None):
    values = values or {}
    body = """<section class="centered"><div class="panel form">
  <h1>Choose a new password</h1>
  {form_error}
  <form method="post" action="/reset?token={token}">
    {password}
    {confirm}
    <button class="btn btn-primary btn-block">Save new password</button>
  </form>
</div></section>""".format(
        token=e(token),
        form_error='<div class="flash err">{}</div>'.format(e(errors.get("form") or errors.get("token")))
        if (errors.get("form") or errors.get("token")) else "",
        password=field("password", "New password", "", errors.get("password"), kind="password",
                       hint="At least 8 characters."),
        confirm=field("confirm", "Confirm new password", "", errors.get("confirm"), kind="password"))
    return page("New password", body)


def profile(user, values, errors, snippet_count):
    body = """
<section class="form-page narrow">
  <div class="form-head"><h1>Your profile</h1><p class="muted">Member since {joined} &middot; {n} snippet{plural}</p></div>
  {form_error}
  <form method="post" action="/profile" class="panel form">
    {username}
    {email}
    <div class="field">
      <label for="bio">Short bio</label>
      <textarea id="bio" name="bio" rows="2" placeholder="What do you work on?">{bio}</textarea>
    </div>
    <h2 class="section-title">Change password</h2>
    <p class="hint">Leave these blank to keep your current password.</p>
    {current}
    <div class="row-2">{new}{confirm}</div>
    <div class="form-actions"><button class="btn btn-primary">Save changes</button>
    <a class="btn btn-ghost" href="/dashboard">My snippets</a></div>
  </form>
</section>""".format(
        joined=e(fmt_date(user["created_at"])), n=snippet_count, plural="" if snippet_count == 1 else "s",
        form_error='<div class="flash err">{}</div>'.format(e(errors["form"])) if errors.get("form") else "",
        username=field("username", "Username", values.get("username", ""), errors.get("username")),
        email=field("email", "Email", values.get("email", ""), errors.get("email"), kind="email"),
        bio=e(values.get("bio", "")),
        current=field("current_password", "Current password", "", errors.get("current_password"), kind="password"),
        new=field("new_password", "New password", "", errors.get("new_password"), kind="password"),
        confirm=field("confirm", "Confirm new password", "", errors.get("confirm"), kind="password"))
    return page("Your profile", body, user, "")


def dashboard(user, snippets, stats):
    rows = []
    for s in snippets:
        rows.append("""<tr>
  <td><a href="/snippets/{id}">{title}</a><br><span class="muted small">{lang} &middot; {cat}</span></td>
  <td>{vis}</td><td>{status}</td><td>{rating}</td><td>{views}</td><td>{date}</td>
  <td class="row-actions"><a class="btn btn-ghost btn-xs" href="/snippets/{id}/edit">Edit</a>
  <form method="post" action="/snippets/{id}/delete" class="inline" onsubmit="return confirm('Delete this snippet?');">
  <button class="btn btn-danger btn-xs">Delete</button></form></td>
</tr>""".format(id=s["id"], title=e(s["title"]), lang=e(s["language"]), cat=e(s["category_name"] or "Uncategorised"),
                vis='<span class="pill">private</span>' if s["visibility"] == "private" else "public",
                status='<span class="pill pill-danger">removed</span>' if s["status"] == "removed" else "visible",
                rating=stars(s["avg_rating"], s["rating_count"]) if s["avg_rating"] else "&mdash;",
                views=s["views"], date=e(fmt_date(s["created_at"]))))
    body = """
<section class="page-head">
  <div><h1>My snippets</h1><p class="muted">{n} published &middot; {views} total views</p></div>
  <a class="btn btn-primary" href="/snippets/new">Upload a snippet</a>
</section>
{empty}
<div class="panel table-panel">{table}</div>""".format(
        n=len(snippets), views=sum(s["views"] for s in snippets),
        empty="" if snippets else '<div class="empty"><p>You have not published anything yet.</p></div>',
        table="""<table class="table"><thead><tr><th>Snippet</th><th>Visibility</th><th>Status</th>
<th>Rating</th><th>Views</th><th>Created</th><th></th></tr></thead><tbody>{rows}</tbody></table>""".format(
            rows="".join(rows)))
    return page("My snippets", body, user, "dashboard")


def report_form(user, target_type, target_id, target_label, values, errors):
    reason_opts = "".join('<option value="{0}"{1}>{0}</option>'.format(e(r), " selected" if values.get("reason") == r else "")
                          for r in REPORT_REASONS)
    body = """
<section class="form-page narrow">
  <div class="form-head"><h1>Report {kind}</h1>
  <p class="muted">Reporting: <strong>{label}</strong></p></div>
  <form method="post" action="/report" class="panel form">
    <input type="hidden" name="type" value="{ttype}">
    <input type="hidden" name="id" value="{tid}">
    {form_error}
    <div class="field">
      <label for="reason">Why are you reporting this?</label>
      <select id="reason" name="reason">{reasons}</select>
    </div>
    <div class="field">
      <label for="details">Details (optional)</label>
      <textarea id="details" name="details" rows="4" placeholder="Anything the moderator should know.">{details}</textarea>
    </div>
    <div class="form-actions"><button class="btn btn-primary">Send report</button>
    <a class="btn btn-ghost" href="/snippets/{tid}">Cancel</a></div>
  </form>
</section>""".format(kind="a snippet" if target_type == "snippet" else "a comment", label=e(target_label),
                     ttype=e(target_type), tid=e(target_id), reasons=reason_opts,
                     details=e(values.get("details", "")),
                     form_error='<div class="flash err">{}</div>'.format(e(errors["form"])) if errors.get("form") else "")
    return page("Report content", body, user, "")


# --------------------------------------------------------------------------- admin

def admin_tabs(active, pending=0):
    tabs = [("/admin", "Reports", "reports"), ("/admin/users", "Users", "users"),
            ("/admin/categories", "Categories & tags", "categories"),
            ("/admin/activity", "Activity log", "activity"), ("/admin/outbox", "Email outbox", "outbox")]
    links = []
    for href, label, key in tabs:
        extra = ' <span class="count-badge">{}</span>'.format(pending) if key == "reports" and pending else ""
        links.append('<a class="tab{}{}" href="{}">{}{}</a>'.format(" active" if key == active else "", "",
                                                                   href, label, extra))
    return '<nav class="tabs">' + "".join(links) + "</nav>"


def admin_reports(user, pending, resolved, stats):
    rows = []
    for r in pending:
        label = e(r["target_label"] or "(deleted)")
        link = "/snippets/{}".format(r["target_id"]) if r["target_type"] == "snippet" else "/snippets/0"
        if r["target_type"] == "comment":
            target_cell = '<span class="muted">comment #{}:</span> {}'.format(r["target_id"], label)
        else:
            target_cell = '<a href="{}">{}</a>'.format(link, label)
        rows.append("""<tr>
  <td>#{rid}</td><td>{ttype}</td><td>{target}</td><td>{reason}<br><span class="muted small">{details}</span></td>
  <td class="nowrap">{reporter}<br><span class="muted small">{date}</span></td>
  <td class="row-actions">
    <form method="post" action="/admin/reports/{rid}/resolve" class="inline"><input type="hidden" name="action" value="remove"><button class="btn btn-danger btn-xs">Remove content</button></form>
    <form method="post" action="/admin/reports/{rid}/resolve" class="inline"><input type="hidden" name="action" value="dismiss"><button class="btn btn-ghost btn-xs">Dismiss</button></form>
  </td></tr>""".format(rid=r["id"], ttype=e(r["target_type"]), target=target_cell, reason=e(r["reason"]),
                       details=e(r["details"]), reporter=e(r["reporter_name"]), date=e(fmt_date(r["created_at"]))))
    history = []
    for r in resolved:
        history.append("""<tr><td>#{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>""".format(
            r["id"], e(r["target_type"]), e(r["target_label"] or "(deleted)"), e(r["resolution"]),
            e(fmt_date(r["resolved_at"]))))
    body = """
<section class="page-head"><div><h1>Moderation</h1>
<p class="muted">{p} pending report{p1} &middot; {n} snippets &middot; {u} users</p></div></section>
{tabs}
<div class="panel table-panel">
<h2 class="panel-title">Pending reports</h2>
{table}
</div>
<div class="panel table-panel">
<h2 class="panel-title">Recent decisions</h2>
{history}
</div>""".format(p=stats["pending"], p1="" if stats["pending"] == 1 else "s", n=stats["snippets"],
                 u=stats["users"], tabs=admin_tabs("reports", stats["pending"]),
                 table="""<table class="table"><thead><tr><th>#</th><th>Type</th><th>Reported item</th>
<th>Reason</th><th>Reporter</th><th>Decision</th></tr></thead><tbody>{rows}</tbody></table>""".format(
                     rows="".join(rows) or '<tr><td colspan="6" class="muted">The queue is empty. Nice.</td></tr>'),
                 history="""<table class="table"><thead><tr><th>#</th><th>Type</th><th>Item</th>
<th>Decision</th><th>When</th></tr></thead><tbody>{rows}</tbody></table>""".format(
                     rows="".join(history) or '<tr><td colspan="5" class="muted">No decisions yet.</td></tr>'))
    return page("Moderation", body, user, "admin")


def admin_users(user, users, stats):
    rows = []
    for u in users:
        action = ("unblock" if u["status"] == "blocked" else "block")
        label = "Unblock" if action == "unblock" else "Block"
        btn = "" if u["id"] == user["id"] else """<form method="post" action="/admin/users/{id}/{action}" class="inline">
<button class="btn {cls} btn-xs">{label}</button></form>""".format(
            id=u["id"], action=action, label=label, cls="btn-ghost" if action == "unblock" else "btn-danger")
        rows.append("""<tr><td><span class="avatar small">{initial}</span> {name}</td><td>{email}</td>
<td>{role}</td><td>{verified}</td><td>{status}</td><td>{n}</td><td>{joined}</td><td class="row-actions">{btn}</td></tr>""".format(
            initial=e(u["username"][0].upper()), name=e(u["username"]), email=e(u["email"]), role=e(u["role"]),
            verified="yes" if u["email_verified"] else "no",
            status='<span class="pill pill-danger">blocked</span>' if u["status"] == "blocked" else '<span class="pill">active</span>',
            n=u["snippet_count"], joined=e(fmt_date(u["created_at"])), btn=btn))
    body = """
<section class="page-head"><div><h1>Users</h1><p class="muted">{n} accounts</p></div></section>
{tabs}
<div class="panel table-panel"><table class="table"><thead><tr><th>User</th><th>Email</th><th>Role</th>
<th>Verified</th><th>Status</th><th>Snippets</th><th>Joined</th><th></th></tr></thead>
<tbody>{rows}</tbody></table></div>""".format(n=len(users), tabs=admin_tabs("users", stats["pending"]), rows="".join(rows))
    return page("Users", body, user, "admin")


def admin_categories(user, categories, tags, stats):
    cat_rows = []
    for c in categories:
        cat_rows.append("""<tr><td>
  <form method="post" action="/admin/categories/{id}/rename" class="inline-form">
    <input name="name" value="{name}"><button class="btn btn-ghost btn-xs">Rename</button>
  </form></td><td>{desc}</td><td>{n}</td>
  <td class="row-actions"><form method="post" action="/admin/categories/{id}/delete" class="inline"
  onsubmit="return confirm('Delete this category? Its snippets move to Uncategorised.');">
  <button class="btn btn-danger btn-xs">Delete</button></form></td></tr>""".format(
            id=c["id"], name=e(c["name"]), desc=e(c["description"]), n=c["snippet_count"]))
    tag_rows = []
    for t in tags:
        tag_rows.append("""<tr><td>#{name}</td><td>{n}</td><td class="row-actions">
  <form method="post" action="/admin/tags/{id}/delete" class="inline"><button class="btn btn-danger btn-xs">Delete</button></form>
</td></tr>""".format(id=t["id"], name=e(t["name"]), n=t["snippet_count"]))
    body = """
<section class="page-head"><div><h1>Categories &amp; tags</h1>
<p class="muted">Renaming a category keeps every snippet linked to it.</p></div></section>
{tabs}
<div class="admin-grid">
  <div class="panel table-panel">
    <h2 class="panel-title">Categories</h2>
    <table class="table"><thead><tr><th>Name</th><th>Description</th><th>Snippets</th><th></th></tr></thead>
    <tbody>{cats}</tbody></table>
    <form method="post" action="/admin/categories/add" class="inline-form add-form">
      <input name="name" placeholder="New category name" required>
      <input name="description" placeholder="Short description">
      <button class="btn btn-primary btn-sm">Add category</button>
    </form>
  </div>
  <div class="panel table-panel">
    <h2 class="panel-title">Tags</h2>
    <table class="table"><thead><tr><th>Tag</th><th>Snippets</th><th></th></tr></thead>
    <tbody>{tags}</tbody></table>
  </div>
</div>""".format(tabs=admin_tabs("categories", stats["pending"]), cats="".join(cat_rows), tags="".join(tag_rows))
    return page("Categories", body, user, "admin")


def admin_activity(user, logs, stats):
    rows = "".join("""<tr><td>{date}</td><td>{admin}</td><td>{action}</td><td>{ttype} #{tid}</td><td>{note}</td></tr>""".format(
        date=e(fmt_date(l["created_at"])), admin=e(l["admin_name"]), action=e(l["action"]),
        ttype=e(l["target_type"]), tid=l["target_id"], note=e(l["note"])) for l in logs)
    body = """
<section class="page-head"><div><h1>Activity log</h1>
<p class="muted">Every moderation action is recorded with the administrator, the action, the target and the time.</p></div></section>
{tabs}
<div class="panel table-panel"><table class="table"><thead><tr><th>When</th><th>Administrator</th>
<th>Action</th><th>Target</th><th>Note</th></tr></thead><tbody>{rows}</tbody></table></div>""".format(
        tabs=admin_tabs("activity", stats["pending"]),
        rows=rows or '<tr><td colspan="5" class="muted">Nothing recorded yet.</td></tr>')
    return page("Activity log", body, user, "admin")


def admin_outbox(user, mails, stats):
    cards = "".join("""<div class="mail"><div class="mail-head"><strong>{subject}</strong>
<span class="muted small">{to} &middot; {date}</span></div><pre>{body}</pre></div>""".format(
        subject=e(m["subject"]), to=e(m["to_address"]), date=e(m["created_at"]), body=e(m["body"])) for m in mails)
    body = """
<section class="page-head"><div><h1>Email outbox</h1>
<p class="muted">The prototype has no mail server, so every verification, reset and removal notice is stored here.</p></div></section>
{tabs}
<div class="panel">{cards}</div>""".format(tabs=admin_tabs("outbox", stats["pending"]),
                                          cards=cards or '<p class="muted">No messages yet.</p>')
    return page("Email outbox", body, user, "admin")


def error_page(code, message, user=None):
    body = """<section class="centered"><div class="panel form">
  <p class="eyebrow">Error {code}</p><h1>{message}</h1>
  <p class="muted">That page is not available. Try the library instead.</p>
  <a class="btn btn-primary" href="/">Back to CodeLib</a>
</div></section>""".format(code=code, message=e(message))
    return page("Error", body, user)
