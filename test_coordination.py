import copy
import unittest
from coordination import Agent, demo

SLOTS = ["2027-01-02T14:00Z", "2027-01-02T15:00Z"]


class CoordinationTests(unittest.TestCase):
    def setUp(self):
        self.a = Agent("a", "b", "demo")
        self.b = Agent("b", "a", "demo", availability={SLOTS[0]: "busy"})
        self.request = self.a.request("case-1", "AVAILABILITY", {"slots": SLOTS})

    def test_closed_exchange(self):
        result = self.b.receive(self.request)
        self.assertEqual(result.status, "replied")
        self.assertEqual(result.reply["payload"]["slots"],
                         {SLOTS[0]: "busy", SLOTS[1]: "unknown"})
        final = self.a.receive(result.reply)
        self.assertEqual(final.status, "complete")
        self.assertIsNone(final.reply)

    def test_duplicate_event(self):
        self.b.receive(self.request)
        self.assertEqual(self.b.receive(self.request).status, "duplicate-event")

    def test_duplicate_request_new_event(self):
        self.b.receive(self.request)
        duplicate = dict(self.request, event_id="other-delivery")
        decision = self.b.receive(duplicate)
        self.assertEqual(decision.status, "duplicate-request")
        self.assertIsNone(decision.reply)

    def test_wrong_route(self):
        for changed in [{"author": "unknown"}, {"channel": "other"}, {"target": "other"}]:
            with self.subTest(changed=changed):
                self.assertEqual(self.b.receive(dict(self.request, **changed)).status,
                                 "rejected-route")

    def test_unapproved_topic(self):
        self.assertEqual(self.b.receive(dict(self.request, topic="PURCHASE")).status,
                         "rejected-topic")

    def test_invalid_local_request_topic(self):
        with self.assertRaises(ValueError):
            self.a.request("bad", [], {})

    def test_owner_disabled_topic(self):
        agent = Agent("b", "a", "demo", permitted_topics=frozenset({"IDEA"}))
        self.assertEqual(agent.receive(self.request).status, "rejected-topic")

    def test_private_extra_field_rejected(self):
        event = dict(self.request, payload={"slots": SLOTS, "private_notes": "fiction"})
        self.assertEqual(self.b.receive(event).status, "rejected-payload")

    def test_invalid_calendar_date_rejected(self):
        event = dict(self.request, payload={"slots": ["2027-02-31T14:00Z"]})
        self.assertEqual(self.b.receive(event).status, "rejected-payload")

    def test_nonstring_topic_rejected(self):
        self.assertEqual(self.b.receive(dict(self.request, topic=[])).status,
                         "rejected-topic")

    def test_unknown_status_not_sent(self):
        self.b.availability[SLOTS[0]] = "private event title"
        self.assertEqual(self.b.receive(self.request).status, "invalid-local-data")

    def test_unexpected_slot_in_response(self):
        reply = self.b.receive(self.request).reply
        reply["payload"]["slots"]["2027-01-02T16:00Z"] = "free"
        self.assertEqual(self.a.receive(reply).status, "response-mismatch")

    def test_unsolicited_response(self):
        reply = self.b.receive(self.request).reply
        self.assertEqual(self.a.receive(dict(reply, request_id="unknown")).status,
                         "unsolicited-response")

    def test_duplicate_response_new_event(self):
        reply = self.b.receive(self.request).reply
        self.a.receive(reply)
        duplicate = self.a.receive(dict(reply, event_id="duplicate-reply"))
        self.assertEqual(duplicate.status, "duplicate-response")
        self.assertIsNone(duplicate.reply)

    def test_bounded_replies(self):
        agent = Agent("b", "a", "demo", max_replies=1)
        agent.receive(self.request)
        other = self.a.request("case-2", "IDEA", {"theme": "learning"})
        self.assertEqual(agent.receive(other).status, "budget-exhausted")

    def test_idea_exchange(self):
        request = self.a.request("case-2", "IDEA", {"theme": "decision"})
        reply = self.b.receive(request).reply
        self.assertEqual(reply["payload"], {"method": "decision-journal"})
        self.assertEqual(self.a.receive(reply).status, "complete")

    def test_request_constraints_not_mutable(self):
        event = copy.deepcopy(self.request)
        self.request["payload"]["slots"].append("2027-01-02T16:00Z")
        reply = self.b.receive(event).reply
        self.assertEqual(self.a.receive(reply).status, "complete")

    def test_demo(self):
        result = demo()
        self.assertEqual(result["request_status"], "complete")
        self.assertIsNone(result["reply_to_response"])
        self.assertEqual(result["duplicate_delivery"], "duplicate-event")


if __name__ == "__main__":
    unittest.main()
