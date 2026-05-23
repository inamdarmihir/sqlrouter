from app.agent.state import AgentState
from app.sql.nolock import add_nolock_to_sqlserver_tables
from app.sql.normalizer import normalize_sql
from app.sql.safety import validate_select_sql
from app.sql.table_extractor import extract_table_dependencies


def validate_sql(state: AgentState) -> AgentState:
    sql = state.get('generated_sql') or ''
    ok, err = validate_select_sql(sql)
    if not ok:
        state.setdefault('errors', []).append(err or 'Invalid SQL')
        return state
    validated = add_nolock_to_sqlserver_tables(sql)
    ok2, err2 = validate_select_sql(validated)
    if not ok2:
        state.setdefault('errors', []).append(err2 or 'Invalid SQL after NOLOCK')
        return state
    state['validated_sql'] = validated
    state['normalized_sql'] = normalize_sql(validated)
    state['table_dependencies'] = extract_table_dependencies(validated)
    return state
