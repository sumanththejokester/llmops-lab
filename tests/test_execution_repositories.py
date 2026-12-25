from app.core.config import Settings
from app.persistence.database import Database
from app.persistence.execution_repositories import SqlAgentTrajectoryRepository, SqlCaseCheckpointRepository
from app.persistence.models import Base


def db(tmp_path):
    database = Database(Settings(database_url=f"sqlite:///{tmp_path / 'execution.db'}"))
    Base.metadata.create_all(database.engine)
    return database


def test_agent_trajectory_persists_safe_step_summary(tmp_path):
    database = db(tmp_path)
    SqlAgentTrajectoryRepository(database).save({"run_id": "agent-1", "trace_id": "trace-1", "input_text": "calculate", "success": True, "output": "4", "steps": [{"step_number": 1, "tool_call": {"tool_name": "calculator", "arguments": {"expression": "2+2"}}, "tool_output": 4, "started_at": "2026-01-01T00:00:00+00:00", "metadata": {"generation_trace_id": "trace-2"}}]})
    from sqlalchemy import select
    from app.persistence.models import AgentStepRow
    with database.session() as session:
        row = session.scalar(select(AgentStepRow))
        assert row.tool_name == "calculator" and row.tool_output == "4"


def test_case_checkpoint_requires_matching_identity(tmp_path):
    database = db(tmp_path)
    repo = SqlCaseCheckpointRepository(database)
    repo.put("job-1", "benchmark", "case-1", {"dataset_hash": "a", "model": ["ollama", "qwen"]}, {"score": 1}, 1)
    assert repo.get_compatible("job-1", "benchmark", "case-1", {"dataset_hash": "a", "model": ["ollama", "qwen"]}) == {"score": 1}
    assert repo.get_compatible("job-1", "benchmark", "case-1", {"dataset_hash": "b", "model": ["ollama", "qwen"]}) is None


def test_agent_trajectory_round_trip_and_listing(tmp_path):
    database = db(tmp_path)
    repo = SqlAgentTrajectoryRepository(database)
    repo.save({"run_id": "agent-2", "trace_id": "trace-2", "input_text": "inspect", "success": False, "error": "cancelled", "steps": [{"step_number": 1, "tool_call": {"tool_name": "calculator", "call_id": "agent-2:step:1", "arguments": {"expression": "2+2"}}, "tool_output": "4", "started_at": "2026-01-01T00:00:00+00:00", "ended_at": "2026-01-01T00:00:00+00:00"}]})
    loaded = repo.get("agent-2")
    assert loaded["success"] is False
    assert loaded["steps"][0]["metadata"]["tool_call_id"] == "agent-2:step:1"
    assert repo.list(limit=10)["items"][0]["run_id"] == "agent-2"


def test_latest_checkpoint_replaces_same_identity(tmp_path):
    database = db(tmp_path)
    repo = SqlCaseCheckpointRepository(database)
    identity = {"task": "recover", "model": "deterministic"}
    repo.put_latest("job-2", "agent", "agent", identity, {"state": {"steps": 1}}, 1)
    repo.put_latest("job-2", "agent", "agent", identity, {"state": {"steps": 2}}, 2)
    assert repo.get_latest("job-2", "agent", "agent")["state"]["steps"] == 2
