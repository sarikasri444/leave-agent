# LeaveAgentCapstone (LangGraph + MCP + Streamlit)

## What students learn
- LangGraph: graph-based workflow with branching + retries
- Multi-agent mindset: planner, checkers, decider, updater, notifier
- MCP idea: stable tool contracts + swappable implementations
- Human-in-the-loop: admin approves escalated requests
- Failure simulation: show retries + auto-escalation

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Demo scenarios
- S002 -> attendance 68% -> ESCALATED (needs admin)
- S003 -> leave balance 0 -> REJECTED
- Enable failure simulation -> retries -> possible auto-escalation
