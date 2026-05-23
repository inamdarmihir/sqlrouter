from app.agent.state import AgentState
from app.cache.result_store import ResultStore
from app.config import get_settings
from app.db.sqlserver import SQLServerClient


def execute_sql(state: AgentState, sql_client: SQLServerClient, result_store: ResultStore) -> AgentState:
    if state.get('errors'):
        return state
    if state.get('cache_hit'):
        if state.get('result_pointer'):
            df = result_store.load(state['result_pointer'])
            preview_rows = get_settings().result_preview_rows
            state['dataframe_preview'] = df.head(preview_rows).to_dict(orient='records')
            state['columns'] = [str(c) for c in df.columns]
            state['row_count'] = int(len(df))
            state['execution_ms'] = 0
        return state

    sql = state.get('validated_sql')
    if not sql:
        state.setdefault('errors', []).append('Validated SQL missing')
        return state
    result = sql_client.execute_select(sql)
    preview_rows = get_settings().result_preview_rows
    state['dataframe_preview'] = result.dataframe.head(preview_rows).to_dict(orient='records')
    state['columns'] = [str(c) for c in result.dataframe.columns]
    state['row_count'] = result.row_count
    state['execution_ms'] = result.execution_ms
    return state
