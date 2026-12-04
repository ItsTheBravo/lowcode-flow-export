# Low-code as code: a Power Automate flow and a Copilot Studio topic

[![ci](https://github.com/ItsTheBravo/lowcode-flow-export/actions/workflows/ci.yml/badge.svg)](https://github.com/ItsTheBravo/lowcode-flow-export/actions/workflows/ci.yml) [![Runs from a clean clone](https://github.com/ItsTheBravo/lowcode-flow-export/actions/workflows/run-from-clone.yml/badge.svg)](https://github.com/ItsTheBravo/lowcode-flow-export/actions/workflows/run-from-clone.yml)

Low-code flows are usually built by clicking, which makes them hard to review, test or rebuild. These two parts of a
live field-rep assistant are generated from code instead, so their logic can be read, compared and tested like any
other code. This is a sanitised export: the tenant's site, lists, owner and connections are placeholders, and the two
client teams' assistants are called Assistant A and Assistant B.

```mermaid
flowchart LR
  T["Every Monday, 07:00<br/>Irish time"] --> W["Work out last week<br/>Monday to Sunday"]
  W --> S["For each assistant: read its asks and outcomes lists,<br/>count users, briefs, questions, answered straight away,<br/>not understood, errors, outcomes, 'looks wrong'"]
  S -- "succeeded" --> R["One row per assistant<br/>in the weekly list"]
  R --> M["Teams message to the owner<br/>with the figures"]
  S -- "failed or timed out" --> A["Teams alert to the owner"]
```

## What's here

| File | What it is |
|---|---|
| [flow/usage_weekly.json](flow/usage_weekly.json) | The weekly usage flow's definition, as Power Automate stores it: a weekly trigger, 7 top-level actions and 28 counting steps in one scope |
| [flow/make_flow.py](flow/make_flow.py) | The generator that writes it |
| [flow/rules.py](flow/rules.py) | The counting rules, the same as the assistant's Python usage report, so the flow and the report count the same way |
| [topic/fallback-topic.yaml](topic/fallback-topic.yaml) | The assistant's Copilot Studio topic. Every message goes to one flow; the topic sends the reply back unchanged and keeps the open store for follow-up questions |
| [RUNBOOK.md](RUNBOOK.md) | One page for whoever runs the flow: schedule, inputs, failure steps, rerun and who to tell |

## How it was tested

- **6 tests** cover:
  - the committed definition is exactly what the generator writes;
  - the schedule;
  - each assistant counted by the report's rules and recorded once;
  - a summary on success and an alert on failure;
  - no tenant identifier left: no real GUID, email address or host;
  - the topic is a valid fallback dialog that calls one flow.
- **The same as the deployed flow.** On 4 Dec 2026 this generator's output was compared with the generator behind the
  deployed flow. Triggers, actions and expressions were identical, apart from the names and placeholders.
- **First live runs.** The flow was switched on on 1 Dec 2026. Its first four weekly runs are checked by hand against
  the Python report.

## How to run it

You need Git and Python 3.12.

**Windows (PowerShell)**
```powershell
git clone https://github.com/ItsTheBravo/lowcode-flow-export.git
cd lowcode-flow-export
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt pytest
python -m flow.make_flow
python -m pytest -q
```
If PowerShell blocks `Activate.ps1`, skip it and type `.venv\Scripts\python` in place of `python`.

**macOS**
```bash
git clone https://github.com/ItsTheBravo/lowcode-flow-export.git
cd lowcode-flow-export
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt pytest
python -m flow.make_flow
python -m pytest -q
```

Deploying the flow needs a Power Automate environment and your own SharePoint and Teams connections. The original
generator creates it through the Power Automate API; that step isn't included here. The `run-from-clone` workflow runs
the steps above on Windows and macOS whenever this section or the requirements change.

## What this proves

- Low-code orchestration done as code: a scheduled Power Automate flow and a Copilot Studio topic, generated, reviewed
  and tested like software.
- One definition per measure, shared by the flow and the Python report, so the two can't count differently.
- Built to be run: a failure path, a weekly record and a one-page runbook.

Built with GitHub Copilot.
