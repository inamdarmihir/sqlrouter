from app.agent.state import AgentState
from app.llm.base import BaseLLMService


def generate_sql(state: AgentState, llm: BaseLLMService, business_rules: list[str]) -> AgentState:
    state['generated_sql'] = llm.generate_sql(state.get('user_query', ''), state.get('schema_context', []), business_rules)
    return state
