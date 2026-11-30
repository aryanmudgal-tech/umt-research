"""Offline tests for the Agent Platform deploy script's cost guard.

The guard is the last thing between a typo in the agent's settings and an
instance billing around the clock, so it is tested on its own. No API calls,
no gcloud: only the pure check is exercised.
"""

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("agent_platform_deploy", REPO / "deploy" / "agent_platform.py")
deploy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deploy)

GOOD = {"min_instances": 0, "max_instances": 1, "resource_limits": {"cpu": "1", "memory": "2Gi"}}


def test_the_committed_settings_pass_the_guard():
    assert deploy.cheap_settings_problems(json.loads(deploy.CONFIG.read_text())) == []


def test_an_instance_kept_running_is_refused():
    for value in (1, None):
        problems = deploy.cheap_settings_problems({**GOOD, "min_instances": value})
        assert problems and "around the clock" in problems[0]


def test_many_instances_or_large_machines_are_refused():
    assert deploy.cheap_settings_problems({**GOOD, "max_instances": 100})
    assert deploy.cheap_settings_problems({**GOOD, "resource_limits": {"cpu": "4", "memory": "4Gi"}})
    assert deploy.cheap_settings_problems({k: v for k, v in GOOD.items() if k != "max_instances"})


def test_more_memory_than_a_3d_solution_needs_is_refused():
    # 3d meshes at the solver's limit peaked near 2 GB; 8Gi leaves room and costs about $0.07 an hour
    assert deploy.cheap_settings_problems({**GOOD, "resource_limits": {"cpu": "2", "memory": "8Gi"}}) == []
    assert deploy.cheap_settings_problems({**GOOD, "resource_limits": {"cpu": "2", "memory": "512Mi"}}) == []
    assert "at most 8Gi" in deploy.cheap_settings_problems({**GOOD, "resource_limits": {"cpu": "2", "memory": "16Gi"}})[0]
    assert deploy.cheap_settings_problems({**GOOD, "resource_limits": {"cpu": "2", "memory": "lots"}})
    assert deploy.cheap_settings_problems({**GOOD, "resource_limits": {"cpu": "2"}})


def test_files_sent_in_the_chat_go_to_the_professors_private_bucket():
    # a gs:// address is what ADK reads as a Cloud Storage store; memory:// would lose them
    assert deploy.FILE_STORE == "gs://umt-chat-files-gen-lang-client-0841593868"
    assert "artifact_service_uri=FILE_STORE" in (REPO / "deploy" / "agent_platform.py").read_text()


def test_the_container_is_moved_to_the_tested_python():
    old, new = deploy.BASE_IMAGE
    assert old.endswith("3.11-slim") and new.endswith("3.12-slim")
