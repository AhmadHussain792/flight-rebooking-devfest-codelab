"""adk web app: the Disruption Agent on its own (step 3)."""
from agents.config import SMALL_MODEL, with_retry
from agents.disruption import disruption_agent

root_agent = disruption_agent(with_retry(SMALL_MODEL))
