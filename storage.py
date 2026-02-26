from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

Base = declarative_base()


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True)

    source = Column(String(300), nullable=False)
    title = Column(String(600), nullable=False)
    link = Column(String(1200), nullable=False)
    published = Column(DateTime, nullable=True)
    summary = Column(Text, nullable=True)

    watchlist = Column(String(200), nullable=False)

    # ✅ NEW FIELD (comma-separated companies)
    companies = Column(Text, nullable=True)

    confidence = Column(Float, nullable=True)
    reason = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("link", name="uq_link"),)


def get_session(db_url: str):
    engine = create_engine(
        db_url,
        future=True,
        connect_args={"check_same_thread": False}
        if db_url.startswith("sqlite")
        else {},
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)()
