from flask import Flask, render_template, url_for, abort
import sqlite3
import os

app = Flask(__name__)  # serves /static/* by default from ./static
DB_PATH = os.path.join(os.path.dirname(__file__), "images.db")

def get_conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def seed_images():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM images")
    if c.fetchone()[0] == 0:
        # Store canonical POSIX-style paths under 'images/'
        rows = [(f"images/image{i}.png",) for i in range(1, 11)]
        c.executemany("INSERT INTO images (filename) VALUES (?)", rows)
        conn.commit()
        print("[INFO] Seeded 10 image filenames.")
    conn.close()

@app.route("/")
def gallery():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT filename FROM images ORDER BY id")
    rows = [r[0] for r in c.fetchall()]
    conn.close()

    # Convert any Windows-style '\' to '/' just in case
    items = []
    for p in rows:
        p = (p or "").replace("\\", "/").lstrip("/")
        # Enforce we only serve files under 'images/'
        if not p.startswith("images/"):
            # Allow 'static/images/...' and strip the leading 'static/'
            if p.startswith("static/"):
                p = p[len("static/"):]
            else:
                abort(500, f"Non-canonical path in DB: {p}. Expected to start with 'images/'.")

        items.append({
            "src": url_for("static", filename=p),   # -> /static/images/...
            "label": os.path.basename(p)            # e.g., image1.png
        })

    return render_template("gallery.html", items=items)

# Optional: quick URL inspector
@app.route("/_peek")
def _peek():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT filename FROM images ORDER BY id LIMIT 20")
    rows = [r[0] for r in c.fetchall()]
    conn.close()

    lis = []
    for p in rows:
        q = (p or "").replace("\\", "/").lstrip("/")
        if q.startswith("static/"):
            q = q[len("static/"):]
        href = url_for("static", filename=q)
        lis.append(f"<li>DB: {p} → URL: <a href='{href}'>{href}</a></li>")
    return f"<ul>{''.join(lis)}</ul>"

if __name__ == "__main__":
    init_db()
    seed_images()
    app.run(host="0.0.0.0", port=5000, debug=True)
