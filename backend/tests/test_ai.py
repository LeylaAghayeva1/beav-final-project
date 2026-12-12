"""AI feature tests (FR-11, FR-12). No real network: a fake transport plays the role of OpenRouter.

They show the safety rules from the rubric:
  - a good AI answer is used
  - an answer that breaks our rules (invented item, bad JSON, personal data) is rejected -> backup rules
  - timeouts / rate limits -> backup rules, and the fallback is counted for monitoring
  - personal data is removed before sending
"""
import json

import httpx

from app.ai import privacy
from app.ai.client import OpenRouterClient
from app.monitoring import metrics
from app.services import ai_service

PROFILE = {"interests": ["animals"], "skills": ["english"], "city": "Baku"}
CANDIDATES = [
    {"type": "form", "id": 1, "title": "Beach cleanup", "tags": ["environment"], "location": "Baku", "description": ""},
    {"type": "form", "id": 2, "title": "Dog walkers", "tags": ["animals"], "location": "Sumqayit", "description": ""},
    {"type": "group", "id": 7, "name": "Paws Friends", "tags": ["animals"], "location": "", "description": ""},
]


def fake_openrouter(content: str | None = None, status: int = 200, error: Exception | None = None):
    """A client whose 'network' returns the given model answer (or error)."""
    sent = {}

    def handler(request: httpx.Request):
        sent["body"] = json.loads(request.content)
        sent["headers"] = request.headers
        if error:
            raise error
        return httpx.Response(status, json={"model": "nvidia/nemotron-3.5-super-vl:free",
                                            "choices": [{"message": {"content": content}}]})

    client = OpenRouterClient(api_key="test-key", base_url="https://openrouter.test/api/v1",
                              model="nvidia/nemotron-3.5-super-vl:free", transport=httpx.MockTransport(handler))
    return client, sent


def test_good_answer_is_used_and_request_is_correct():
    answer = {"items": [{"type": "form", "id": 2, "reason": "You love animals and it fits your weekends."},
                        {"type": "group", "id": 7, "reason": "Meet other animal lovers in this group."}]}
    client, sent = fake_openrouter("```json\n" + json.dumps(answer) + "\n```")  # fences are handled
    result = ai_service.recommend(PROFILE, CANDIDATES, limit=3, client=client)

    assert result["provider"] == "ai" and [i["id"] for i in result["items"]] == [2, 7]
    assert sent["headers"]["authorization"] == "Bearer test-key"
    assert sent["body"]["model"] == "nvidia/nemotron-3.5-super-vl:free"
    assert sent["body"]["reasoning"] == {"effort": "low", "exclude": True}


def test_invented_items_are_removed_and_all_invented_means_fallback():
    answer = {"items": [{"type": "form", "id": 999, "reason": "This form does not exist."},
                        {"type": "form", "id": 2, "reason": "Matches your interest in animals."}]}
    client, _ = fake_openrouter(json.dumps(answer))
    assert [i["id"] for i in ai_service.recommend(PROFILE, CANDIDATES, client=client)["items"]] == [2]

    only_invented = {"items": [{"type": "form", "id": 999, "reason": "Invented item."}]}
    client, _ = fake_openrouter(json.dumps(only_invented))
    result = ai_service.recommend(PROFILE, CANDIDATES, client=client)
    assert result["provider"] == "rules" and result["fallback_reason"] == "invalid_output"
    assert result["items"][0]["id"] in (2, 7)  # backup rules still pick animal items first


def test_bad_json_timeout_and_rate_limit_fall_back():
    for client, reason in [
        (fake_openrouter("Sorry, I can't help with that.")[0], "bad_json"),
        (fake_openrouter(error=httpx.ReadTimeout("slow"))[0], "timeout"),
        (fake_openrouter("{}", status=429)[0], "rate_limited"),
    ]:
        result = ai_service.recommend(PROFILE, CANDIDATES, client=client)
        assert result["provider"] == "rules" and result["fallback_reason"] == reason and result["items"]
    assert metrics.ai_summary_numbers()["fallbacks_last_hour"] >= 3


def test_reason_with_phone_number_is_rejected():
    answer = {"items": [{"type": "form", "id": 2, "reason": "Call the organizer at +994 50 123 45 67."}]}
    client, _ = fake_openrouter(json.dumps(answer))
    assert ai_service.recommend(PROFILE, CANDIDATES, client=client)["provider"] == "rules"


def test_summary_validation_and_numbers_come_from_us():
    form = {"title": "Beach", "description": "", "capacity": 10}
    good = {"overview": "Most volunteers prefer the morning shift and many can bring a car.",
            "preferences": ["Morning shift is the favourite."], "highlights": [], "suggestions": ["Plan carpools."]}
    client, _ = fake_openrouter(json.dumps(good))
    s = ai_service.summarize(form, [], {}, [], [], {"pending": 2, "accepted": 1}, client=client)
    assert s["provider"] == "ai" and s["applications"] == 3 and s["overview"].startswith("Most")

    client, _ = fake_openrouter(json.dumps({"overview": "too short"}))
    s = ai_service.summarize(form, [], {}, [], [], {"pending": 2}, client=client)
    assert s["provider"] == "rules" and s["fallback_reason"] == "invalid_output"


def test_no_api_key_uses_rules_without_calling_anyone():
    result = ai_service.recommend(PROFILE, CANDIDATES)  # tests run with an empty OPENROUTER_API_KEY
    assert result["provider"] == "rules" and result["fallback_reason"] == "ai_disabled"


def test_personal_data_is_scrubbed_before_sending():
    text = "I'm Aylin, call me on +994 50 123 45 67 or aylin@mail.az, insta @aylin_k"
    clean = privacy.scrub(text)
    assert "994" not in clean and "@mail" not in clean and "@aylin_k" not in clean
    assert privacy.safe_profile({"interests": ["a"], "skills": [], "city": "Baku", "bio": "secret",
                                 "display_name": "Aylin"}) == {"interests": ["a"], "skills": [], "city": "Baku"}
