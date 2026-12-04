"""The exported flow is what the generator writes, keeps its schedule, counting rules and failure path, and carries no
tenant identifier; the topic is valid Copilot Studio YAML."""
import json
import re
from pathlib import Path

import yaml

from flow import make_flow, rules

ROOT = Path(__file__).resolve().parents[1]
FLOW = json.loads((ROOT / "flow" / "usage_weekly.json").read_text(encoding="utf-8"))


def test_the_committed_definition_is_what_the_generator_writes():
    assert FLOW == make_flow.flow_definition()


def test_it_runs_every_monday_at_seven_irish_time():
    recurrence = FLOW["triggers"]["Recurrence"]["recurrence"]
    assert (recurrence["frequency"], recurrence["timeZone"], recurrence["schedule"]) == (
        "Week", "GMT Standard Time", {"weekDays": ["Monday"], "hours": ["7"], "minutes": [0]})


def test_each_assistant_is_counted_by_the_reports_rules_and_recorded_once():
    scope = FLOW["actions"]["Count_and_record"]["actions"]
    for key in make_flow.ASSISTANTS:
        where = scope[f"Questions_{key}"]["inputs"]["where"]
        assert all(f"'{source}'" in where for source in rules.QUESTION_SOURCES)
        assert all(f"'{status}'" in scope[f"Straight_{key}"]["inputs"]["where"] for status in rules.STRAIGHT)
        record = scope[f"Record_{key}"]["inputs"]["parameters"]
        assert record["table"] == "@parameters('weekly_list')"
        assert sum(name.startswith("item/") for name in record) == 3 + len(make_flow.FIGURES)
    assert len(scope) == 14 * len(make_flow.ASSISTANTS)


def test_a_summary_on_success_and_an_alert_on_failure():
    assert FLOW["actions"]["Post_summary"]["runAfter"] == {"Count_and_record": ["Succeeded"]}
    assert FLOW["actions"]["Failure_alert"]["runAfter"] == {"Count_and_record": ["Failed", "TimedOut"]}


def test_no_tenant_identifier_is_left():
    text = json.dumps(FLOW) + (ROOT / "topic" / "fallback-topic.yaml").read_text(encoding="utf-8")
    guids = set(re.findall(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", text, re.I))
    assert guids <= {"00000000-0000-0000-0000-000000000000"}
    assert set(re.findall(r"[\w.+-]+@([\w-]+\.[\w.]+)", text)) <= {"example.com"}
    hosts = set(re.findall(r"https://([^/\s\"']+)", text))
    assert hosts <= {"example.sharepoint.com", "schema.management.azure.com"}


def test_the_topic_is_a_fallback_dialog_that_calls_one_flow():
    topic = yaml.safe_load((ROOT / "topic" / "fallback-topic.yaml").read_text(encoding="utf-8"))
    assert topic["kind"] == "AdaptiveDialog" and topic["beginDialog"]["kind"] == "OnUnknownIntent"
    calls = [a for a in topic["beginDialog"]["actions"] if a["kind"] == "InvokeFlowAction"]
    assert len(calls) == 1 and calls[0]["flowId"] == "00000000-0000-0000-0000-000000000000"
