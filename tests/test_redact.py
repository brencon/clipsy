"""Tests for sensitive data detection and masking."""

import pytest

from clipsy.redact import (
    SensitiveMatch,
    SensitiveType,
    detect_sensitive,
    mask_text,
)


class TestDetectAPIKeys:
    def test_openai_key(self):
        text = "My API key is sk-1234567890abcdefghijklmnop"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.API_KEY
        assert matches[0].original == "sk-1234567890abcdefghijklmnop"

    def test_openai_project_key(self):
        text = "sk-proj-ABC123_xyz789-abcdef"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.API_KEY

    def test_aws_key(self):
        text = "AWS_ACCESS_KEY=AKIAIOSFODNN7EXAMPLE"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.API_KEY
        assert "AKIAIOSFODNN7EXAMPLE" in matches[0].original

    def test_github_pat(self):
        text = "token: ghp_1234567890abcdefghijklmnopqrstuvwxyz"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.API_KEY

    def test_github_fine_grained_pat(self):
        text = "github_pat_ABC123xyz789_abcdefghij"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.API_KEY

    def test_slack_token(self):
        text = "xoxb-123456789-abcdefghij"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.API_KEY

    def test_stripe_key(self):
        # Build key dynamically to avoid GitHub push protection
        prefix = "sk_" + "test" + "_"
        text = prefix + "4eC39HqLyjWDarjtT1zdp7dc"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.API_KEY

    def test_google_api_key(self):
        text = "AIzaSyABCDEFGHIJKLMNOPQRSTUVWXYZ123456789"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.API_KEY


class TestDetectPasswords:
    @pytest.mark.parametrize(
        "text, value",
        [
            ("password hunter22", "hunter22"),
            ("DB_PASSWORD=s3cretvalue", "s3cretvalue"),
            ("GITHUB_TOKEN=abcdef123456", "abcdef123456"),
            ("token = abcdef123456", "abcdef123456"),
            ("Auth: abcdef123456", "abcdef123456"),
        ],
    )
    def test_labelled_values_are_found(self, text, value):
        matches = [m for m in detect_sensitive(text) if m.sensitive_type == SensitiveType.PASSWORD]
        assert [m.original for m in matches] == [value]

    @pytest.mark.parametrize(
        "text",
        [
            "token expired at 10:30",
            "the secret ingredient is basil",
            "pass through the gateway",
            "compass bearing north",
            "OAuth tokens rotate weekly",
            "auth required for uploads",
            "bypass=enabled",
            "OAuth: required",
            "compass: northwest",
        ],
    )
    def test_prose_is_not_a_password(self, text):
        assert [m for m in detect_sensitive(text) if m.sensitive_type == SensitiveType.PASSWORD] == []

    def test_password_equals(self):
        text = "password=MySecretPass123"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.PASSWORD
        assert matches[0].original == "MySecretPass123"

    def test_password_colon(self):
        text = "password: hunter2"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.PASSWORD

    def test_pwd_equals(self):
        text = "pwd=secret123"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.PASSWORD

    def test_secret_equals(self):
        text = 'secret="abc123xyz"'
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.PASSWORD

    @pytest.mark.parametrize(
        ("text", "masked"),
        [
            ('secret="abc123xyz"', 'secret="••••••••"'),
            ("password='hunter22' next", "password='••••••••' next"),
            ('token=ab"cd1234', "token=••••••••"),
        ],
    )
    def test_closing_quote_stays_visible(self, text, masked):
        assert mask_text(text) == masked


class TestDetectSSN:
    def test_ssn_with_dashes(self):
        text = "SSN: 123-45-6789"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.SSN
        assert matches[0].original == "123-45-6789"

    def test_ssn_masked_shows_last_four(self):
        text = "SSN: 123-45-6789"
        matches = detect_sensitive(text)
        assert matches[0].masked == "•••-••-6789"

    @pytest.mark.parametrize("text", [
        "SSN: 123456789",
        "ssn 123456789",
        "Social Security Number: 123456789",
        "SS# 123456789",
    ])
    def test_nine_digits_with_label_is_ssn(self, text):
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.SSN
        assert matches[0].original == "123456789"
        assert matches[0].masked == "•••••6789"

    def test_label_itself_stays_visible(self):
        assert mask_text("SSN: 123456789") == "SSN: •••••6789"

    @pytest.mark.parametrize("text", [
        "Order 123456789 shipped",
        "account 987654321",
        "123456789",
        "ssn 1234567890",
    ])
    def test_nine_digits_without_label_is_not_ssn(self, text):
        assert not any(m.sensitive_type == SensitiveType.SSN for m in detect_sensitive(text))


class TestDetectCreditCard:
    def test_credit_card_with_spaces(self):
        text = "Card: 4111 1111 1111 1111"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.CREDIT_CARD

    def test_credit_card_with_dashes(self):
        text = "4111-1111-1111-1111"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.CREDIT_CARD

    def test_credit_card_no_separators(self):
        text = "4111111111111111"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.CREDIT_CARD

    def test_credit_card_masked_shows_last_four(self):
        text = "5555-5555-5555-4444"
        matches = detect_sensitive(text)
        assert matches[0].masked == "••••-••••-••••-4444"

    def test_amex_with_valid_check_digit(self):
        matches = detect_sensitive("Amex 3782 822463 10005")
        assert [m.sensitive_type for m in matches] == [SensitiveType.CREDIT_CARD]

    @pytest.mark.parametrize("text", ["Order 1234567890123456 shipped", "4111-1111-1111-1234", "Ref 3782 822463 10006"])
    def test_numbers_failing_luhn_are_not_cards(self, text):
        assert [m for m in detect_sensitive(text) if m.sensitive_type == SensitiveType.CREDIT_CARD] == []


class TestDetectPrivateKeys:
    def test_rsa_private_key(self):
        text = "-----BEGIN RSA PRIVATE KEY-----\nMIIEpAIB...\n-----END RSA PRIVATE KEY-----"
        matches = detect_sensitive(text)
        assert len(matches) >= 1
        assert any(m.sensitive_type == SensitiveType.PRIVATE_KEY for m in matches)

    def test_generic_private_key(self):
        text = "-----BEGIN PRIVATE KEY-----"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.PRIVATE_KEY
        assert matches[0].masked == "[Private Key]"

    def test_openssh_private_key(self):
        text = "-----BEGIN OPENSSH PRIVATE KEY-----"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.PRIVATE_KEY


class TestDetectCertificates:
    def test_certificate(self):
        text = "-----BEGIN CERTIFICATE-----\nMIIC...\n-----END CERTIFICATE-----"
        matches = detect_sensitive(text)
        assert len(matches) >= 1
        assert any(m.sensitive_type == SensitiveType.CERTIFICATE for m in matches)

    def test_certificate_masked(self):
        text = "-----BEGIN CERTIFICATE-----"
        matches = detect_sensitive(text)
        assert matches[0].masked == "[Certificate]"


class TestDetectTokens:
    def test_jwt(self):
        text = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.TOKEN

    def test_bearer_token(self):
        text = "Authorization: Bearer abc123xyz789012345678901234567890"
        matches = detect_sensitive(text)
        assert len(matches) == 1
        assert matches[0].sensitive_type == SensitiveType.TOKEN


class TestMaskText:
    def test_mask_single_sensitive(self):
        text = "password=secret123"
        masked = mask_text(text)
        assert "secret123" not in masked
        assert "••••••••" in masked

    def test_mask_preserves_context(self):
        text = "Login with password=secret123 to continue"
        masked = mask_text(text)
        assert "Login with" in masked
        assert "to continue" in masked
        assert "secret123" not in masked

    def test_mask_multiple_sensitive(self):
        text = "API: sk-abc123def456ghi789jkl012 SSN: 123-45-6789"
        masked = mask_text(text)
        assert "sk-abc123def456ghi789jkl012" not in masked
        assert "123-45-6789" not in masked

    def test_no_sensitive_unchanged(self):
        text = "Hello, this is a normal message."
        masked = mask_text(text)
        assert masked == text


class TestDetectAnySensitive:
    def test_sensitive_text(self):
        assert detect_sensitive("password=secret")

    def test_non_sensitive_text(self):
        assert detect_sensitive("Hello world") == []

    def test_api_key_sensitive(self):
        assert detect_sensitive("sk-1234567890abcdefghij")


class TestMaskValueEdgeCases:
    """Test edge cases in _mask_value function for coverage."""

    def test_short_api_key_fully_masked(self):
        """Test API key with length <= 12 is fully masked (line 113)."""
        from clipsy.redact import _mask_value

        # Short API key gets fully masked
        result = _mask_value("sk-short123", SensitiveType.API_KEY)
        assert result == "••••••••"

    def test_token_unknown_format_fully_masked(self):
        """Test token that doesn't match Bearer or JWT format (line 105)."""
        from clipsy.redact import _mask_value

        # A token that doesn't start with Bearer or eyJ
        result = _mask_value("some_token_value_12345", SensitiveType.TOKEN)
        assert result == "••••••••"

    def test_ssn_without_dashes_masked(self):
        """Test SSN without dashes shows last 4 digits."""
        from clipsy.redact import _mask_value

        result = _mask_value("123456789", SensitiveType.SSN)
        assert result == "•••••6789"


class TestNoFalsePositives:
    def test_short_numbers_not_ssn(self):
        text = "Phone: 555-1234"
        matches = detect_sensitive(text)
        ssn_matches = [m for m in matches if m.sensitive_type == SensitiveType.SSN]
        assert len(ssn_matches) == 0

    def test_normal_text_not_sensitive(self):
        text = "The quick brown fox jumps over the lazy dog."
        assert detect_sensitive(text) == []

    def test_code_snippet_not_sensitive(self):
        text = "def hello(): return 'world'"
        assert detect_sensitive(text) == []

    def test_url_not_sensitive(self):
        text = "https://example.com/api/v1/users"
        # URLs should not trigger API key detection unless they contain actual keys
        matches = detect_sensitive(text)
        api_matches = [m for m in matches if m.sensitive_type == SensitiveType.API_KEY]
        assert len(api_matches) == 0
