import os
import json
import anthropic
from flask import Flask, render_template, request, Response, stream_with_context
from flask_cors import CORS
from functools import wraps
from models import SessionLocal, User, Session, init_db
from prompts import build_system_prompt, get_week_content
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes
init_db()

if not os.environ.get("ANTHROPIC_API_KEY"):
    print("⚠️  AVISO: La variable ANTHROPIC_API_KEY no está configurada.")

client = anthropic.Anthropic()


def auth_required(f):
    """Decorator to require user_id in request"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = request.json.get("user_id") if request.is_json else request.args.get("user_id")
        if not user_id:
            return {"error": "user_id required"}, 401

        db = SessionLocal()
        user = db.query(User).filter(User.id == user_id).first()
        db.close()

        if not user:
            return {"error": "user not found"}, 404

        return f(*args, **kwargs)
    return decorated_function


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
@auth_required
def chat():
    """
    Chat endpoint with SSE streaming.

    Request body:
    {
        "user_id": 1,
        "session_id": 123,
        "messages": [{"role": "user", "content": "Hello"}],
        "system_prompt": "You are a tutor..." (optional, will be generated if not provided)
    }
    """
    data = request.json
    messages = data.get("messages", [])
    user_id = data.get("user_id")
    session_id = data.get("session_id")
    custom_system = data.get("system_prompt")

    if not messages:
        return {"error": "No hay mensajes"}, 400

    db = SessionLocal()

    try:
        user = db.query(User).filter(User.id == user_id).first()
        session = None
        if session_id:
            session = db.query(Session).filter(Session.id == session_id).first()

        # Generate system prompt if not provided
        if custom_system:
            system_prompt = custom_system
        elif session:
            week_content = get_week_content(session.week_number)
            system_content = build_system_prompt(user, session, db, "input", week_content)
            system_prompt = system_content[0]["text"]
        else:
            system_prompt = "You are a helpful English tutor for Spanish speakers."

        def generate():
            try:
                with client.messages.stream(
                    model="claude-sonnet-4-6",
                    max_tokens=2048,
                    system=system_prompt,
                    messages=messages,
                ) as stream:
                    for text in stream.text_stream:
                        yield f"data: {json.dumps({'text': text})}\n\n"
                yield "data: [DONE]\n\n"
            except anthropic.AuthenticationError:
                yield f"data: {json.dumps({'error': 'API key inválida. Revisa tu ANTHROPIC_API_KEY.'})}\n\n"
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"

        return Response(
            stream_with_context(generate()),
            mimetype="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    finally:
        db.close()


@app.route("/chat/placement", methods=["POST"])
@auth_required
def placement_test():
    """
    Placement test endpoint.
    Detects user's English level through conversation.

    Request body:
    {
        "user_id": 1,
        "messages": [{"role": "user", "content": "Hello"}]
    }
    """
    data = request.json
    messages = data.get("messages", [])
    user_id = data.get("user_id")

    if not messages:
        return {"error": "No hay mensajes"}, 400

    db = SessionLocal()

    try:
        user = db.query(User).filter(User.id == user_id).first()

        placement_system = """You are an English level assessor. You are assessing a Spanish speaker's English level.

Start the conversation easily and gradually probe upward. After 8-12 exchanges, assess the learner's CEF level and end with JSON.

Internally score each response on a 0-10 scale (0=no English, 10=native fluency).

When you reach your assessment, end your response with:
```json
{"estimated_level": "A1", "score": 3.5, "reasoning": "..."}
```

Keep responses natural and encouraging. Never explicitly explain what you're doing."""

        def generate():
            try:
                with client.messages.stream(
                    model="claude-sonnet-4-6",
                    max_tokens=1024,
                    system=placement_system,
                    messages=messages,
                ) as stream:
                    for text in stream.text_stream:
                        yield f"data: {json.dumps({'text': text})}\n\n"
                yield "data: [DONE]\n\n"
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"

        return Response(
            stream_with_context(generate()),
            mimetype="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    finally:
        db.close()


if __name__ == "__main__":
    print("🚀 Abriendo en http://localhost:5000")
    print("🎯 API: http://localhost:5000/chat (POST)")
    print("🎯 Placement: http://localhost:5000/chat/placement (POST)")
    app.run(debug=False, port=5000)
