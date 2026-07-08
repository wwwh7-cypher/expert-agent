import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from app.models.session import Session
from app.models.message import Message


class SessionManager:
    """JSON-file-based session persistence. Thread-safe via per-file locks."""

    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self._locks: dict[str, Lock] = {}

    def _get_lock(self, session_id: str) -> Lock:
        if session_id not in self._locks:
            self._locks[session_id] = Lock()
        return self._locks[session_id]

    def _session_path(self, session_id: str) -> Path:
        # Sanitize session_id to prevent path traversal
        safe_id = "".join(c for c in session_id if c.isalnum() or c in "-_")
        return self.data_dir / f"{safe_id}.json"

    def list_sessions(self) -> list[dict]:
        sessions = []
        files = sorted(
            self.data_dir.glob("*.json"),
            key=os.path.getmtime,
            reverse=True,
        )
        for f in files:
            try:
                with open(f, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                sessions.append(
                    {
                        "id": data["id"],
                        "title": data.get("title", "新对话"),
                        "created_at": data["created_at"],
                        "message_count": len(data.get("messages", [])),
                    }
                )
            except (json.JSONDecodeError, KeyError):
                continue
        return sessions

    def create_session(self, title: str = "新对话") -> dict:
        session_id = uuid.uuid4().hex[:12]
        session = Session(id=session_id, title=title)
        with self._get_lock(session_id):
            with open(self._session_path(session_id), "w", encoding="utf-8") as f:
                json.dump(session.to_dict(), f, indent=2, ensure_ascii=False)
        return session.to_dict(include_messages=True)

    def get_session(self, session_id: str) -> dict | None:
        path = self._session_path(session_id)
        if not path.exists():
            return None
        with self._get_lock(session_id):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        return data

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        tool_calls: list[dict] | None = None,
    ) -> dict | None:
        path = self._session_path(session_id)
        if not path.exists():
            return None

        message = Message(role=role, content=content, tool_calls=tool_calls)

        with self._get_lock(session_id):
            with open(path, "r", encoding="utf-8") as f:
                session_data = json.load(f)

            # Auto-title from first user message
            if role == "user" and session_data.get("title") == "新对话":
                title = content[:80].replace("\n", " ")
                session_data["title"] = title

            session_data.setdefault("messages", []).append(message.to_dict())

            # Trim old messages if over limit
            from flask import current_app

            max_msgs = current_app.config.get("MAX_MESSAGES_PER_SESSION", 500)
            if len(session_data["messages"]) > max_msgs:
                session_data["messages"] = session_data["messages"][-max_msgs:]

            with open(path, "w", encoding="utf-8") as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)

        return message.to_dict()

    def update_title(self, session_id: str, title: str) -> bool:
        path = self._session_path(session_id)
        if not path.exists():
            return False
        with self._get_lock(session_id):
            with open(path, "r", encoding="utf-8") as f:
                session_data = json.load(f)
            session_data["title"] = title[:100]
            with open(path, "w", encoding="utf-8") as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
        return True

    def delete_session(self, session_id: str) -> bool:
        path = self._session_path(session_id)
        if not path.exists():
            return False
        with self._get_lock(session_id):
            os.remove(path)
        self._locks.pop(session_id, None)
        return True
