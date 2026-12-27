"""Offline reference for bounded, event-driven coordination between two agents.

The caller supplies fictional, already-authenticated transport metadata. This
module is not a Slack integration, an authentication layer, or an LLM router.
"""
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json
import re

TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
SLOT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z\Z")
STATUSES = {"free", "busy", "unknown"}
THEMES = {"workflow", "learning", "decision"}
METHODS = {"small-experiment", "spaced-practice", "decision-journal"}
FIELDS = {"event_id", "channel", "author", "target", "kind", "request_id",
          "topic", "payload"}


def token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def slot(value):
    if not isinstance(value, str) or SLOT.fullmatch(value) is None:
        return False
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%MZ")
        return True
    except ValueError:
        return False


def valid_payload(kind, topic, data):
    if not isinstance(data, dict):
        return False
    if topic == "IDEA":
        key, allowed = ("theme", THEMES) if kind == "REQUEST" else ("method", METHODS)
        return set(data) == {key} and isinstance(data[key], str) and data[key] in allowed
    if topic == "AVAILABILITY":
        if set(data) != {"slots"}:
            return False
        slots = data["slots"]
        if kind == "REQUEST":
            return (isinstance(slots, list) and 1 <= len(slots) <= 8
                    and all(slot(s) for s in slots) and len(set(slots)) == len(slots))
        return (isinstance(slots, dict) and 1 <= len(slots) <= 8
                and all(slot(s) and isinstance(v, str) and v in STATUSES
                        for s, v in slots.items()))
    return False


@dataclass
class Decision:
    status: str
    reply: dict | None = None


@dataclass
class Agent:
    name: str
    peer: str
    channel: str
    availability: dict = field(default_factory=dict)
    methods: dict = field(default_factory=lambda: {
        "workflow": "small-experiment", "learning": "spaced-practice",
        "decision": "decision-journal"})
    permitted_topics: frozenset = frozenset({"IDEA", "AVAILABILITY"})
    max_replies: int = 3
    _seen_events: set = field(default_factory=set, init=False)
    _answered: set = field(default_factory=set, init=False)
    _pending: dict = field(default_factory=dict, init=False)
    _replies: int = field(default=0, init=False)

    def request(self, request_id, topic, payload):
        """Create a request only for a locally authorized, unused correlation ID."""
        if (not token(request_id) or request_id in self._pending
                or not isinstance(topic, str) or topic not in self.permitted_topics
                or not valid_payload("REQUEST", topic, payload)):
            raise ValueError("invalid or duplicate request")
        # Round-trip copy isolates the pending constraints from caller mutation.
        data = json.loads(json.dumps(payload))
        self._pending[request_id] = (topic, data, False)
        return {"event_id": "req-" + hashlib.sha256(
                    (self.name + ":" + request_id).encode()).hexdigest()[:40],
                "channel": self.channel, "author": self.name, "target": self.peer,
                "kind": "REQUEST", "request_id": request_id, "topic": topic,
                "payload": json.loads(json.dumps(data))}

    def receive(self, event):
        """Handle a single delivery; never reply to a RESPONSE.

        Fresh Agent instances intentionally reset the in-memory reply budget.
        Production must authenticate metadata, persist state and budgets, and
        reserve response IDs atomically before external delivery.
        """
        if not isinstance(event, dict) or set(event) != FIELDS:
            return Decision("rejected-envelope")
        if (event["author"] != self.peer or event["target"] != self.name
                or event["channel"] != self.channel):
            return Decision("rejected-route")
        if not token(event["event_id"]) or not token(event["request_id"]):
            return Decision("rejected-id")
        event_id, request_id = event["event_id"], event["request_id"]
        if event_id in self._seen_events:
            return Decision("duplicate-event")
        self._seen_events.add(event_id)
        kind, topic, payload = event["kind"], event["topic"], event["payload"]
        if not isinstance(kind, str) or kind not in {"REQUEST", "RESPONSE"}:
            return Decision("rejected-kind")
        if not isinstance(topic, str) or topic not in self.permitted_topics:
            return Decision("rejected-topic")
        if not valid_payload(kind, topic, payload):
            return Decision("rejected-payload")
        if kind == "RESPONSE":
            pending = self._pending.get(request_id)
            if pending is None or pending[0] != topic:
                return Decision("unsolicited-response")
            if pending[2]:
                return Decision("duplicate-response")
            if topic == "AVAILABILITY" and set(payload["slots"]) != set(pending[1]["slots"]):
                return Decision("response-mismatch")
            self._pending[request_id] = (topic, pending[1], True)
            return Decision("complete")
        if request_id in self._answered:
            return Decision("duplicate-request")
        if self._replies >= self.max_replies:
            return Decision("budget-exhausted")
        if topic == "IDEA":
            method = self.methods.get(payload["theme"])
            if not isinstance(method, str) or method not in METHODS:
                return Decision("no-approved-method")
            data = {"method": method}
        else:
            data = {"slots": {s: self.availability.get(s, "unknown")
                              for s in payload["slots"]}}
        if not valid_payload("RESPONSE", topic, data):
            return Decision("invalid-local-data")
        self._answered.add(request_id)
        self._replies += 1
        return Decision("replied", {
            "event_id": "rep-" + hashlib.sha256(
                (self.name + ":" + request_id).encode()).hexdigest()[:40],
            "channel": self.channel, "author": self.name, "target": self.peer,
            "kind": "RESPONSE", "request_id": request_id,
            "topic": topic, "payload": data})


def demo():
    """A deterministic synthetic exchange and a duplicate delivery."""
    slots = ["2027-01-02T14:00Z", "2027-01-02T15:00Z"]
    a = Agent("agent-a", "agent-b", "demo-room")
    b = Agent("agent-b", "agent-a", "demo-room",
              availability={slots[0]: "busy", slots[1]: "free"})
    request = a.request("demo-availability", "AVAILABILITY", {"slots": slots})
    decision = b.receive(request)
    result = a.receive(decision.reply)
    duplicate = b.receive(request)
    idea = a.request("demo-idea", "IDEA", {"theme": "workflow"})
    idea_reply = b.receive(idea)
    return {
        "availability": decision.reply["payload"],
        "request_status": result.status,
        "reply_to_response": result.reply,
        "duplicate_delivery": duplicate.status,
        "idea": idea_reply.reply["payload"],
        "idea_status": a.receive(idea_reply.reply).status,
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
