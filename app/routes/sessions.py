from flask import Blueprint, current_app, jsonify, request

from app.services.session_manager import SessionManager

sessions_bp = Blueprint("sessions", __name__)


def _get_manager() -> SessionManager:
    return SessionManager(current_app.config["DATA_DIR"])


@sessions_bp.route("/sessions", methods=["GET"])
def list_sessions():
    """Return all sessions as a summary list."""
    mgr = _get_manager()
    sessions = mgr.list_sessions()
    return jsonify({"sessions": sessions})


@sessions_bp.route("/sessions", methods=["POST"])
def create_session():
    """Create a new empty session."""
    data = request.get_json(silent=True) or {}
    title = data.get("title", "新对话")
    mgr = _get_manager()
    session = mgr.create_session(title=title)
    return jsonify(session), 201


@sessions_bp.route("/sessions/<session_id>", methods=["GET"])
def get_session(session_id):
    """Return full session data including messages."""
    mgr = _get_manager()
    session = mgr.get_session(session_id)
    if session is None:
        return jsonify({"error": "Session not found"}), 404
    return jsonify(session)


@sessions_bp.route("/sessions/<session_id>", methods=["DELETE"])
def delete_session(session_id):
    """Delete a session and its data file."""
    mgr = _get_manager()
    deleted = mgr.delete_session(session_id)
    if not deleted:
        return jsonify({"error": "Session not found"}), 404
    return jsonify({"success": True})


@sessions_bp.route("/sessions/<session_id>/title", methods=["PATCH"])
def update_title(session_id):
    """Update session title."""
    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    if not title:
        return jsonify({"error": "Title is required"}), 400

    mgr = _get_manager()
    updated = mgr.update_title(session_id, title)
    if not updated:
        return jsonify({"error": "Session not found"}), 404
    return jsonify({"success": True, "title": title})
