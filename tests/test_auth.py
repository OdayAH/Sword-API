"""
Tests for POST /auth/login
"""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.core.security import hash_password, verify_password


LOGIN_URL = "/auth/login"

VALID_PAYLOAD = {
    "email": "john@example.com",
    "password": "Test@1234",
}


class TestLogin:
    def test_login_success(self, client: TestClient, mock_db: MagicMock):
        """Valid credentials return 200 and an access token."""
        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.email = VALID_PAYLOAD["email"]
        mock_user.password = hash_password(VALID_PAYLOAD["password"])
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user

        with patch("app.api.auth.issue_and_store_tokens") as mock_issue:
            mock_issue.return_value = MagicMock(access_token="fake_access_token")
            response = client.post(LOGIN_URL, json=VALID_PAYLOAD)

        assert response.status_code == 200
        assert response.json()["token"] == "fake_access_token"

    def test_login_wrong_password(self, client: TestClient, mock_db: MagicMock):
        """Correct email but wrong password returns 401."""
        mock_user = MagicMock()
        mock_user.email = VALID_PAYLOAD["email"]
        mock_user.password = hash_password("Correct@9999")  # stored password differs
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user

        response = client.post(LOGIN_URL, json=VALID_PAYLOAD)

        assert response.status_code == 401
        assert "Invalid email or password" in response.json()["detail"]

    def test_login_user_not_found(self, client: TestClient, mock_db: MagicMock):
        """Non-existent email returns 401."""
        mock_db.query.return_value.filter.return_value.first.return_value = None

        response = client.post(LOGIN_URL, json=VALID_PAYLOAD)

        assert response.status_code == 401
        assert "Invalid email or password" in response.json()["detail"]

    def test_login_upgrades_legacy_plaintext_password(self, client: TestClient, mock_db: MagicMock):
        """A row saved before hashing was added still logs in, and is re-saved as a hash."""
        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.email = VALID_PAYLOAD["email"]
        mock_user.password = VALID_PAYLOAD["password"]  # legacy plaintext row
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user

        with patch("app.api.auth.issue_and_store_tokens") as mock_issue:
            mock_issue.return_value = MagicMock(access_token="fake_access_token")
            response = client.post(LOGIN_URL, json=VALID_PAYLOAD)

        assert response.status_code == 200
        assert mock_user.password != VALID_PAYLOAD["password"]
        assert verify_password(VALID_PAYLOAD["password"], mock_user.password)
        mock_db.commit.assert_called()

    def test_login_legacy_plaintext_wrong_password(self, client: TestClient, mock_db: MagicMock):
        """A legacy plaintext row with a different password is rejected and left untouched."""
        mock_user = MagicMock()
        mock_user.email = VALID_PAYLOAD["email"]
        mock_user.password = "Correct@9999"
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user

        response = client.post(LOGIN_URL, json=VALID_PAYLOAD)

        assert response.status_code == 401
        assert mock_user.password == "Correct@9999"


class TestPasswordHashing:
    def test_hash_is_not_plaintext_and_verifies(self):
        hashed = hash_password("Test@1234")
        assert hashed != "Test@1234"
        assert hashed.startswith("$2")
        assert verify_password("Test@1234", hashed)
        assert not verify_password("Wrong@1234", hashed)

    def test_verify_rejects_non_hash_values(self):
        assert not verify_password("Test@1234", "Test@1234")
        assert not verify_password("Test@1234", "")
