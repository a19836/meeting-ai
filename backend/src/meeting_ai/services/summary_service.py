from __future__ import annotations

import json
import os
import re
from urllib import error, request

from meeting_ai.config import Config
from meeting_ai.shared.log.logger import logger


class MeetingSummaryService:
    """Generate a short AI summary from transcript segments."""

    def __init__(self, config_provider=Config):
        self.config_provider = config_provider

    def _config_get(self, key_path, default=None):
        return self.config_provider.get(key_path, default)

    @staticmethod
    def _clean_text(value):
        return " ".join(str(value or "").split()).strip()

    def _to_sentence(self, text):
        sentence = self._clean_text(text)
        if not sentence:
            return ""
        if sentence[-1] not in ".!?":
            sentence += "."
        return sentence

    def _segment_sentences(self, segments):
        sentences = []
        for segment in segments or []:
            text = self._to_sentence(segment.get("text", ""))
            if text:
                sentences.append(text)

        return sentences

    def _build_transcript_text(self, segments):
        lines = self._segment_sentences(segments)
        if not lines:
            return ""

        max_input_chars = int(self._config_get("summary.max_input_chars", 12000))
        transcript_text = "\n".join(lines).strip()
        return transcript_text[:max_input_chars].strip()

    def _extract_response_text(self, payload):
        choices = payload.get("choices") or []
        if not choices:
            return ""

        first = choices[0] or {}
        message = first.get("message") or {}
        text = message.get("content") or first.get("text") or ""

        if isinstance(text, list):
            parts = []
            for item in text:
                if isinstance(item, dict) and item.get("type") == "text":
                    parts.append(str(item.get("text") or ""))
            text = " ".join(parts)

        return self._clean_text(text)

    def _normalize_summary(self, text):
        cleaned = self._clean_text(text)
        if not cleaned:
            return ""

        # Keep plain sentences only; remove markdown headings/bullets if model adds them.
        cleaned = re.sub(r"(?m)^\s*#+\s*", "", cleaned)
        cleaned = re.sub(r"(?m)^\s*[-*]\s+", "", cleaned)
        cleaned = re.sub(r"\s+-\s+", " ", cleaned)
        cleaned = re.sub(r"^summary\s*[:\-]?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = self._clean_text(cleaned)

        sentence_count = int(self._config_get("summary.sentence_count", 4))
        chunks = re.split(r"(?<=[.!?])\s+", cleaned)
        chunks = [self._clean_text(chunk) for chunk in chunks if self._clean_text(chunk)]
        if not chunks:
            return ""

        return " ".join(chunks[: max(sentence_count, 1)])

    def _call_openai_compatible(self, transcript_text, language_label):
        enabled = bool(self._config_get("summary.enabled", True))
        if not enabled:
            return ""

        api_key = str(self._config_get("summary.api_key", "")).strip()
        if not api_key:
            api_key_env_name = str(self._config_get("summary.api_key_env_name", "")).strip()
            if api_key_env_name:
                api_key = str(os.getenv(api_key_env_name, "")).strip()
        if not api_key:
            logger.warning("Summary generation skipped: summary.api_key is not configured.")
            return ""

        endpoint = str(
            self._config_get(
                "summary.api_url",
                "https://api.openai.com/v1/chat/completions",
            )
        )
        model = str(self._config_get("summary.model", "gpt-4o-mini"))
        temperature = float(self._config_get("summary.temperature", 0.2))
        max_tokens = int(self._config_get("summary.max_output_tokens", 220))
        sentence_count = int(self._config_get("summary.sentence_count", 4))

        prompt = (
            "Summarize the following meeting transcript into "
            f"{max(sentence_count, 1)} concise sentences. "
            "Describe what happened and the main outcomes. "
            "Return plain text only (no markdown, no bullets, no headings).\n\n"
            f"Transcript language hint: {language_label or 'unknown'}\n\n"
            f"Transcript:\n{transcript_text}"
        )

        body = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a precise meeting assistant. "
                        "Write only a short factual summary of the transcript."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        req = request.Request(
            endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )

        try:
            with request.urlopen(req, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore") if hasattr(exc, "read") else str(exc)
            logger.warning("Summary generation HTTP error: %s", detail)
            return ""
        except Exception as exc:
            logger.warning(f"Summary generation failed: {exc}")
            return ""

        return self._normalize_summary(self._extract_response_text(payload))

    @staticmethod
    def _summary_tokens(text):
        return re.findall(r"[a-zA-Z0-9']+", str(text or "").lower())

    def _fallback_summary(self, segments):
        candidates = []
        seen = set()
        for sentence in self._segment_sentences(segments):
            normalized = re.sub(r"\W+", " ", sentence.lower()).strip()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            candidates.append(sentence)

        if not candidates:
            return "No spoken content was available to summarize."

        sentence_count = int(self._config_get("summary.sentence_count", 4))
        sentence_count = max(sentence_count, 1)
        if len(candidates) <= sentence_count:
            return " ".join(candidates)

        stopwords = {
            "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
            "has", "have", "he", "her", "his", "i", "in", "is", "it", "its", "of",
            "on", "or", "our", "she", "that", "the", "their", "them", "they",
            "this", "to", "was", "we", "were", "with", "you", "your",
        }

        frequencies = {}
        tokenized = []
        for sentence in candidates:
            tokens = [token for token in self._summary_tokens(sentence) if token not in stopwords]
            tokenized.append(tokens)
            for token in tokens:
                frequencies[token] = frequencies.get(token, 0) + 1

        scored = []
        for index, tokens in enumerate(tokenized):
            if not tokens:
                score = 0.0
            else:
                score = sum(frequencies[token] for token in tokens) / float(len(tokens))
            scored.append((score, index, candidates[index]))

        top = sorted(scored, key=lambda row: row[0], reverse=True)[:sentence_count]
        top = sorted(top, key=lambda row: row[1])
        return " ".join(row[2] for row in top)

    def generate_summary(self, segments, language_label="unknown"):
        transcript_text = self._build_transcript_text(segments)
        if not transcript_text:
            return "No spoken content was available to summarize."

        summary_text = self._call_openai_compatible(transcript_text, language_label)
        if summary_text:
            return summary_text

        # Keep summary creation resilient even when AI provider is unavailable.
        return self._fallback_summary(segments)


def generate_meeting_summary(segments, language_label="unknown"):
    service = MeetingSummaryService()
    return service.generate_summary(segments, language_label=language_label)


