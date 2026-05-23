import re

DANGEROUS = [
    'insert', 'update', 'delete', 'merge', 'drop', 'alter', 'create', 'truncate',
    'exec', 'execute', 'grant', 'revoke',
]
# xp_ extended stored procedures are matched as a prefix (not a whole-word boundary)
_XP_PATTERN = re.compile(r'xp_\w+')
SAFE_SQL_PATTERN = re.compile(r"^[a-zA-Z0-9_%\s\.\,\[\]\(\)\*\+\-\/<>=!\?':]+$")


def _strip_strings(sql: str) -> str:
    return re.sub(r"'[^']*'", "''", sql)


def validate_select_sql(sql: str) -> tuple[bool, str | None]:
    raw = sql.strip()
    if not raw:
        return False, 'SQL is empty'
    lowered = raw.lower()
    if '--' in lowered or '/*' in lowered or '*/' in lowered:
        return False, 'Comments are not allowed'
    if ';' in lowered[:-1]:
        return False, 'Multiple statements are not allowed'
    core = lowered[:-1].strip() if lowered.endswith(';') else lowered
    if not (core.startswith('select') or core.startswith('with')):
        return False, 'Only SELECT statements are allowed'
    text = _strip_strings(core)
    for kw in DANGEROUS:
        if re.search(rf'\b{kw}\b', text):
            return False, f'Dangerous keyword detected: {kw}'
    if _XP_PATTERN.search(text):
        return False, 'Dangerous keyword detected: xp_'
    if re.search(r'sp_\w+', text):
        return False, 'Stored procedures are not allowed'
    if re.search(r'declare|set\s+@', text):
        return False, 'Dynamic SQL patterns are not allowed'
    if not SAFE_SQL_PATTERN.fullmatch(core):
        return False, 'SQL contains unsupported characters'
    return True, None
