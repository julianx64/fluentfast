from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text, JSON, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import os

database_url = os.environ.get("DATABASE_URL", "sqlite:///fluentfast.db")
if database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)

engine = create_engine(database_url, echo=False)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    name = Column(String)
    cef_level = Column(String, default="A1")  # A1, A1+, A2, A2+, B1, B1+, B2
    current_week = Column(Integer, default=1)
    streak_days = Column(Integer, default=0)
    total_xp = Column(Integer, default=0)
    last_session_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    fcm_token = Column(String, nullable=True)

    sessions = relationship("Session", back_populates="user")
    vocabulary = relationship("Vocabulary", back_populates="user")
    srs_cards = relationship("SRSCard", back_populates="user")


class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    week_number = Column(Integer)
    session_type = Column(String)  # warmup, lesson, conversation, srs_review
    xp_earned = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    words_spoken = Column(Integer, default=0)
    phase_completed = Column(String, nullable=True)  # warmup, input, output, exercise, srs

    user = relationship("User", back_populates="sessions")
    messages = relationship("Message", back_populates="session")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), index=True)
    role = Column(String)  # user, assistant
    content = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    error_flags = Column(JSON, nullable=True)  # {error_type: count}
    turn_index = Column(Integer)

    session = relationship("Session", back_populates="messages")


class Vocabulary(Base):
    __tablename__ = "vocabulary"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    word = Column(String, index=True)
    definition = Column(String)
    example_sentence = Column(String)
    cef_level = Column(String)  # A1, A2, B1, B2
    category = Column(String)  # food, travel, work, people, etc.
    first_seen_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="vocabulary")
    srs_cards = relationship("SRSCard", back_populates="vocabulary")


class SRSCard(Base):
    __tablename__ = "srs_cards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    vocab_id = Column(Integer, ForeignKey("vocabulary.id"), index=True)
    ease_factor = Column(Float, default=2.5)  # SM-2 ease factor
    interval_days = Column(Integer, default=1)
    repetitions = Column(Integer, default=0)
    last_reviewed_at = Column(DateTime, nullable=True)
    next_review_at = Column(DateTime, default=datetime.utcnow)
    quality_history = Column(JSON, default=[])  # [0-5, 0-5, ...]

    user = relationship("User", back_populates="srs_cards")
    vocabulary = relationship("Vocabulary", back_populates="srs_cards")


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
