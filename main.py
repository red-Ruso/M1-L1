import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, abort
from authlib.integrations.flask_client import OAuth

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "cambia-esta-clave-en-produccion")

OWNER_EMAIL = "official.bizarre.studios@gmail.com"
DB_PATH = os.path.join(os.path.dirname(__file__), "bizarre.db")

STUDIO_INFO = {
    "name": "Bizarre Company",
    "tagline": "Indie Game Studio • Official Hub",
    "description": "Official news, updates, and community hub for Bizarre Company games.",
}

NAV_LINKS = [
    {"label": "Home", "href": "#home"},
    {"label": "News", "href": "#news"},
    {"label": "Community", "href": "#community"},
]

CATEGORIES = ["All", "Patch Notes", "Events", "Community"]

GAMES_DATA = [
    {
        "id": "jbb",
        "name": "JoJo's Bizarre Battleground",
        "status": "Priority 1 • Active Dev",
        "tagline": "Arena combat, awakenings, and signature movesets.",
        "overview": "Core combat systems, abilities, and balance updates for JoJo's Bizarre Battleground.",
        "roadmap": "Expanding character roster, awakening sequences, and match polish.",
        "discord_url": "https://discord.com",
        "highlights": [
            "Fast-paced arena combat & combos",
            "Custom awakening states",
            "Active balance & bug-fix iterations",
        ],
    },
    {
        "id": "ble",
        "name": "Blue Lock EGO",
        "status": "Priority 2 • In Development",
        "tagline": "High-intensity football modes, spatial play, and ego mechanics.",
        "overview": "Competitive match loops, ball physics, and signature abilities inspired by Blue Lock.",
        "roadmap": "Refining match pacing, abilities, and team modes.",
        "discord_url": "https://discord.com",
        "highlights": [
            "Timed match modes & skill mechanics",
            "Passing, shooting, and positioning systems",
            "Ongoing gameplay testing",
        ],
    },
    {
        "id": "sa",
        "name": "Sea Adventure",
        "status": "Priority 3 • Concept & Systems",
        "tagline": "Exploration, progression, and adventure systems.",
        "overview": "World progression, upgrades, and adventure mechanics for Sea Adventure.",
        "roadmap": "Building core progression loops and early world systems.",
        "discord_url": "https://discord.com",
        "highlights": [
            "Progression & title/ability systems",
            "Exploration & quest structure",
            "Future content expansion",
        ],
    },
]

COMMUNITY_LINKS = [
    {
        "subtitle": "Official Server",
        "title": "Bizarre Discord",
        "description": "Announcements, sneak peeks, and community chat.",
        "url": "https://discord.com",
        "button_text": "Join Discord",
        "accent": "cyan",
        "active": True,
    },
    {
        "subtitle": "Roblox Group",
        "title": "Bizarre Company on Roblox",
        "description": "Play our games and follow studio updates.",
        "url": "https://www.roblox.com",
        "button_text": "Open Roblox",
        "accent": "purple",
        "active": True,
    },
]

oauth = OAuth(app)
google = oauth.register(
    name="google",
    client_id="535807951772-lajh2jgctl7q7u0qtgtp23ude7ovc25t.apps.googleusercontent.com",
    client_secret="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",
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)


def signed_in_email():
    return session.get("user_email", "")


def is_owner():
    return signed_in_email().lower() == OWNER_EMAIL.lower()


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS news (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                date TEXT NOT NULL,
                summary TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


@app.route("/")
def index():
    selected_category = request.args.get("category", "All")
    auth_error = request.args.get("auth_error") == "1"

    with get_db() as conn:
        if selected_category and selected_category != "All":
            news_list = conn.execute(
                "SELECT * FROM news WHERE category = ? ORDER BY id DESC",
                (selected_category,),
            ).fetchall()
        else:
            news_list = conn.execute(
                "SELECT * FROM news ORDER BY id DESC"
            ).fetchall()

    return render_template(
        "index.html",
        studio=STUDIO_INFO,
        nav_links=NAV_LINKS,
        categories=CATEGORIES,
        selected_category=selected_category,
        news_list=news_list,
        community_links=COMMUNITY_LINKS,
        games_data=GAMES_DATA,
        owner_email=OWNER_EMAIL,
        signed_in_email=signed_in_email(),
        is_owner=is_owner(),
        auth_error=auth_error,
    )


@app.route("/auth/google")
def auth_google():
    redirect_uri = url_for("auth_callback", _external=True)
    return google.authorize_redirect(redirect_uri)


@app.route("/auth/callback")
def auth_callback():
    token = google.authorize_access_token()
    user_info = token.get("userinfo") or google.get("https://openidconnect.googleapis.com/v1/userinfo").json()
    email = (user_info.get("email") or "").strip()
    session["user_email"] = email

    if email.lower() != OWNER_EMAIL.lower():
        return redirect(url_for("index", auth_error="1") + "#news")
    return redirect(url_for("index") + "#news")


@app.route("/owner/logout", methods=["POST"])
def owner_logout():
    session.pop("user_email", None)
    return redirect(url_for("index") + "#news")


@app.route("/news/add", methods=["POST"])
def add_news():
    if not is_owner():
        abort(403)

    title = request.form.get("title", "").strip()
    category = request.form.get("category", "Patch Notes").strip()
    date = request.form.get("date", "December 2026").strip()
    summary = request.form.get("summary", "").strip()
    content = request.form.get("content", "").strip()

    if title and summary and content:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO news (title, category, date, summary, content) VALUES (?, ?, ?, ?, ?)",
                (title, category, date, summary, content),
            )
            conn.commit()
    return redirect(url_for("index") + "#news")


@app.route("/news/<int:post_id>/edit", methods=["POST"])
def edit_news(post_id):
    if not is_owner():
        abort(403)

    title = request.form.get("title", "").strip()
    category = request.form.get("category", "Patch Notes").strip()
    date = request.form.get("date", "December 2026").strip()
    summary = request.form.get("summary", "").strip()
    content = request.form.get("content", "").strip()

    if title and summary and content:
        with get_db() as conn:
            conn.execute(
                """
                UPDATE news
                SET title = ?, category = ?, date = ?, summary = ?, content = ?
                WHERE id = ?
                """,
                (title, category, date, summary, content, post_id),
            )
            conn.commit()
    return redirect(url_for("index") + "#news")


@app.route("/news/<int:post_id>/delete", methods=["POST"])
def delete_news(post_id):
    if not is_owner():
        abort(403)

    with get_db() as conn:
        conn.execute("DELETE FROM news WHERE id = ?", (post_id,))
        conn.commit()
    return redirect(url_for("index") + "#news")


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5001)
