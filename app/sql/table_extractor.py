import re
from typing import Iterable


def extract_table_dependencies(sql: str) -> list[str]:
    try:
        import sqlglot
        from sqlglot import exp

        expr = sqlglot.parse_one(sql, read='tsql')
        cte_names = {c.alias_or_name.lower() for c in expr.find_all(exp.CTE)}
        tables: set[str] = set()
        for t in expr.find_all(exp.Table):
            name = '.'.join(part for part in [t.catalog, t.db, t.name] if part)
            if t.name and t.name.lower() not in cte_names and name:
                tables.add(name)
        return sorted(tables)
    except Exception:
        pattern = re.compile(r'(?:from|join)\s+([\w\[\]\.]+)', re.I)
        return sorted({m.group(1).strip('[]') for m in pattern.finditer(sql)})


def tables_compatible(required: Iterable[str], candidate: Iterable[str]) -> bool:
    req = {t.lower() for t in required}
    cand = {t.lower() for t in candidate}
    return req.issubset(cand)
