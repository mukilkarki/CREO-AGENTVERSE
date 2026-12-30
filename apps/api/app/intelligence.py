"""Local retrieval, routing and bounded completion reuse for agent chat."""
from collections import Counter, OrderedDict
from hashlib import sha256
import json
import math
import re
from threading import Lock
from time import monotonic

from .providers import Completion

_WORD = re.compile(r"\w+", re.UNICODE)


def words(text: str) -> list[str]:
    return _WORD.findall(text.casefold())


def retrieve(query: str, documents: list[str], count: int) -> list[dict]:
    """Rank overlapping word chunks using TF-IDF cosine similarity."""
    if count <= 0:
        return []
    chunks = []
    for doc_id, document in enumerate(documents, 1):
        tokens = document.split()
        for start in range(0, len(tokens), 150):
            content = " ".join(tokens[start:start + 180])
            if content:
                chunks.append((doc_id, start // 150 + 1, content))
            if start + 180 >= len(tokens):
                break
    query_terms = Counter(words(query))
    if not chunks or not query_terms:
        return []
    terms = [Counter(words(chunk[2])) for chunk in chunks]
    frequency = Counter(term for bag in terms for term in bag)
    idf = {term: math.log((1 + len(terms)) / (1 + n)) + 1 for term, n in frequency.items()}

    def vector(bag):
        return {term: (1 + math.log(n)) * idf.get(term, 1) for term, n in bag.items()}

    q = vector(query_terms)
    q_norm = math.sqrt(sum(v * v for v in q.values()))
    ranked = []
    for chunk, bag in zip(chunks, terms):
        v = vector(bag)
        norm = math.sqrt(sum(x * x for x in v.values()))
        score = sum(value * v.get(term, 0) for term, value in q.items()) / (q_norm * norm) if norm else 0
        if score > 0:
            ranked.append((score, chunk))
    ranked.sort(key=lambda item: (-item[0], item[1][0], item[1][1]))
    return [{"document": doc, "chunk": chunk, "text": content}
            for _, (doc, chunk, content) in ranked[:count]]


def route(default_provider: str, default_model: str, override: str | None,
          message: str, limits) -> tuple[str, str]:
    if override:
        return override, default_model if override == default_provider else ""
    if limits.route_provider and len(message) >= limits.route_min_chars:
        provider = limits.route_provider
        return provider, limits.route_model or (default_model if provider == default_provider else "")
    return default_provider, default_model


def completion_key(parts: list) -> str:
    encoded = json.dumps(parts, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(encoded.encode()).hexdigest()


class CompletionCache:
    """Per-process TTL/LRU cache. Values disappear on restart."""
    def __init__(self, capacity: int = 256, clock=monotonic):
        self.capacity = capacity
        self.clock = clock
        self.entries = OrderedDict()
        self.lock = Lock()

    def get(self, key: str) -> Completion | None:
        with self.lock:
            item = self.entries.get(key)
            if item is None:
                return None
            expires, value = item
            if self.clock() >= expires:
                del self.entries[key]
                return None
            self.entries.move_to_end(key)
            return value

    def put(self, key: str, value: Completion, seconds: int) -> None:
        if seconds <= 0 or self.capacity <= 0:
            return
        with self.lock:
            self.entries[key] = (self.clock() + seconds, value)
            self.entries.move_to_end(key)
            while len(self.entries) > self.capacity:
                self.entries.popitem(last=False)


completion_cache = CompletionCache()


def evaluate_answer(answer: str, expected_phrases: list[str]) -> dict:
    """Deterministic phrase coverage for regression fixtures."""
    folded = answer.casefold()
    matches = [phrase for phrase in expected_phrases if phrase.casefold() in folded]
    return {"matched": len(matches), "total": len(expected_phrases),
            "score": len(matches) / len(expected_phrases) if expected_phrases else 1.0}
