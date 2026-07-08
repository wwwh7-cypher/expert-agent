from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.models.message import Message


@dataclass
class Session:
    id: str
    title: str = "新对话"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    messages: list[Message] = field(default_factory=list)

    def to_dict(self, include_messages: bool = True) -> dict:
        result = {
            "id": self.id,
            "title": self.title,
            "created_at": self.created_at,
        }
        if include_messages:
            result["messages"] = [m.to_dict() for m in self.messages]
        else:
            result["message_count"] = len(self.messages)
        return result

    @classmethod
    def from_dict(cls, data: dict) -> "Session":
        messages = [Message.from_dict(m) for m in data.get("messages", [])]
        return cls(
            id=data["id"],
            title=data.get("title", "新对话"),
            created_at=data.get("created_at", datetime.now(timezone.utc).isoformat()),
            messages=messages,
        )
