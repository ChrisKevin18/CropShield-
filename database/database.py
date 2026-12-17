from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config.config import DATABASE_URL, RUNTIME


class Base(DeclarativeBase):
    pass


def database_engine(url=DATABASE_URL):
    target = make_url(url)
    if target.drivername in ("postgres", "postgresql"):
        target = target.set(drivername="postgresql+psycopg")
    backend = target.get_backend_name()
    options = ({"connect_args":{"check_same_thread":False,"timeout":15}} if backend == "sqlite"
               else {"pool_pre_ping":True,"pool_size":2,"max_overflow":1,
                     "pool_timeout":8,"connect_args":{"connect_timeout":5}})
    engine = create_engine(target, **options)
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
