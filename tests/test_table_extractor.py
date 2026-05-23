from app.sql.table_extractor import extract_table_dependencies


def test_extract_simple_table():
    out = extract_table_dependencies('SELECT * FROM Sales')
    assert 'Sales' in out or 'sales' in [x.lower() for x in out]


def test_extract_join_tables():
    out = extract_table_dependencies('SELECT * FROM a JOIN b ON a.id=b.id')
    low = {x.lower() for x in out}
    assert 'a' in low and 'b' in low


def test_extract_schema_qualified():
    out = extract_table_dependencies('SELECT * FROM dbo.VW_FR_Sales_Structure')
    assert any('vw_fr_sales_structure' in x.lower() for x in out)


def test_extract_db_schema_table():
    out = extract_table_dependencies('SELECT * FROM COPA_REV_ACC.dbo.VW_FR_Sales_Structure')
    assert any('copa_rev_acc.dbo.vw_fr_sales_structure' in x.lower() for x in out)


def test_cte_not_physical_table():
    out = extract_table_dependencies('WITH cte AS (SELECT * FROM real_table) SELECT * FROM cte')
    low = {x.lower() for x in out}
    assert 'real_table' in low
    assert 'cte' not in low
