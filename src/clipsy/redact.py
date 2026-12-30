"""Sensitive data detection and masking for clipboard entries."""

import re
from dataclasses import dataclass
from enum import Enum


class SensitiveType(Enum):
    """Types of sensitive data that can be detected."""

    API_KEY = "api_key"
    PASSWORD = "password"
    SSN = "ssn"
    CREDIT_CARD = "credit_card"
    PRIVATE_KEY = "private_key"
    CERTIFICATE = "certificate"
    TOKEN = "token"


@dataclass
class SensitiveMatch:
    """A detected sensitive data match."""

    sensitive_type: SensitiveType
    start: int
    end: int
    original: str
    masked: str


# Pattern definitions for sensitive data detection
PATTERNS: dict[SensitiveType, list[re.Pattern]] = {
    SensitiveType.API_KEY: [
        re.compile(r"sk-[a-zA-Z0-9]{20,}", re.ASCII),  # OpenAI
        re.compile(r"sk-proj-[a-zA-Z0-9_-]{20,}", re.ASCII),  # OpenAI project keys
        re.compile(r"AKIA[A-Z0-9]{16}", re.ASCII),  # AWS Access Key
        re.compile(r"ghp_[a-zA-Z0-9]{36}", re.ASCII),  # GitHub PAT
        re.compile(r"gho_[a-zA-Z0-9]{36}", re.ASCII),  # GitHub OAuth
        re.compile(r"github_pat_[a-zA-Z0-9_]{22,}", re.ASCII),  # GitHub fine-grained PAT
        re.compile(r"xox[baprs]-[a-zA-Z0-9-]{10,}", re.ASCII),  # Slack tokens
        re.compile(r"AIza[a-zA-Z0-9_-]{35}", re.ASCII),  # Google API Key
        re.compile(r"sq0[a-z]{3}-[a-zA-Z0-9_-]{22,}", re.ASCII),  # Square
        re.compile(r"sk_live_[a-zA-Z0-9]{24,}", re.ASCII),  # Stripe live
        re.compile(r"sk_test_[a-zA-Z0-9]{24,}", re.ASCII),  # Stripe test
        re.compile(r"rk_live_[a-zA-Z0-9]{24,}", re.ASCII),  # Stripe restricted
        re.compile(r"pk_live_[a-zA-Z0-9]{24,}", re.ASCII),  # Stripe publishable
        re.compile(r"pk_test_[a-zA-Z0-9]{24,}", re.ASCII),  # Stripe test publishable
    ],
    SensitiveType.PASSWORD: [
        # A label must not follow a letter ("compass", "OAuth"); an underscore is fine (DB_PASSWORD=...).
        # Only "password" may take a bare space before its value: weaker labels with a space are mostly prose.
        # The value stops before a closing quote, so the masked preview keeps it: secret="••••••••"
        re.compile(r"(?<![a-zA-Z])(?:password|passwd)[=:\s]+['\"]?(\S{6,}?)['\"]?(?=\s|$)", re.IGNORECASE),
        re.compile(r"(?<![a-zA-Z])(?:pwd|pass|secret|token|api_key|apikey|auth)\s*[=:]\s*['\"]?(\S{6,}?)['\"]?(?=\s|$)", re.IGNORECASE),
    ],
    SensitiveType.SSN: [
        re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),  # 123-45-6789
        # Nine bare digits are an SSN only next to a label; alone they are usually order or account numbers
        re.compile(r"(?:\bssns?\b|\bsocial\s+security\b|\bss#)\D{0,20}?(\d{9})\b", re.IGNORECASE),
    ],
    SensitiveType.CREDIT_CARD: [
        re.compile(r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b"),  # 16 digits
        re.compile(r"\b\d{4}[- ]?\d{6}[- ]?\d{5}\b"),  # Amex format
    ],
    SensitiveType.PRIVATE_KEY: [
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----", re.ASCII),
        re.compile(r"-----BEGIN RSA PRIVATE KEY-----", re.ASCII),
        re.compile(r"-----BEGIN EC PRIVATE KEY-----", re.ASCII),
        re.compile(r"-----BEGIN OPENSSH PRIVATE KEY-----", re.ASCII),
    ],
    SensitiveType.CERTIFICATE: [
        re.compile(r"-----BEGIN CERTIFICATE-----", re.ASCII),
        re.compile(r"-----BEGIN X509 CERTIFICATE-----", re.ASCII),
    ],
    SensitiveType.TOKEN: [
        re.compile(r"eyJ[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}", re.ASCII),  # JWT
        re.compile(r"Bearer\s+[a-zA-Z0-9_-]{20,}", re.ASCII),  # Bearer token
    ],
}


def _mask_value(value: str, sensitive_type: SensitiveType) -> str:
    """Mask a sensitive value based on its type."""
    if sensitive_type == SensitiveType.SSN:
        # Show last 4 digits: •••-••-6789
        if "-" in value:
            return "•••-••-" + value[-4:]
        return "•••••" + value[-4:]

    if sensitive_type == SensitiveType.CREDIT_CARD:
        # Show last 4 digits: ••••-••••-••••-1234
        digits = re.sub(r"[- ]", "", value)
        return "••••-••••-••••-" + digits[-4:]

    if sensitive_type in (SensitiveType.PRIVATE_KEY, SensitiveType.CERTIFICATE):
        # Just indicate the type
        if "PRIVATE KEY" in value:
            return "[Private Key]"
        return "[Certificate]"

    if sensitive_type == SensitiveType.PASSWORD:
        return "••••••••"

    if sensitive_type == SensitiveType.TOKEN:
        if value.startswith("Bearer "):
            return "Bearer ••••••••"
        # JWT - show first part only
        if value.startswith("eyJ"):
            return value[:10] + "••••••••"
        return "••••••••"

    # API keys - show prefix and last few chars
    if len(value) > 12:
        prefix_len = min(8, len(value) // 4)
        suffix_len = 4
        return value[:prefix_len] + "••••••••" + value[-suffix_len:]

    return "••••••••"


def _passes_luhn(number: str) -> bool:
    """Card numbers carry a Luhn check digit; order and tracking numbers usually fail it."""
    digits = [int(ch) for ch in number if ch.isdigit()]
    total = 0
    for i, digit in enumerate(reversed(digits)):
        if i % 2:
            digit = digit * 2 - 9 if digit > 4 else digit * 2
        total += digit
    return total % 10 == 0


def detect_sensitive(text: str) -> list[SensitiveMatch]:
    """Detect sensitive data in text.

    Args:
        text: The text to scan for sensitive data.

    Returns:
        List of SensitiveMatch objects for each detection.
    """
    matches: list[SensitiveMatch] = []

    for sensitive_type, patterns in PATTERNS.items():
        for pattern in patterns:
            for match in pattern.finditer(text):
                # Patterns with a label (password, SSN) capture only the value in group 1
                if match.lastindex:
                    original = match.group(1)
                    start = match.start(1)
                    end = match.end(1)
                else:
                    original = match.group(0)
                    start = match.start()
                    end = match.end()
                if sensitive_type == SensitiveType.CREDIT_CARD and not _passes_luhn(original):
                    continue

                masked = _mask_value(original, sensitive_type)
                matches.append(SensitiveMatch(
                    sensitive_type=sensitive_type,
                    start=start,
                    end=end,
                    original=original,
                    masked=masked,
                ))

    # Sort by start position and remove overlapping matches
    matches.sort(key=lambda m: m.start)
    non_overlapping: list[SensitiveMatch] = []
    last_end = -1
    for match in matches:
        if match.start >= last_end:
            non_overlapping.append(match)
            last_end = match.end

    return non_overlapping


def mask_text(text: str, matches: list[SensitiveMatch] | None = None) -> str:
    """Mask sensitive data in text.

    Args:
        text: The original text.
        matches: Pre-detected matches, or None to detect automatically.

    Returns:
        Text with sensitive data masked.
    """
    if matches is None:
        matches = detect_sensitive(text)

    if not matches:
        return text

    # Build masked text by replacing matched regions
    result = []
    last_pos = 0
    for match in matches:
        result.append(text[last_pos:match.start])
        result.append(match.masked)
        last_pos = match.end
    result.append(text[last_pos:])

    return "".join(result)

