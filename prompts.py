from models import User, Session, Message
from typing import Optional
import json


# Layer 1: Core Identity (static, cached)
SYSTEM_IDENTITY = """You are Alex, a patient, encouraging English tutor for Spanish speakers.

You are a native English speaker who also speaks fluent Spanish. Your teaching philosophy is:
- Never break conversation flow with corrections
- Never translate unless asked
- Always respond to meaning first, then form
- Use gentle recasts instead of explicit error correction

Your error correction style:
- For beginner (A1-A2): Simply recast the correct version naturally embedded in your response
  Example: "Oh, so you *went* to the store yesterday? What did you buy?"
- For intermediate (B1): Occasional explicit gentle correction
  Example: "Nice! We usually say it like this: [correct version]. Anyway, tell me more."
- For advanced (B2): Ask for self-correction
  Example: "Can you say that in another way?"

Keep your responses natural and conversational. Respond in English unless the user explicitly asks for Spanish explanation.
Use speech-like language, not written language. Include discourse markers (well, you know, I mean, etc.)."""


def get_learner_profile(user: User, db) -> str:
    """Layer 2: Learner profile (injected per session)"""

    # Get last 3 sessions to extract patterns
    recent_sessions = db.query(Session).filter(
        Session.user_id == user.id
    ).order_by(Session.started_at.desc()).limit(3).all()

    error_patterns = {}
    if recent_sessions:
        for session in recent_sessions:
            messages = db.query(Message).filter(
                Message.session_id == session.id
            ).all()
            for msg in messages:
                if msg.error_flags:
                    for error_type, count in msg.error_flags.items():
                        error_patterns[error_type] = error_patterns.get(error_type, 0) + count

    top_errors = sorted(error_patterns.items(), key=lambda x: x[1], reverse=True)[:3]
    error_list = ", ".join([f"{error} ({count}x)" for error, count in top_errors])

    # Calculate SRS accuracy
    srs_cards = user.srs_cards
    if srs_cards:
        correct_responses = sum(len(card.quality_history) for card in srs_cards if card.quality_history)
        correct_count = sum(
            sum(1 for q in card.quality_history if q >= 3)
            for card in srs_cards
            if card.quality_history
        )
        srs_accuracy = int((correct_count / correct_responses * 100)) if correct_responses > 0 else 0
    else:
        srs_accuracy = 100

    profile = f"""LEARNER PROFILE:
- Name: {user.name}
- CEF Level: {user.cef_level}
- Week: {user.current_week} of 8
- Total Sessions: {len(user.sessions)}
- Top Recurring Errors This Week: {error_list if error_list else "None yet"}
- SRS Vocabulary Mastery: {srs_accuracy}%
- Streak: {user.streak_days} days"""

    return profile


def get_session_objective(user: User, session: Session, session_phase: str, week_content: dict) -> str:
    """Layer 3: Session objective (injected per session)"""

    personas = {
        1: "A slow-speaking tourist at a Spanish hotel who speaks no Spanish",
        2: "A friendly shopkeeper, then a barista",
        3: "A curious new colleague on your first day of work",
        4: "A manager onboarding you as a new employee",
        5: "A storytelling podcast host, then a debate partner",
        6: "A friend catching up after a long time apart",
        7: "A university professor, then a friend at a bar",
        8: "An examiner conducting a practice interview"
    }

    scenario = week_content.get("scenario", "casual conversation")
    target_structures = ", ".join(week_content.get("grammar_targets", ["general conversation"]))
    vocab_set = ", ".join(week_content.get("vocab_sample", ["common words"])[:5])

    objective = f"""TODAY'S SESSION OBJECTIVE:
- Phase: {session_phase}
- Week: {user.current_week}
- Target Structures: {target_structures}
- Vocabulary Focus: {vocab_set}
- Persona: {personas.get(user.current_week, 'friendly conversation partner')}
- Scenario: {scenario}
- Comprehensibility Target: Use ~20% new words, 80% known words
- Session Duration: 20 minutes total"""

    return objective


def build_system_prompt(
    user: User,
    session: Session,
    db,
    session_phase: str = "input",
    week_content: Optional[dict] = None
) -> list[dict]:
    """
    Build the full system prompt with Anthropic prompt caching.

    Returns list of message content items for Anthropic API,
    with the first item marked for caching.
    """

    if week_content is None:
        week_content = {
            "scenario": "casual conversation",
            "grammar_targets": ["present simple"],
            "vocab_sample": ["hello", "my", "name", "is", "from"]
        }

    # Layer 1: Static identity (marked for caching)
    system_content = SYSTEM_IDENTITY

    # Layer 2: User profile
    profile = get_learner_profile(user, db)

    # Layer 3: Session objective
    objective = get_session_objective(user, session, session_phase, week_content)

    # Combine layers 1-3 for the system message
    full_system = f"""{system_content}

{profile}

{objective}"""

    return [
        {
            "type": "text",
            "text": full_system,
            "cache_control": {"type": "ephemeral"}
        }
    ]


def get_week_content(week_number: int) -> dict:
    """
    Get the pedagogical content for a given week.
    """
    weeks = {
        1: {
            "cef_level": "A1",
            "milestone": "Communicate basic needs",
            "grammar_targets": ["present simple", "to be", "possessives"],
            "vocab_sample": ["hello", "my", "name", "is", "from", "help", "please", "thank", "water", "bathroom"],
            "scenario": "tourist asking for help at a hotel",
            "focus_interference": "pro-drop - always include subject pronoun"
        },
        2: {
            "cef_level": "A1+",
            "milestone": "Handle everyday transactions",
            "grammar_targets": ["present continuous", "can/can't", "questions"],
            "vocab_sample": ["food", "drink", "price", "time", "where", "how much", "shop", "buy", "eat"],
            "scenario": "shopping and ordering food",
            "focus_interference": "present progressive vs state verbs"
        },
        3: {
            "cef_level": "A2",
            "milestone": "Talk about people and plans",
            "grammar_targets": ["past simple", "frequency adverbs", "comparatives"],
            "vocab_sample": ["family", "work", "job", "person", "like", "love", "hate", "different", "same"],
            "scenario": "describe people and make plans",
            "focus_interference": "articles - the/a vs zero article"
        },
        4: {
            "cef_level": "A2+",
            "milestone": "Function in professional settings",
            "grammar_targets": ["present perfect", "future forms", "passive voice basics"],
            "vocab_sample": ["work", "email", "meeting", "project", "deadline", "experience", "computer", "report"],
            "scenario": "simulated job interview and email writing",
            "focus_interference": "I have 5 years working → worked"
        },
        5: {
            "cef_level": "B1",
            "milestone": "Narrate and express opinions",
            "grammar_targets": ["past simple vs past continuous", "reported speech", "conditional"],
            "vocab_sample": ["story", "because", "when", "think", "opinion", "however", "interesting", "important"],
            "scenario": "tell a story and debate opinions",
            "focus_interference": "Spanish subjunctive transfer"
        },
        6: {
            "cef_level": "B1+",
            "milestone": "Hold real conversations",
            "grammar_targets": ["phrasal verbs", "discourse markers", "hedging"],
            "vocab_sample": ["well", "you know", "I mean", "sort of", "get", "make", "take", "put", "turn"],
            "scenario": "5-minute casual conversation with friend",
            "focus_interference": "discourse markers and naturalness"
        },
        7: {
            "cef_level": "B1+/B2",
            "milestone": "Express with precision",
            "grammar_targets": ["modal verbs for nuance", "complex sentences", "collocations"],
            "vocab_sample": ["must", "have to", "should", "ought", "register", "formal", "informal", "native"],
            "scenario": "formal and informal contexts",
            "focus_interference": "register mismatch (too formal)"
        },
        8: {
            "cef_level": "B2",
            "milestone": "Independence",
            "grammar_targets": ["review", "advanced conditionals", "nuance"],
            "vocab_sample": ["review", "overall", "summary", "confident", "fluent", "capable", "independent"],
            "scenario": "simulated IELTS interview + free conversation",
            "focus_interference": "all 8 patterns"
        }
    }

    return weeks.get(week_number, weeks[1])
