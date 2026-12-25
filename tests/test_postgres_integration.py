import os

import pytest

from app.chat.models import ChatConversation
from app.core.config import Settings
from app.persistence.database import Database
from app.persistence.repositories import SqlConversationRepository


pytestmark = pytest.mark.integration


def test_postgres_repository_survives_database_reopen():
    url = os.getenv("LLMOPS_DATABASE_URL")
    if not url or not url.startswith("postgresql"):
        pytest.skip("Set LLMOPS_DATABASE_URL to an isolated PostgreSQL database.")
    first = Database(Settings(database_url=url))
    first.check()
    repo = SqlConversationRepository(first)
    conversation = ChatConversation("postgres-integration", title="restart check")
    repo.save(conversation)
    first.close()
    second = Database(Settings(database_url=url))
    assert second.check() is True
    assert SqlConversationRepository(second).get("postgres-integration").title == "restart check"
    second.close()
