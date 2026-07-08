from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class ToolCall:
    call_id: str
    tool_name: str
    tool_input: dict = field(default_factory=dict)
    tool_output: str = ""
    status: str = "running"  # running | done | error


@dataclass
class Message:
    role: str  # "user" | "assistant"
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    tool_calls: list[dict] | None = None

    def to_dict(self) -> dict:
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
            "tool_calls": self.tool_calls,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        return cls(
            role=data["role"],
            content=data["content"],
            timestamp=data.get("timestamp", datetime.now(timezone.utc).isoformat()),
            tool_calls=data.get("tool_calls"),
        )
