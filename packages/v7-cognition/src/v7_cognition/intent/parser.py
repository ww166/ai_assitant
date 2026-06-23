"""v7 Intent 三层理解(语义 / 语用 / 对话)。"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class IntentCategory(str, Enum):
    """意图分类。"""

    QUERY = "query"
    COMMAND = "command"
    CLARIFICATION = "clarification"
    CONVERSATION = "conversation"
    UNKNOWN = "unknown"


class Sentiment(str, Enum):
    """情感。"""

    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    FRUSTRATED = "frustrated"


@dataclass
class ParsedIntent:
    """语义层解析结果。"""

    category: IntentCategory
    keywords: list[str]
    entities: list[str]
    sentiment: Sentiment
    confidence: float
    raw_text: str


class IntentParser:
    """语义层 Intent Parser。

    简化规则:基于关键词识别意图类别和情感。
    生产环境应使用 LLM-based classification。
    """

    COMMAND_KEYWORDS = {"do", "run", "execute", "make", "create", "delete", "write", "fix"}
    QUERY_KEYWORDS = {"what", "how", "why", "when", "where", "explain", "describe"}
    CLARIFICATION_KEYWORDS = {"why", "what", "explain", "?"}
    POSITIVE_WORDS = {"good", "great", "thanks", "thank", "perfect", "excellent", "awesome"}
    NEGATIVE_WORDS = {"bad", "wrong", "terrible", "broken", "useless", "hate"}
    FRUSTRATED_WORDS = {"why", "still", "again", "useless", "stupid"}

    def parse(self, text: str) -> ParsedIntent:
        """解析意图。"""
        # 词形归一化:剥离标点
        import re
        normalized = re.sub(r"[^\w\s]", " ", text.lower())
        words = set(normalized.split())
        category = self._classify(words, text)
        sentiment = self._sentiment(words)
        return ParsedIntent(
            category=category,
            keywords=list(words)[:20],
            entities=[],
            sentiment=sentiment,
            confidence=0.6,
            raw_text=text,
        )

    def _classify(self, words: set[str], text: str) -> IntentCategory:
        if words & self.COMMAND_KEYWORDS:
            return IntentCategory.COMMAND
        if words & self.QUERY_KEYWORDS or text.strip().endswith("?"):
            return IntentCategory.QUERY
        if words & self.CLARIFICATION_KEYWORDS:
            return IntentCategory.CLARIFICATION
        return IntentCategory.UNKNOWN

    def _sentiment(self, words: set[str]) -> Sentiment:
        if words & self.FRUSTRATED_WORDS:
            return Sentiment.FRUSTRATED
        if words & self.POSITIVE_WORDS:
            return Sentiment.POSITIVE
        if words & self.NEGATIVE_WORDS:
            return Sentiment.NEGATIVE
        return Sentiment.NEUTRAL


__all__ = ["IntentParser", "ParsedIntent", "IntentCategory", "Sentiment"]