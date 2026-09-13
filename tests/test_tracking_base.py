import pytest

from app.tracking.base import ExperimentTracker


def test_experiment_tracker_is_abstract():

    with pytest.raises(TypeError):

        ExperimentTracker()