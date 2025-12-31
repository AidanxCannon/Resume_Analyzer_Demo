import logging
import os
from typing import Optional

from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import ConfigurationError, PyMongoError

_mongo_client: Optional[MongoClient] = None
_mongo_db: Optional[Database] = None


def init_mongo(app_logger: Optional[logging.Logger] = None) -> Optional[Database]:
    """
    Initialize the MongoDB client using the MONGODB_URI environment variable.
    Stores the connected database in a module-level variable for reuse.
    """
    global _mongo_client, _mongo_db

    if _mongo_db is not None:
        # Already initialized.
        return _mongo_db

    mongo_uri = os.getenv("MONGODB_URI")
    if not mongo_uri:
        _log(app_logger, logging.WARNING, "MONGODB_URI not set; MongoDB features disabled.")
        return None

    db_name = os.getenv("MONGODB_DB", "resumeDB")

    try:
        _mongo_client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)

        try:
            # Attempt to use database specified in the URI.
            _mongo_db = _mongo_client.get_default_database()
        except ConfigurationError:
            _mongo_db = None

        if _mongo_db is None:
            _mongo_db = _mongo_client[db_name]

        # Verify connectivity early.
        _mongo_client.admin.command("ping")
        _log(
            app_logger,
            logging.INFO,
            "Connected to MongoDB database '%s'.",
            _mongo_db.name,
        )
        return _mongo_db
    except PyMongoError as exc:
        _mongo_client = None
        _mongo_db = None
        _log(app_logger, logging.ERROR, "Failed to initialise MongoDB client: %s", exc)
        return None


def get_mongo_db() -> Optional[Database]:
    """Return the cached MongoDB database instance if initialised."""
    return _mongo_db


def get_collection(name: str):
    """Return a collection object by name if MongoDB is available."""
    db = get_mongo_db()
    if db is None:
        return None
    return db[name]


def close_mongo():
    """Close the MongoDB client when the application shuts down."""
    global _mongo_client, _mongo_db
    if _mongo_client is not None:
        _mongo_client.close()
    _mongo_client = None
    _mongo_db = None


def _log(logger: Optional[logging.Logger], level: int, message: str, *args):
    if logger:
        logger.log(level, message, *args)
    else:
        logging.log(level, message, *args)

