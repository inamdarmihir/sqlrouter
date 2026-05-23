from app.agent.state import AgentState
from app.llm.base import BaseLLMService


def summarize_result(state: AgentState, llm: BaseLLMService) -> AgentState:
    if state.get('errors'):
        return state
    state['result_summary'] = llm.summarize(
        question=state.get('user_query', ''),
        sql=state.get('validated_sql') or '',
        row_count=state.get('row_count') or 0,
        columns=state.get('columns', []),
        preview_rows=state.get('dataframe_preview') or [],
    )
    return state
