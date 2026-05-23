from app.sql.safety import validate_select_sql


def test_reject_drop_table():
    ok, _ = validate_select_sql('DROP TABLE t')
    assert not ok


def test_reject_delete():
    ok, _ = validate_select_sql('DELETE FROM t')
    assert not ok


def test_reject_update():
    ok, _ = validate_select_sql('UPDATE t SET x=1')
    assert not ok


def test_reject_exec():
    ok, _ = validate_select_sql('EXEC sp_who')
    assert not ok


def test_reject_insert():
    ok, _ = validate_select_sql('INSERT INTO t(a) VALUES(1)')
    assert not ok


def test_reject_merge():
    ok, _ = validate_select_sql('MERGE t USING u ON 1=1 WHEN MATCHED THEN UPDATE SET a=1')
    assert not ok


def test_reject_alter():
    ok, _ = validate_select_sql('ALTER TABLE t ADD x INT')
    assert not ok


def test_reject_create():
    ok, _ = validate_select_sql('CREATE TABLE t(a INT)')
    assert not ok


def test_allow_select():
    ok, _ = validate_select_sql('SELECT * FROM t')
    assert ok


def test_allow_select_with_cte():
    ok, _ = validate_select_sql('WITH a AS (SELECT 1 AS x) SELECT * FROM a')
    assert ok


def test_reject_multi_statement_unsafe():
    ok, _ = validate_select_sql('SELECT 1; DROP TABLE x;')
    assert not ok
