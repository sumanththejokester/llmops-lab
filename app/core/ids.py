import uuid


def generate_run_id() -> str:
    return str(uuid.uuid4())


def generate_evaluation_id() -> str:
    return str(uuid.uuid4())


def generate_experiment_id() -> str:
    return str(uuid.uuid4())


def generate_benchmark_id() -> str:
    return str(uuid.uuid4())