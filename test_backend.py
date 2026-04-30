#!/usr/bin/env python3
"""Quick test script for the FluentFast backend."""
import sys
from models import init_db, SessionLocal, User, Session, Vocabulary, SRSCard
from prompts import build_system_prompt, get_week_content
from srs import get_due_cards

def test_backend():
    print("[TEST] Testing FluentFast Backend")
    print("=" * 50)

    print("\n[1/7] Initializing database...")
    try:
        init_db()
        print("[OK] Database initialized")
    except Exception as e:
        print(f"[FAIL] {e}")
        return False

    print("\n[2/7] Creating test user...")
    db = SessionLocal()
    try:
        test_user = User(
            email="test@fluentfast.com",
            name="Test User",
            cef_level="A1",
            current_week=1,
            streak_days=0,
            total_xp=0
        )
        db.add(test_user)
        db.commit()
        user_id = test_user.id
        print(f"[OK] User created (ID: {user_id})")
    except Exception as e:
        print(f"[FAIL] {e}")
        db.rollback()
        return False

    print("\n[3/7] Creating test session...")
    try:
        session = Session(
            user_id=user_id,
            week_number=1,
            session_type="lesson"
        )
        db.add(session)
        db.commit()
        session_id = session.id
        print(f"[OK] Session created (ID: {session_id})")
    except Exception as e:
        print(f"[FAIL] {e}")
        db.rollback()
        return False

    print("\n[4/7] Loading week content...")
    try:
        week_content = get_week_content(1)
        print(f"[OK] Week 1 loaded")
        print(f"     Level: {week_content['cef_level']}")
        print(f"     Milestone: {week_content['milestone']}")
    except Exception as e:
        print(f"[FAIL] {e}")
        return False

    print("\n[5/7] Building system prompt...")
    try:
        user = db.query(User).filter(User.id == user_id).first()
        session_obj = db.query(Session).filter(Session.id == session_id).first()
        prompt_content = build_system_prompt(user, session_obj, db, "input", week_content)
        prompt_text = prompt_content[0]["text"]
        print(f"[OK] System prompt built ({len(prompt_text)} chars)")
    except Exception as e:
        print(f"[FAIL] {e}")
        return False

    print("\n[6/7] Testing vocabulary and SRS...")
    try:
        vocab = Vocabulary(
            user_id=user_id,
            word="hello",
            definition="A greeting expression",
            example_sentence="Hello, how are you?",
            cef_level="A1",
            category="greetings"
        )
        db.add(vocab)
        db.commit()
        vocab_id = vocab.id

        srs_card = SRSCard(user_id=user_id, vocab_id=vocab_id)
        db.add(srs_card)
        db.commit()

        due_cards = get_due_cards(user_id, db)
        print(f"[OK] Vocabulary and SRS working")
        print(f"     Cards due today: {len(due_cards)}")
    except Exception as e:
        print(f"[FAIL] {e}")
        db.rollback()
        return False

    print("\n[7/7] Cleaning up test data...")
    try:
        db.query(SRSCard).filter(SRSCard.user_id == user_id).delete()
        db.query(Vocabulary).filter(Vocabulary.user_id == user_id).delete()
        db.query(Session).filter(Session.user_id == user_id).delete()
        db.query(User).filter(User.id == user_id).delete()
        db.commit()
        print("[OK] Test data cleaned up")
    except Exception as e:
        print(f"[FAIL] {e}")
        db.rollback()
        return False
    finally:
        db.close()

    print("\n" + "=" * 50)
    print("[SUCCESS] All tests passed!")
    return True

if __name__ == "__main__":
    success = test_backend()
    sys.exit(0 if success else 1)
