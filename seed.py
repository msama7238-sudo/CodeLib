"""Sample data so the prototype is not empty on first run."""

from datetime import datetime, timedelta

from security import hash_password


def _stamp(days_ago=0, hours_ago=0):
    return (datetime.now() - timedelta(days=days_ago, hours=hours_ago)).strftime("%Y-%m-%d %H:%M:%S")


USERS = [
    ("admin",   "admin@codelib.dev",  "Admin12345", "admin",     1,
     "Course staff account. Reviews reports and keeps the library clean."),
    ("samaa",   "samaa@codelib.dev",  "Samaa12345", "developer", 1,
     "CS student, writes Python and a little front end."),
    ("omar",    "omar@codelib.dev",   "Omar12345",  "developer", 1,
     "Backend developer. SQL, Python, APIs."),
    ("lina",    "lina@codelib.dev",   "Lina12345",  "developer", 1,
     "Front-end developer, CSS and accessibility."),
    ("yara",    "yara@codelib.dev",   "Yara12345",  "developer", 1,
     "Learning algorithms one snippet at a time."),
]

CATEGORIES = [
    ("Algorithms", "Sorting, searching and data structures"),
    ("Web Development", "HTML, CSS, JavaScript and the browser"),
    ("Database", "SQL queries, schemas and tuning"),
    ("Utilities", "Small helpers you reuse everywhere"),
    ("Data Science", "Numbers, charts and cleaning data"),
    ("Security", "Validation, hashing and safe defaults"),
]

SNIPPETS = [
    {
        "author": "omar", "title": "Top N rows per group in SQL",
        "language": "SQL", "category": "Database",
        "tags": ["sql", "group-by", "window-function"],
        "description": "Returns the two highest-paid employees in each department using ROW_NUMBER. Works on MySQL 8, PostgreSQL and SQLite 3.25+.",
        "visibility": "public", "days": 2, "views": 214,
        "code": """SELECT department, name, salary
FROM (
    SELECT department, name, salary,
           ROW_NUMBER() OVER (PARTITION BY department ORDER BY salary DESC) AS rn
    FROM employees
) ranked
WHERE rn <= 2
ORDER BY department, salary DESC;""",
    },
    {
        "author": "samaa", "title": "Binary search on a sorted list",
        "language": "Python", "category": "Algorithms",
        "tags": ["python", "search", "algorithms"],
        "description": "Classic binary search returning the index of the target or -1. Runs in O(log n) and never overflows the midpoint.",
        "visibility": "public", "days": 1, "views": 96,
        "code": """def binary_search(items, target):
    low, high = 0, len(items) - 1
    while low <= high:
        mid = low + (high - low) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1""",
    },
    {
        "author": "lina", "title": "Responsive card grid with auto-fit",
        "language": "CSS", "category": "Web Development",
        "tags": ["css", "grid", "responsive"],
        "description": "A card grid that reflows from one column on a phone to four on a desktop without a single media query.",
        "visibility": "public", "days": 3, "views": 341,
        "code": """.card-grid {
    display: grid;
    gap: 1rem;
    grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
}

.card {
    background: #fff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 1rem;
}""",
    },
    {
        "author": "omar", "title": "Fetch JSON with a timeout",
        "language": "JavaScript", "category": "Web Development",
        "tags": ["javascript", "fetch", "async"],
        "description": "Wraps fetch with an AbortController so a slow endpoint cannot hang the page forever.",
        "visibility": "public", "days": 4, "views": 187,
        "code": """async function fetchJson(url, timeoutMs = 8000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return await response.json();
  } finally {
    clearTimeout(timer);
  }
}""",
    },
    {
        "author": "yara", "title": "Quicksort with a random pivot",
        "language": "C++", "category": "Algorithms",
        "tags": ["cpp", "sorting", "recursion"],
        "description": "In-place quicksort that picks a random pivot, which keeps it fast on already sorted input.",
        "visibility": "public", "days": 5, "views": 73,
        "code": """void quickSort(vector<int>& a, int low, int high) {
    if (low >= high) return;
    int pivot = a[low + rand() % (high - low + 1)];
    int i = low, j = high;
    while (i <= j) {
        while (a[i] < pivot) i++;
        while (a[j] > pivot) j--;
        if (i <= j) swap(a[i++], a[j--]);
    }
    quickSort(a, low, j);
    quickSort(a, i, high);
}""",
    },
    {
        "author": "samaa", "title": "Debounce a function in Python",
        "language": "Python", "category": "Utilities",
        "tags": ["python", "decorator", "functions"],
        "description": "A decorator that waits until calls stop for a given number of seconds before running the function. Handy for search boxes and autosave.",
        "visibility": "public", "days": 6, "views": 158,
        "code": """import functools
import threading

def debounce(wait_seconds):
    def decorator(func):
        timer = None
        lock = threading.Lock()

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            nonlocal timer
            with lock:
                if timer is not None:
                    timer.cancel()
                timer = threading.Timer(wait_seconds, func, args, kwargs)
                timer.start()
        return wrapper
    return decorator""",
    },
    {
        "author": "lina", "title": "Accessible form field markup",
        "language": "HTML", "category": "Web Development",
        "tags": ["html", "accessibility", "forms"],
        "description": "A label, a hint and an error message wired to the input with aria-describedby, so screen readers announce all three.",
        "visibility": "public", "days": 7, "views": 122,
        "code": """<div class="field">
  <label for="email">Email address</label>
  <input id="email" name="email" type="email"
         aria-describedby="email-hint email-error"
         aria-invalid="true" required>
  <p id="email-hint" class="hint">We never share your address.</p>
  <p id="email-error" class="error">Enter a valid email.</p>
</div>""",
    },
    {
        "author": "omar", "title": "Find duplicate emails in a users table",
        "language": "SQL", "category": "Database",
        "tags": ["sql", "data-quality"],
        "description": "Groups by the lower-cased address so Email@x.com and email@x.com are caught as the same address.",
        "visibility": "public", "days": 8, "views": 88,
        "code": """SELECT LOWER(TRIM(email)) AS address,
       COUNT(*) AS occurrences
FROM users
GROUP BY LOWER(TRIM(email))
HAVING COUNT(*) > 1
ORDER BY occurrences DESC;""",
    },
    {
        "author": "yara", "title": "Read a CSV file without pandas",
        "language": "Python", "category": "Data Science",
        "tags": ["python", "csv", "data"],
        "description": "Loads a CSV into a list of dictionaries with the standard library, so it runs anywhere Python runs.",
        "visibility": "public", "days": 9, "views": 64,
        "code": """import csv

def read_rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return [row for row in csv.DictReader(fh)]""",
    },
    {
        "author": "samaa", "title": "Hash a password with PBKDF2",
        "language": "Python", "category": "Security",
        "tags": ["python", "security", "hashing"],
        "description": "Salted, iterated hashing with hashlib, the standard-library stand-in for bcrypt. Never store the plain password.",
        "visibility": "public", "days": 10, "views": 201,
        "code": """import hashlib
import secrets

def hash_password(password, iterations=120_000):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations
    )
    return f"pbkdf2_sha256${iterations}${salt}${digest.hex()}\"""",
    },
    {
        "author": "lina", "title": "Private notes: my CSS reset",
        "language": "CSS", "category": "Web Development",
        "tags": ["css", "reset"],
        "description": "Personal scratch pad, not finished yet.",
        "visibility": "private", "days": 2, "views": 3,
        "code": """*, *::before, *::after { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; }""",
    },
]

RATINGS = [
    ("top-n", "samaa", 5), ("top-n", "lina", 5), ("top-n", "yara", 4),
    ("binary", "omar", 4), ("binary", "lina", 5),
    ("card-grid", "samaa", 5), ("card-grid", "omar", 4), ("card-grid", "yara", 4),
    ("fetch-json", "samaa", 4), ("fetch-json", "yara", 5),
    ("quicksort", "omar", 4), ("quicksort", "samaa", 3),
    ("debounce", "omar", 5), ("debounce", "lina", 5), ("debounce", "yara", 4),
    ("a11y-form", "samaa", 5), ("a11y-form", "omar", 4),
    ("dupes", "samaa", 4),
    ("csv", "lina", 4), ("csv", "omar", 3),
    ("pbkdf2", "omar", 5), ("pbkdf2", "yara", 4),
]

COMMENTS = [
    ("top-n", "samaa", "Saved me an hour on the reports query. Does it work on MySQL 5.7 too?", 1),
    ("top-n", "lina", "MySQL 5.7 has no window functions, you need a self-join there.", 1),
    ("card-grid", "yara", "The minmax part is the trick. Works on my 360px phone.", 2),
    ("debounce", "omar", "Careful with the timer object if the function raises, otherwise clean.", 1),
    ("a11y-form", "samaa", "aria-describedby is the part most tutorials forget.", 2),
]


def seed(conn):
    now = datetime.now()
    ids = {}
    for i, (username, email, password, role, verified, bio) in enumerate(USERS):
        cur = conn.execute(
            """INSERT INTO users (username, email, password_hash, role, status,
                                  email_verified, bio, created_at)
               VALUES (?, ?, ?, ?, 'active', ?, ?, ?)""",
            (username, email, hash_password(password), role, verified, bio,
             (now - timedelta(days=30 - i)).strftime("%Y-%m-%d %H:%M:%S")),
        )
        ids[username] = cur.lastrowid

    category_ids = {}
    for name, description in CATEGORIES:
        cur = conn.execute("INSERT INTO categories (name, description) VALUES (?, ?)", (name, description))
        category_ids[name] = cur.lastrowid

    tag_ids = {}

    def tag_id(name):
        if name not in tag_ids:
            row = conn.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()
            if row:
                tag_ids[name] = row["id"]
            else:
                tag_ids[name] = conn.execute("INSERT INTO tags (name) VALUES (?)", (name,)).lastrowid
        return tag_ids[name]

    snippet_ids = {}
    for i, s in enumerate(SNIPPETS):
        created = (now - timedelta(days=s["days"], hours=i)).strftime("%Y-%m-%d %H:%M:%S")
        cur = conn.execute(
            """INSERT INTO snippets (author_id, title, description, code, language,
                                     category_id, visibility, status, views, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'visible', ?, ?, ?)""",
            (ids[s["author"]], s["title"], s["description"], s["code"], s["language"],
             category_ids[s["category"]], s["visibility"], s["views"], created, created),
        )
        sid = cur.lastrowid
        snippet_ids[s["title"]] = sid
        for name in s["tags"]:
            conn.execute("INSERT OR IGNORE INTO snippet_tags (snippet_id, tag_id) VALUES (?, ?)",
                         (sid, tag_id(name)))

    keys = {
        "top-n": "Top N rows per group in SQL",
        "binary": "Binary search on a sorted list",
        "card-grid": "Responsive card grid with auto-fit",
        "fetch-json": "Fetch JSON with a timeout",
        "quicksort": "Quicksort with a random pivot",
        "debounce": "Debounce a function in Python",
        "a11y-form": "Accessible form field markup",
        "dupes": "Find duplicate emails in a users table",
        "csv": "Read a CSV file without pandas",
        "pbkdf2": "Hash a password with PBKDF2",
    }

    for key, username, score in RATINGS:
        conn.execute(
            "INSERT OR IGNORE INTO ratings (snippet_id, user_id, score, created_at) VALUES (?, ?, ?, ?)",
            (snippet_ids[keys[key]], ids[username], score, _stamp(days_ago=1)),
        )

    comment_ids = []
    for key, username, body, days in COMMENTS:
        cur = conn.execute(
            """INSERT INTO comments (snippet_id, author_id, body, status, created_at, updated_at)
               VALUES (?, ?, ?, 'visible', ?, ?)""",
            (snippet_ids[keys[key]], ids[username], body, _stamp(days_ago=days), _stamp(days_ago=days)),
        )
        comment_ids.append(cur.lastrowid)

    # Two pending reports so the moderation queue is not empty at the demo.
    conn.execute(
        """INSERT INTO reports (reporter_id, target_type, target_id, reason, details, status, created_at)
           VALUES (?, 'snippet', ?, 'Duplicate', 'Looks like the same query as another snippet.', 'pending', ?)""",
        (ids["lina"], snippet_ids[keys["dupes"]], _stamp(hours_ago=20)),
    )
    conn.execute(
        """INSERT INTO reports (reporter_id, target_type, target_id, reason, details, status, created_at)
           VALUES (?, 'comment', ?, 'Offensive content', 'Rude reply on this snippet.', 'pending', ?)""",
        (ids["yara"], comment_ids[0], _stamp(hours_ago=6)),
    )
