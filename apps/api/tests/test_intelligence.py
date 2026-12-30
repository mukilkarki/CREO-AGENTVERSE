from types import SimpleNamespace

from app.intelligence import (CompletionCache, completion_key, evaluate_answer,
                              retrieve, route)
from app.providers import Completion


def test_retrieval_ranks_matching_chunks_and_skips_empty_queries():
    docs = ["Oranges grow in warm climates.", "PostgreSQL supports relational databases."]
    assert retrieve("relational databases", docs, 1)[0]["document"] == 2
    assert retrieve("", docs, 3) == []
    assert retrieve("unrelated", docs, 3) == []
    assert retrieve("oranges", docs, 0) == []


def test_retrieval_chunks_long_documents():
    docs = [" ".join(["word"] * 180 + ["galaxy"] * 50)]
    assert retrieve("galaxy", docs, 2)[0]["chunk"] == 2


def test_route_override_and_threshold():
    limits = SimpleNamespace(route_provider="groq", route_model="fast", route_min_chars=5)
    assert route("gemini", "base", None, "hello", limits) == ("groq", "fast")
    assert route("gemini", "base", None, "hi", limits) == ("gemini", "base")
    assert route("gemini", "base", "custom", "hello", limits) == ("custom", "")


def test_cache_expiry_and_eviction():
    time = [0]
    cache = CompletionCache(capacity=1, clock=lambda: time[0])
    result = Completion("answer", "model", 2, 3)
    cache.put("a", result, 5)
    assert cache.get("a") == result
    cache.put("b", result, 5)
    assert cache.get("a") is None
    time[0] = 5
    assert cache.get("b") is None


def test_keys_include_user_and_prompt_and_eval_is_deterministic():
    assert completion_key(["a", "hello"]) != completion_key(["b", "hello"])
    assert completion_key(["a", "hello"]) != completion_key(["a", "hi"])
    assert evaluate_answer("The answer is BLUE", ["blue", "red"])["score"] == 0.5
