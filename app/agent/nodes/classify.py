from app.agent.state import AgentState


def classify_intent(state: AgentState) -> AgentState:
    q = state.get('user_query', '').lower()
    if not q:
        state['intent'] = 'invalid'
        state.setdefault('errors', []).append('Question is empty')
    elif any(w in q for w in ['sales', 'revenue', 'region', 'country', 'sql', 'show', 'total', 'weekly', 'forecast']):
        state['intent'] = 'analytics'
    else:
        state['intent'] = 'non_analytics'
    return state
