"""The usage measures' rules, as the assistant's own usage report defines them. The flow is generated from these, so
the flow and the report can't count differently."""

QUESTION_SOURCES = ("ask", "agent")                     # a question: typed in the app's ask box, or sent to the agent
STRAIGHT = ("store", "route", "scorecard", "next", "gaps", "help")   # answered straight away
NOT_UNDERSTOOD = "none"                                 # the fixed "not understood" reply
ERROR = "error"                                         # the agent couldn't reach the brief
BRIEF = "store"                                         # a store's brief was shown
AGENT = "agent"                                         # a message to the Teams agent
LOOKS_WRONG = "looks wrong"                             # a rep flagged a figure
MODEL_COST_EUR = 0.0
MODEL_COST_BASIS = "no language model is called: every reply is written in advance by Python"
