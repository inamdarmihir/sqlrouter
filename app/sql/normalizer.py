import re
import sqlparse


def normalize_sql(sql: str) -> str:
    text = re.sub(r'/\*.*?\*/', ' ', sql, flags=re.S)
    text = re.sub(r'--.*?$', ' ', text, flags=re.M)
    text = re.sub(r"N?'[^']*'", '?', text)
    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", '?', text)
    text = re.sub(r'\b\d+(?:\.\d+)?\b', '?', text)
    text = sqlparse.format(text, keyword_case='lower', strip_comments=True, reindent=False)
    text = re.sub(r'\s+', ' ', text).strip()
    if text.endswith(';'):
        text = text[:-1].strip()
    return text
