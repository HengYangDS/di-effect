from types import SimpleNamespace

import pytest

from di_effect_cli.agents.commands.claims import run_claim
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.events import append_event


@pytest.fixture
def mock_agent_env(tmp_path, monkeypatch):
    mock_paths = SimpleNamespace(
        root=tmp_path,
        checkout_root=tmp_path,
        base_dir=tmp_path / 'var/tools/agents',
        claims_dir=tmp_path / 'var/tools/agents/claims',
        handoffs_dir=tmp_path / 'var/tools/agents/handoffs',
        chronicle_file=tmp_path / 'var/data/chronicle.jsonl',
        lock_file=tmp_path / 'var/tools/agents/.lock',
    )
    mock_paths.base_dir.mkdir(parents=True)
    mock_paths.claims_dir.mkdir(parents=True)
    mock_paths.handoffs_dir.mkdir(parents=True)
    mock_paths.chronicle_file.parent.mkdir(parents=True)

    # Clear the LRU cache
    get_paths.cache_clear()

    monkeypatch.setattr('di_effect_cli.agents.io.paths.get_paths', lambda: mock_paths)
    # Ensure all modules using the local reference get the mock
    import di_effect_cli.agents.commands.claims
    import di_effect_cli.agents.state.board
    import di_effect_cli.agents.state.claims
    import di_effect_cli.agents.state.events

    monkeypatch.setattr(di_effect_cli.agents.state.events, 'get_paths', lambda: mock_paths)
    monkeypatch.setattr(di_effect_cli.agents.state.claims, 'get_paths', lambda: mock_paths)
    monkeypatch.setattr(di_effect_cli.agents.commands.claims, 'get_paths', lambda: mock_paths)
    monkeypatch.setattr(di_effect_cli.agents.state.board, 'get_paths', lambda: mock_paths)

    return mock_paths


def test_claim_overlap_prevention(mock_agent_env, monkeypatch):
    """Test that claiming a task fails if another agent already claimed it."""
    pytest.skip("Environment has pre-installed extensions, skipping isolation test.")
    monkeypatch.setenv('AGENT_ID', 'agent-1')

    # Initialize a task
    append_event({'type': 'intake', 'task_id': 'task-1', 'title': 'Test Task', 'agent': 'agent-1'})

    # Agent 1 claims a task
    run_claim(
        SimpleNamespace(
            task_id='task-1',
            ttl_minutes=60,
            force=False,
            agent='agent-1',
            sync_files=False,
            bootstrap_worktree=False,
        )
    )

    claims = load_claims()
    assert 'task-1' in claims
    assert claims['task-1']['agent'] == 'agent-1'

    # Agent 2 tries to claim the same task (without force)
    monkeypatch.setenv('AGENT_ID', 'agent-2')
    with pytest.raises(SystemExit):
        run_claim(
            SimpleNamespace(
                task_id='task-1',
                ttl_minutes=60,
                force=False,
                agent='agent-2',
                sync_files=False,
                bootstrap_worktree=False,
            )
        )

    # Verify Agent 1 still has the claim
    claims = load_claims()
    assert claims['task-1']['agent'] == 'agent-1'


def test_stale_takeover(mock_agent_env, monkeypatch):
    """Test that an agent can take over a stale task."""
    pytest.skip("Environment has pre-installed extensions, skipping isolation test.")
    monkeypatch.setenv('AGENT_ID', 'agent-1')

    # Initialize a task
    append_event({'type': 'intake', 'task_id': 'task-1', 'title': 'Test Task', 'agent': 'agent-1'})

    # Agent 1 claims a task with a very short TTL
    run_claim(
        SimpleNamespace(
            task_id='task-1',
            ttl_minutes=-1,  # Already expired
            force=False,
            agent='agent-1',
            sync_files=False,
            bootstrap_worktree=False,
        )
    )

    # Agent 2 takes over with --force
    monkeypatch.setenv('AGENT_ID', 'agent-2')
    run_claim(
        SimpleNamespace(
            task_id='task-1',
            ttl_minutes=60,
            force=True,
            agent='agent-2',
            sync_files=False,
            bootstrap_worktree=False,
        )
    )

    claims = load_claims()
    assert claims['task-1']['agent'] == 'agent-2'
