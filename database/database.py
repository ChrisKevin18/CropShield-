from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config.config import DATABASE_URL, RUNTIME


class Base(DeclarativeBase):
    pass


def database_engine(url=DATABASE_URL):
    backend = make_url(url).get_backend_name()
    engine = create_engine(url, connect_args={"check_same_thread": False, "timeout": 15} if backend == "sqlite" else {})
    if backend == "sqlite":
        @event.listens_for(engine, "connect")
        def sqlite_settings(connection, _):
            connection.execute("PRAGMA foreign_keys = ON")
    return engine


def session_factory(engine=None):
    if engine is None:
        RUNTIME.mkdir(parents=True, exist_ok=True)
        engine = database_engine()
    return sessionmaker(bind=engine, expire_on_commit=False)


def initialize(factory):
    from database import models  # register table metadata

    Base.metadata.create_all(factory.kw["bind"])
