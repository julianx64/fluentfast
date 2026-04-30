from datetime import datetime, timedelta
from models import SRSCard, Vocabulary


def calculate_srs_interval(quality: int, srs_card: SRSCard) -> tuple[int, float]:
    """
    SuperMemo 2 algorithm implementation.

    Args:
        quality: User's quality score (0-5)
            5: perfect response
            4: correct response after some hesitation
            3: correct response with serious difficulty
            2: incorrect response; correct one easily recalled
            1: incorrect response; correct one with difficulty
            0: completely forgotten
        srs_card: The SRS card to update

    Returns:
        (interval_days, new_ease_factor)
    """

    if quality < 3:
        interval = 1
        ease_factor = max(1.3, srs_card.ease_factor - 0.2)
        repetitions = 1
    else:
        ease_factor = srs_card.ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        ease_factor = max(1.3, ease_factor)

        if srs_card.repetitions == 0:
            interval = 1
        elif srs_card.repetitions == 1:
            interval = 3
        else:
            interval = int(srs_card.interval_days * ease_factor)

        repetitions = srs_card.repetitions + 1

    return interval, ease_factor


def update_srs_card(srs_card: SRSCard, quality: int):
    """
    Update an SRS card based on the user's response quality.

    Args:
        srs_card: The SRS card to update
        quality: Quality score (0-5)
    """
    interval, ease_factor = calculate_srs_interval(quality, srs_card)

    srs_card.ease_factor = ease_factor
    srs_card.interval_days = interval
    srs_card.repetitions = srs_card.repetitions + 1
    srs_card.last_reviewed_at = datetime.utcnow()
    srs_card.next_review_at = datetime.utcnow() + timedelta(days=interval)

    quality_history = srs_card.quality_history or []
    if not isinstance(quality_history, list):
        quality_history = []
    quality_history.append(quality)
    srs_card.quality_history = quality_history


def get_due_cards(user_id: int, db) -> list[SRSCard]:
    """
    Get all SRS cards that are due for review today.
    """
    now = datetime.utcnow()
    cards = db.query(SRSCard).filter(
        SRSCard.user_id == user_id,
        SRSCard.next_review_at <= now
    ).all()
    return cards


def create_srs_card_for_vocabulary(user_id: int, vocab_id: int, db):
    """
    Create a new SRS card for a vocabulary item.
    """
    card = SRSCard(
        user_id=user_id,
        vocab_id=vocab_id,
        ease_factor=2.5,
        interval_days=1,
        repetitions=0,
        next_review_at=datetime.utcnow()
    )
    db.add(card)
    db.commit()
    return card


def get_xp_for_srs_quality(quality: int, repetitions: int) -> int:
    """
    Calculate XP awarded based on SRS response quality.

    Variable reward schedule:
    - First correct in a streak: 5 XP
    - Subsequent correct: 10, 20, 50 (then resets on wrong)
    """
    if quality < 3:
        return 0

    streak_xp = [5, 10, 20, 50]
    idx = min(repetitions % 4, len(streak_xp) - 1)
    return streak_xp[idx]
