import logging
import re

logger = logging.getLogger(__name__)


def add_nolock_to_sqlserver_tables(sql: str) -> str:
    pattern = re.compile(r'((?:from|join)\s+)([\w\[\]\.]+)(\s+(?:as\s+)?\w+)?(?!\s+with\s*\()', re.I)

    def repl(match: re.Match[str]) -> str:
        prefix, table, alias = match.group(1), match.group(2), match.group(3) or ''
        return f"{prefix}{table} WITH (NOLOCK){alias}"

    try:
        return pattern.sub(repl, sql)
    except Exception:
        logger.warning('Unable to safely add NOLOCK, returning original SQL')
        return sql
