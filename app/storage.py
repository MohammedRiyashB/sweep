import os
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
if DATABASE_URL:
    url = make_url(DATABASE_URL)
    if url.drivername.startswith("postgres"):
        url = url.set(drivername="postgresql+psycopg")
    engine = create_engine(url, pool_pre_ping=True)
else:
    engine = create_engine("sqlite:///./sweep-dev.db", connect_args={"check_same_thread": False})

def init_db():
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS sweep_settings (
                setting_key VARCHAR(120) PRIMARY KEY,
                setting_value TEXT NOT NULL
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS sweep_apps (
                app_id VARCHAR(120) PRIMARY KEY,
                title VARCHAR(160) NOT NULL,
                url TEXT NOT NULL,
                category VARCHAR(80) NOT NULL DEFAULT 'Apps',
                icon VARCHAR(40) NOT NULL DEFAULT '✦',
                description TEXT NOT NULL DEFAULT ''
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS sweep_favourites (
                app_id VARCHAR(120) PRIMARY KEY
            )
        """))
        count = conn.execute(text("SELECT COUNT(*) FROM sweep_apps")).scalar_one()
        if count == 0:
            starter = [
                ("youtube", "YouTube", "https://www.youtube.com/tv", "Video", "▶", "Videos, music and creators"),
                ("netflix", "Netflix", "https://www.netflix.com", "Video", "N", "Movies and series"),
                ("prime", "Prime Video", "https://www.primevideo.com", "Video", "P", "Films and originals"),
                ("browser", "Web Browser", "https://www.google.com", "Tools", "◎", "Explore the web"),
                ("music", "Music", "https://music.youtube.com", "Music", "♫", "Listen to music"),
                ("photos", "Photos", "https://photos.google.com", "Photos", "▧", "Your photo library"),
                ("games", "Web Games", "https://www.crazygames.com", "Games", "⌁", "Play browser games"),
                ("twitch", "Twitch", "https://www.twitch.tv", "Video", "◉", "Live streams"),
            ]
            for app in starter:
                conn.execute(text("""INSERT INTO sweep_apps
                    (app_id,title,url,category,icon,description)
                    VALUES (:id,:title,:url,:category,:icon,:description)"""),
                    dict(id=app[0], title=app[1], url=app[2], category=app[3], icon=app[4], description=app[5]))

def get_state():
    with engine.begin() as conn:
        apps = conn.execute(text("SELECT app_id,title,url,category,icon,description FROM sweep_apps ORDER BY title")).mappings().all()
        favourites = conn.execute(text("SELECT app_id FROM sweep_favourites")).scalars().all()
        settings = conn.execute(text("SELECT setting_key,setting_value FROM sweep_settings")).mappings().all()
    return {"apps": [dict(row) for row in apps], "favourites": favourites, "settings": {r["setting_key"]: r["setting_value"] for r in settings}}

def add_app(app):
    with engine.begin() as conn:
        conn.execute(text("""INSERT INTO sweep_apps(app_id,title,url,category,icon,description)
          VALUES(:app_id,:title,:url,:category,:icon,:description)
          ON CONFLICT(app_id) DO UPDATE SET title=excluded.title,url=excluded.url,
          category=excluded.category,icon=excluded.icon,description=excluded.description"""), app)

def remove_app(app_id):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM sweep_apps WHERE app_id=:id"), {"id": app_id})
        conn.execute(text("DELETE FROM sweep_favourites WHERE app_id=:id"), {"id": app_id})

def set_favourite(app_id, active):
    with engine.begin() as conn:
        if active:
            conn.execute(text("INSERT INTO sweep_favourites(app_id) VALUES(:id) ON CONFLICT(app_id) DO NOTHING"), {"id": app_id})
        else:
            conn.execute(text("DELETE FROM sweep_favourites WHERE app_id=:id"), {"id": app_id})

def save_setting(key, value):
    with engine.begin() as conn:
        conn.execute(text("""INSERT INTO sweep_settings(setting_key,setting_value) VALUES(:key,:value)
          ON CONFLICT(setting_key) DO UPDATE SET setting_value=excluded.setting_value"""), {"key": key, "value": str(value)})
