# Runbook: assistant usage weekly (Power Automate)

One page for whoever runs the flow: what it needs, what a normal week looks like, what to do when it fails, how to rerun
it and who to tell.

| Item | Detail |
|---|---|
| Owner | The assistant's owner, who gets the summary and every failure alert |
| Schedule | Mondays at 07:00, Irish time. Switched on 1 Dec 2026; first scheduled run 7 Dec 2026 |
| Inputs | Each assistant's asks list and outcomes list on the BI team site, for the week before (Monday to Sunday) |
| Outputs | One row per assistant in the "Assistant Usage Weekly" list, and a Teams message to the owner with the figures |
| Runs on | The owner's own SharePoint and Teams connections, in the tenant. No PC is involved |
| Checks | For the first four weekly runs, the owner checks the figures by hand against the Python usage report for the same week |

## A normal week

At 07:00 on Monday the flow counts the week just ended for both assistants. It adds a row for each to the weekly list
and posts the figures to the owner in Teams. Model cost is always EUR 0: no model is called.

## When it fails

| What you see | Likely cause | What to do |
|---|---|---|
| A Teams alert: "Assistant usage weekly failed" | A connection has expired, a list was renamed or moved, or SharePoint throttled the request | Open the flow's run history and find the failed step. Re-sign the connection (Power Automate > Connections), or fix the list in the generator and redeploy. Then rerun |
| No message at all on Monday | The flow is off, or the trigger didn't fire | Check the flow is on and look at its run history, then run it by hand |
| Figures that look wrong | A log list's columns changed | Compare with the Python usage report for the same week, fix the column names in the generator, redeploy and rerun |

## How to rerun

Run the flow by hand from its page on any day of the same week: it always counts the Monday-to-Sunday week before the
current one. Each run adds a new row, so delete the earlier row for that week first.

## Who to tell

The owner gets every alert. If a week's figures will be late, tell anyone who reads the weekly list.
