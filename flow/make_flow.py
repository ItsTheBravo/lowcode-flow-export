"""The weekly usage summary as a Power Automate flow definition, generated from code. A sanitised copy of the generator
behind a flow that runs in production: the same triggers, actions and expressions, with the tenant's site, lists, owner
and connections replaced by placeholders, and the two client teams' assistants named Assistant A and Assistant B.

    python -m flow.make_flow          # writes flow/usage_weekly.json

Every Monday at 07:00 Irish time the flow counts the week before (Monday to Sunday) for both assistants from their
log lists, adds one row per assistant to a weekly list and posts the figures to the owner in Teams. If counting fails,
it sends a failure alert instead. Aggregates only: the message and the weekly list hold counts, never a login or a
question.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import rules

OUT = Path(__file__).resolve().parent / "usage_weekly.json"
SCHEMA = "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#"
API_PREFIX = "/providers/Microsoft.PowerApps/apis/"
SHAREPOINT, TEAMS = "shared_sharepointonline", "shared_teams"
SITE = "https://example.sharepoint.com/sites/BI"           # placeholder: the team site holding the log lists
OWNER = "owner@example.com"                                 # placeholder: who gets the summary and any failure alert
WEEKLY_LIST = "Assistant Usage Weekly"
ASSISTANTS = {"Assistant_A": ("Assistant A", "Assistant A Asks", "Assistant A Outcomes"),
              "Assistant_B": ("Assistant B", "Assistant B Asks", "Assistant B Outcomes")}
FIGURES = (("Users", "users"), ("BriefsOpened", "briefs_opened"), ("QuestionsAsked", "questions_asked"),
           ("AnsweredStraightAway", "answered_straight_away"), ("NotUnderstood", "not_understood"),
           ("Errors", "errors"), ("LooksWrongReports", "looks_wrong_reports"), ("OutcomesLogged", "outcomes_logged"),
           ("AgentMessages", "agent_messages"), ("ModelCostEUR", "model_cost_eur"))
TZ = "GMT Standard Time"
LOCAL_NOW = f"convertFromUtc(utcNow(), '{TZ}')"
THIS_MONDAY = f"addDays(startOfDay({LOCAL_NOW}), mul(-1, mod(add(dayOfWeek({LOCAL_NOW}), 6), 7)))"


def connector_action(api: str, operation: str, parameters: dict, run_after: dict | None = None) -> dict:
    return {"type": "OpenApiConnection", "runAfter": run_after or {},
            "inputs": {"host": {"apiId": API_PREFIX + api, "connectionName": api, "operationId": operation},
                       "parameters": parameters, "authentication": "@parameters('$authentication')"}}


def _quoted(values) -> str:
    return ", ".join(f"'{value}'" for value in values)


def _cell(column: str) -> str:
    return f"toLower(trim(coalesce(item()?['{column}'], '')))"


def _filter(source: str, where: str, after: str) -> dict:
    return {"type": "Query", "runAfter": {after: ["Succeeded"]}, "inputs": {"from": source, "where": f"@{where}"}}


def _get_items(list_id: str, column: str, after: str) -> dict:
    window = f"{column} ge '@{{outputs('Week_start_utc')}}' and {column} lt '@{{outputs('Week_end_utc')}}'"
    action = connector_action(SHAREPOINT, "GetItems", {"dataset": "@parameters('site')", "table": list_id,
                                                       "$filter": window, "$top": 5000}, {after: ["Succeeded"]})
    action["runtimeConfiguration"] = {"paginationPolicy": {"minimumItemCount": 100000}}
    return action


def assistant_actions(key: str, label: str, asks_id: str, outcomes_id: str, after: str) -> tuple[dict, str]:
    """Count one assistant's week; returns (actions, the last action's name)."""
    asks, outcomes = f"Get_asks_{key}", f"Get_outcomes_{key}"
    rows = f"@body('{asks}')?['value']"
    names = {name: f"{name}_{key}" for name in ("Questions", "Straight", "Not_understood", "Errors", "Briefs", "Agent",
                                                "Signed_in", "Logins", "Logged", "Looks_wrong", "Figures", "Record")}
    steps = [
        (asks, lambda a: _get_items(asks_id, "OpenedAt", a)),
        (names["Questions"], lambda a: _filter(rows, f"contains(createArray({_quoted(rules.QUESTION_SOURCES)}), "
                                                      f"{_cell('Source')})", a)),
        (names["Straight"], lambda a: _filter(f"@body('{names['Questions']}')",
                                              f"contains(createArray({_quoted(rules.STRAIGHT)}), {_cell('Resolved')})", a)),
        (names["Not_understood"], lambda a: _filter(f"@body('{names['Questions']}')",
                                                    f"equals({_cell('Resolved')}, '{rules.NOT_UNDERSTOOD}')", a)),
        (names["Errors"], lambda a: _filter(rows, f"equals({_cell('Resolved')}, '{rules.ERROR}')", a)),
        (names["Briefs"], lambda a: _filter(rows, f"equals({_cell('Resolved')}, '{rules.BRIEF}')", a)),
        (names["Agent"], lambda a: _filter(rows, f"equals({_cell('Source')}, '{rules.AGENT}')", a)),
        (names["Signed_in"], lambda a: _filter(rows, f"not(empty({_cell('Login')}))", a)),
        (names["Logins"], lambda a: {"type": "Select", "runAfter": {a: ["Succeeded"]},
                                     "inputs": {"from": f"@body('{names['Signed_in']}')", "select": f"@{_cell('Login')}"}}),
        (outcomes, lambda a: _get_items(outcomes_id, "LoggedAt", a)),
        (names["Logged"], lambda a: _filter(f"@body('{outcomes}')?['value']",
                                            f"not(contains(createArray('', '{rules.LOOKS_WRONG}'), {_cell('Outcome')}))", a)),
        (names["Looks_wrong"], lambda a: _filter(f"@body('{outcomes}')?['value']",
                                                 f"equals({_cell('Outcome')}, '{rules.LOOKS_WRONG}')", a)),
    ]
    actions: dict = {}
    for name, make in steps:
        actions[name] = make(after)
        after = name
    counts = {"users": f"@length(union(body('{names['Logins']}'), body('{names['Logins']}')))",
              "briefs_opened": f"@length(body('{names['Briefs']}'))",
              "questions_asked": f"@length(body('{names['Questions']}'))",
              "answered_straight_away": f"@length(body('{names['Straight']}'))",
              "not_understood": f"@length(body('{names['Not_understood']}'))",
              "errors": f"@length(body('{names['Errors']}'))",
              "looks_wrong_reports": f"@length(body('{names['Looks_wrong']}'))",
              "outcomes_logged": f"@length(body('{names['Logged']}'))",
              "agent_messages": f"@length(body('{names['Agent']}'))",
              "model_cost_eur": rules.MODEL_COST_EUR}
    actions[names["Figures"]] = {"type": "Compose", "runAfter": {after: ["Succeeded"]}, "inputs": counts}
    figures = f"outputs('{names['Figures']}')"
    row = {"dataset": "@parameters('site')", "table": "@parameters('weekly_list')",
           "item/Title": f"{label}, week of @{{formatDateTime(outputs('Week_start'), 'yyyy-MM-dd')}}",
           "item/Assistant": label, "item/WeekStart": "@{formatDateTime(outputs('Week_start'), 'yyyy-MM-dd')}",
           **{f"item/{column}": f"@{figures}?['{figure}']" for column, figure in FIGURES}}
    actions[names["Record"]] = connector_action(SHAREPOINT, "PostItem", row, {names["Figures"]: ["Succeeded"]})
    return actions, names["Record"]


def message() -> str:
    lines = ["<p><b>Assistant usage, week of @{formatDateTime(outputs('Week_start'), 'd MMM yyyy')}</b> "
             "(Monday to Sunday)</p>"]
    for key, (label, _, _) in ASSISTANTS.items():
        figure = lambda name: f"@{{outputs('Figures_{key}')?['{name}']}}"   # noqa: E731
        lines.append(f"<p><b>{label}</b>: {figure('users')} users, {figure('briefs_opened')} briefs opened, "
                     f"{figure('questions_asked')} questions ({figure('answered_straight_away')} answered straight "
                     f"away, {figure('not_understood')} not understood), {figure('errors')} errors, "
                     f"{figure('looks_wrong_reports')} \"looks wrong\" reports, {figure('outcomes_logged')} outcomes "
                     f"logged, {figure('agent_messages')} Teams agent messages.</p>")
    lines.append(f"<p>Model cost: EUR 0 ({rules.MODEL_COST_BASIS}).</p>")
    return "".join(lines)


def _teams(text: str, run_after: dict) -> dict:
    return connector_action(TEAMS, "PostMessageToConversation", {
        "poster": "Flow bot", "location": "Chat with Flow bot", "body/recipient": OWNER, "body/messageBody": text},
        run_after)


def flow_definition() -> dict:
    lookup = lambda title: f"<id of the '{title}' list>"   # noqa: E731
    week = {"This_Monday": f"@{THIS_MONDAY}",
            "Week_start": "@addDays(outputs('This_Monday'), -7)",
            "Week_start_utc": f"@formatDateTime(convertToUtc(outputs('Week_start'), '{TZ}'), 'yyyy-MM-ddTHH:mm:ssZ')",
            "Week_end_utc": f"@formatDateTime(convertToUtc(outputs('This_Monday'), '{TZ}'), 'yyyy-MM-ddTHH:mm:ssZ')"}
    actions, after = {}, ""
    for name, expression in week.items():
        actions[name] = {"type": "Compose", "runAfter": {after: ["Succeeded"]} if after else {}, "inputs": expression}
        after = name
    counted: dict = {}
    inner_after = ""
    for key, (label, asks, outcomes) in ASSISTANTS.items():
        more, last = assistant_actions(key, label, lookup(asks), lookup(outcomes), inner_after or "Week_end_utc")
        if not inner_after:   # the scope's first action has no predecessor inside the scope
            more[next(iter(more))]["runAfter"] = {}
        counted.update(more)
        inner_after = last
    actions["Count_and_record"] = {"type": "Scope", "runAfter": {after: ["Succeeded"]}, "actions": counted}
    actions["Post_summary"] = _teams(message(), {"Count_and_record": ["Succeeded"]})
    actions["Failure_alert"] = _teams("<p><b>Assistant usage weekly failed</b></p><p>No figures were recorded this "
                                      "week. Open the flow's run history to see which step failed.</p>",
                                      {"Count_and_record": ["Failed", "TimedOut"]})
    trigger = {"Recurrence": {"type": "Recurrence", "recurrence": {
        "frequency": "Week", "interval": 1, "timeZone": TZ, "startTime": "2026-12-07T07:00:00",
        "schedule": {"weekDays": ["Monday"], "hours": ["7"], "minutes": [0]}}}}
    return {"$schema": SCHEMA, "contentVersion": "1.0.0.0",
            "parameters": {"$authentication": {"defaultValue": {}, "type": "SecureObject"},
                           "$connections": {"defaultValue": {}, "type": "Object"},
                           "site": {"defaultValue": SITE, "type": "String"},
                           "weekly_list": {"defaultValue": lookup(WEEKLY_LIST), "type": "String"}},
            "triggers": trigger, "actions": actions, "outputs": {},
            "description": "Weekly usage of two assistants from their log lists: aggregates only, counted with the "
                           "usage report's definitions."}


def main() -> None:
    OUT.write_text(json.dumps(flow_definition(), indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT.name)


if __name__ == "__main__":
    main()
