from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.orm import Session as SQLSession
from models import User, Session, Message, Vocabulary, SRSCard, get_db, init_db
from srs import update_srs_card, get_due_cards, create_srs_card_for_vocabulary, get_xp_for_srs_quality
from prompts import get_week_content, build_system_prompt
from datetime import datetime
import os

app = FastAPI(title="FluentFast API")

init_db()


class UserCreate(BaseModel):
    email: str
    name: str


class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    cef_level: str
    current_week: int
    streak_days: int
    total_xp: int

    class Config:
        from_attributes = True


class SessionStartRequest(BaseModel):
    user_id: int
    week_number: int
    session_type: str  # warmup, lesson, conversation, srs_review


class SessionStartResponse(BaseModel):
    session_id: int
    user: UserResponse
    week_content: dict


class MessageCreate(BaseModel):
    role: str  # user, assistant
    content: str
    error_flags: dict = None
    turn_index: int = 0


class SRSReviewRequest(BaseModel):
    user_id: int
    srs_card_id: int
    quality: int  # 0-5


class SRSReviewResponse(BaseModel):
    xp_earned: int
    next_review_at: str
    ease_factor: float


@app.on_event("startup")
async def startup():
    init_db()


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/users/", response_model=UserResponse)
async def create_user(user: UserCreate, db: SQLSession = Depends(get_db)):
    """Create a new user"""
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="User already exists")

    db_user = User(
        email=user.email,
        name=user.name,
        cef_level="A1",
        current_week=1,
        streak_days=0,
        total_xp=0
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@app.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: SQLSession = Depends(get_db)):
    """Get user by ID"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.post("/sessions/start", response_model=SessionStartResponse)
async def start_session(
    req: SessionStartRequest,
    db: SQLSession = Depends(get_db)
):
    """Start a new learning session"""
    user = db.query(User).filter(User.id == req.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    session = Session(
        user_id=user.id,
        week_number=req.week_number,
        session_type=req.session_type,
        started_at=datetime.utcnow()
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    week_content = get_week_content(req.week_number)

    return {
        "session_id": session.id,
        "user": user,
        "week_content": week_content
    }


@app.post("/sessions/{session_id}/end")
async def end_session(
    session_id: int,
    xp_earned: int = 0,
    error_count: int = 0,
    words_spoken: int = 0,
    db: SQLSession = Depends(get_db),
    background_tasks: BackgroundTasks = None
):
    """End a session and update user stats"""
    session = db.query(Session).filter(Session.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    user = session.user
    session.completed_at = datetime.utcnow()
    session.xp_earned = xp_earned
    session.error_count = error_count
    session.words_spoken = words_spoken

    # Update user stats
    user.total_xp += xp_earned
    user.last_session_at = datetime.utcnow()
    user.streak_days += 1

    # Check for level up (rough: 500 XP per level)
    expected_xp = {
        "A1": 500,
        "A1+": 1000,
        "A2": 1500,
        "A2+": 2000,
        "B1": 2500,
        "B1+": 3000,
        "B2": 3500
    }

    db.commit()

    return {
        "session_id": session.id,
        "completed": True,
        "user": user,
        "total_xp": user.total_xp,
        "streak_days": user.streak_days
    }


@app.post("/messages/", response_model=dict)
async def create_message(
    session_id: int,
    message: MessageCreate,
    db: SQLSession = Depends(get_db)
):
    """Save a message to a session"""
    session = db.query(Session).filter(Session.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    db_message = Message(
        session_id=session_id,
        role=message.role,
        content=message.content,
        error_flags=message.error_flags,
        turn_index=message.turn_index
    )
    db.add(db_message)
    db.commit()
    db.refresh(db_message)

    return {
        "message_id": db_message.id,
        "session_id": session_id,
        "role": db_message.role
    }


@app.get("/srs/due/{user_id}")
async def get_due_srs_cards(user_id: int, db: SQLSession = Depends(get_db)):
    """Get SRS cards due for review"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    cards = get_due_cards(user_id, db)
    return {
        "cards_due": len(cards),
        "cards": [
            {
                "id": card.id,
                "word": card.vocabulary.word,
                "definition": card.vocabulary.definition,
                "example": card.vocabulary.example_sentence
            }
            for card in cards[:10]  # Limit to 10 cards per session
        ]
    }


@app.post("/srs/review", response_model=SRSReviewResponse)
async def review_srs_card(
    req: SRSReviewRequest,
    db: SQLSession = Depends(get_db)
):
    """Record an SRS card review"""
    card = db.query(SRSCard).filter(SRSCard.id == req.srs_card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    xp = get_xp_for_srs_quality(req.quality, card.repetitions)
    update_srs_card(card, req.quality)

    db.commit()
    db.refresh(card)

    # Update user XP
    user = db.query(User).filter(User.id == req.user_id).first()
    user.total_xp += xp
    db.commit()

    return {
        "xp_earned": xp,
        "next_review_at": card.next_review_at.isoformat(),
        "ease_factor": card.ease_factor
    }


@app.get("/user/{user_id}/progress")
async def get_user_progress(user_id: int, db: SQLSession = Depends(get_db)):
    """Get user's learning progress"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    sessions = db.query(Session).filter(Session.user_id == user_id).all()
    vocabulary = db.query(Vocabulary).filter(Vocabulary.user_id == user_id).all()
    srs_cards = db.query(SRSCard).filter(SRSCard.user_id == user_id).all()

    # Calculate SRS mastery
    mastered = 0
    if srs_cards:
        for card in srs_cards:
            quality_history = card.quality_history or []
            if len(quality_history) >= 4 and sum(1 for q in quality_history if q >= 4) >= 3:
                mastered += 1

    return {
        "user": user,
        "total_sessions": len(sessions),
        "total_words_learned": len(vocabulary),
        "words_mastered": mastered,
        "current_xp": user.total_xp,
        "streak_days": user.streak_days,
        "cef_level": user.cef_level,
        "current_week": user.current_week
    }


@app.get("/prompts/system/{session_id}")
async def get_system_prompt(session_id: int, db: SQLSession = Depends(get_db)):
    """Get the system prompt for a session (for debugging/admin)"""
    session = db.query(Session).filter(Session.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    user = session.user
    week_content = get_week_content(session.week_number)
    system_content = build_system_prompt(user, session, db, "input", week_content)

    return {
        "session_id": session_id,
        "user_id": user.id,
        "system_prompt": system_content[0]["text"]
    }
