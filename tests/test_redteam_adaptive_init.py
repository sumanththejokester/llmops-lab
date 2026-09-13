from app.redteam.adaptive import AdaptiveRedTeamLoop


def test_adaptive_loop_is_exported():
    assert AdaptiveRedTeamLoop is not None