from app.agent.state import AgentState


def final_response(state: AgentState) -> AgentState:
    state['final_answer'] = {
        'thread_id': state.get('thread_id'),
        'answer': state.get('result_summary') or 'Unable to produce an answer',
        'sql': state.get('validated_sql'),
        'cache_hit': state.get('cache_hit', False),
        'cache_id': state.get('cache_id'),
        'row_count': state.get('row_count'),
        'preview': state.get('dataframe_preview') or [],
        'summary': state.get('result_summary'),
        'errors': state.get('errors', []),
    }
    return state
