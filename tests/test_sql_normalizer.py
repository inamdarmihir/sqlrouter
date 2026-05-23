from app.sql.normalizer import normalize_sql


def test_string_literals_become_placeholder():
    out = normalize_sql("SELECT * FROM t WHERE a = 'hello'")
    assert '?' in out


def test_numeric_literals_become_placeholder():
    out = normalize_sql('SELECT * FROM t WHERE a = 123')
    assert '?' in out


def test_date_literals_become_placeholder():
    out = normalize_sql("SELECT * FROM t WHERE dt = '2025-01-01'")
    assert '?' in out


def test_whitespace_collapses():
    out = normalize_sql('SELECT   *   FROM    t')
    assert out == 'select * from t'


def test_comments_are_stripped():
    out = normalize_sql('SELECT * FROM t -- comment')
    assert '--' not in out


def test_semicolon_removed():
    out = normalize_sql('SELECT * FROM t;')
    assert not out.endswith(';')
