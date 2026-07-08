import json

from flask import Blueprint, Response, current_app, request, stream_with_context

from app.services.session_manager import SessionManager

chat_bp = Blueprint("chat", __name__)


def _get_manager() -> SessionManager:
    return SessionManager(current_app.config["DATA_DIR"])


def _validate_chat_request(data: dict) -> tuple[str, str] | tuple[None, None, str]:
    """Validate the chat request payload. Returns (message, session_id) or (None, None, error)."""
    if not data:
        return None, None, "Request body must be JSON"

    message = (data.get("message") or "").strip()
    session_id = (data.get("session_id") or "").strip()

    if not message:
        return None, None, "Message is required"
    if not session_id:
        return None, None, "session_id is required"
    if len(message) > current_app.config.get("MESSAGE_MAX_LENGTH", 8000):
        return None, None, f"Message exceeds maximum length of {current_app.config['MESSAGE_MAX_LENGTH']} characters"

    return message, session_id, None


@chat_bp.route("/chat/stream", methods=["POST"])
def chat_stream():
    """SSE streaming chat endpoint.

    Accepts JSON: {"session_id": "...", "message": "..."}
    Returns text/event-stream with typed events.
    Uses DeepSeekAgent for LLM inference with optional RAG retrieval.
    """
    data = request.get_json(silent=True)
    if data is None:
        data = request.form.to_dict() if request.form else {}

    message, session_id, error = _validate_chat_request(data)
    if error:
        return Response(
            f"data: {json.dumps({'type': 'error', 'content': error})}\n\n",
            mimetype="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
                "Connection": "keep-alive",
            },
        )

    mgr = _get_manager()

    # Verify session exists
    session = mgr.get_session(session_id)
    if session is None:
        return Response(
            f"data: {json.dumps({'type': 'error', 'content': 'Session not found'})}\n\n",
            mimetype="text/event-stream",
        )

    # Save user message immediately
    mgr.add_message(session_id, "user", message)

    # Build conversation history for context (formatted for LLM API)
    history = session.get("messages", [])
    messages_for_llm = [
        {"role": msg["role"], "content": msg["content"]}
        for msg in history
    ]

    # Get the DeepSeek agent from app context
    agent = current_app.deepseek_agent

    def generate():
        full_content_parts = []

        # Emit thinking events for UI feedback
        yield f"data: {json.dumps({'type': 'thinking_start'})}\n\n"
        yield f"data: {json.dumps({'type': 'thinking_end'})}\n\n"
        yield f"data: {json.dumps({'type': 'text_start'})}\n\n"

        # Stream from DeepSeek agent (sync wrapper around async API)
        for event in agent.stream_sync(messages=messages_for_llm):
            if event.type == "text":
                full_content_parts.append(event.content)
                yield f"data: {json.dumps({'type': 'text', 'content': event.content}, ensure_ascii=False)}\n\n"
            elif event.type == "error":
                yield f"data: {json.dumps({'type': 'error', 'content': event.content}, ensure_ascii=False)}\n\n"
                # Don't save on error — partial content is discarded
                return

        yield f"data: {json.dumps({'type': 'text_end'})}\n\n"

        # Emit done event
        from datetime import datetime, timezone
        done_event = {
            "type": "done",
            "message_id": f"msg_{hash(message) % 1000000:06d}",
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "tool_calls": None,
        }
        yield f"data: {json.dumps(done_event, ensure_ascii=False)}\n\n"

        # Save complete assistant response
        full_content = "".join(full_content_parts)
        if full_content:
            mgr.add_message(session_id, "assistant", full_content)

    response = Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
    )
    response.headers["Cache-Control"] = "no-cache"
    response.headers["X-Accel-Buffering"] = "no"
    response.headers["Connection"] = "keep-alive"
    response.headers["Content-Encoding"] = "identity"
    return response
