import logging
import re

logger = logging.getLogger(__name__)

# SQL keywords that must not be captured as a table alias.
_KW = (
    r'where|group|order|having|union|join|from|select|on|and|or|not'
    r'|in|is|as|with|limit|top|inner|outer|left|right|cross|full|set'
    r'|between|like|exists|case|when|then|else|end|null|by|asc|desc'
)

# Matches:  FROM/JOIN  <table>  [alias]
# where alias is an optional single-word token that is NOT a SQL keyword.
# The negative lookahead at the end prevents the match when WITH ( already follows.
_PATTERN = re.compile(
    r'((?:from|join)\s+)'
    r'([\w\[\]\.]+)'
    r'(\s+(?:as\s+)?(?!(?:' + _KW + r')\b)\w+)?'
    r'(?!\s+with\s*\()',
    re.I,
)


def add_nolock_to_sqlserver_tables(sql: str) -> str:
    def repl(m: re.Match[str]) -> str:
        prefix, table, alias = m.group(1), m.group(2), m.group(3) or ''
        # Place WITH (NOLOCK) after the alias so the syntax is:
        #   FROM table [alias] WITH (NOLOCK)
        return f'{prefix}{table}{alias} WITH (NOLOCK)'

    try:
        return _PATTERN.sub(repl, sql)
    except Exception:
        logger.warning('Unable to safely add NOLOCK, returning original SQL')
        return sql
