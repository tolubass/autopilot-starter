"""The agents: small, independent components, each with one job (search, matching, resume, approval, tracking, notification).

They share only the data models in autopilot.core and never import one another, so any of them can be replaced without touching the rest.
The orchestrator (autopilot.orchestrator) is the only place that wires them together.
"""
