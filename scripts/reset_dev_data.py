import os
import bcrypt
from dotenv import load_dotenv

# Ensure project root on sys.path if the script is run from repo root
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

load_dotenv(dotenv_path=ROOT / ".env")
# Ensure a local SQLite path in dev regardless of container-oriented defaults
db_url = os.getenv("DATABASE_URL", "sqlite:///resume_analyzer.db")
if db_url.startswith("sqlite:////app/"):
    os.environ["DATABASE_URL"] = "sqlite:///resume_analyzer.db"

from models.db import Base, _engine  # type: ignore
from sqlalchemy.orm import Session
from sqlalchemy import text

from models.payment import User  # type: ignore
from services.mongo import init_mongo, get_collection  # type: ignore


def reset_sqlite() -> None:
    # Drop all tables and recreate
    Base.metadata.drop_all(bind=_engine)
    Base.metadata.create_all(bind=_engine)

    # Create test user
    pw_hash = bcrypt.hashpw("password".encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    with Session(bind=_engine) as session:
        session.add(User(email="test@example.com", password_hash=pw_hash))
        session.commit()


def reset_mongo() -> None:
    db = init_mongo()
    if db is None:
        print("Mongo not configured or unreachable; skipping Mongo reset.")
        return
    for name in ("resumes", "critiques", "resume_versions"):
        try:
            coll = get_collection(name)
            if coll is not None:
                coll.drop()
                db.create_collection(name)  # ensure collection exists after drop
                print(f"Cleared collection: {name}")
        except Exception as exc:
            print(f"Failed to clear {name}: {exc}")


def main() -> None:
    reset_sqlite()
    reset_mongo()
    print("Reset complete. User created: test@example.com / password")


if __name__ == "__main__":
    main()
