from app.config import get_settings


class SchemaReader:
    def __init__(self) -> None:
        self.settings = get_settings()

    def read_schema_chunks(self) -> list[dict]:
        if self.settings.sqlserver_mock_mode:
            return [
                {'object_type': 'view', 'database_name': 'COPA_REV_ACC', 'schema_name': 'dbo', 'table_name': 'VW_FR_Sales_Structure', 'column_name': None, 'text': 'VW_FR_Sales_Structure columns ISSUE_DATE, REGION_DESC, COUNTRY_CODE, NET_SALES_USD', 'tags': ['sales']},
                {'object_type': 'view', 'database_name': 'COPA_REV_ACC', 'schema_name': 'dbo', 'table_name': 'VW_FR_flown_Structure', 'column_name': None, 'text': 'VW_FR_flown_Structure columns Booking_flight_date, Net_revenue, REGION_DESC', 'tags': ['flown']},
                {'object_type': 'view', 'database_name': 'COPA_REV_ACC', 'schema_name': 'dbo', 'table_name': 'VW_FR_Gross_vs_Prorate_Structure', 'column_name': None, 'text': 'VW_FR_Gross_vs_Prorate_Structure columns Booking_flight_date, Net_revenue, Gross_revenue', 'tags': ['forecast']},
            ]

        from sqlalchemy import create_engine, text
        from urllib.parse import quote_plus

        conn_str = (
            f"DRIVER={{{self.settings.sqlserver_driver}}};"
            f"SERVER={self.settings.sqlserver_host},{self.settings.sqlserver_port};"
            f"DATABASE={self.settings.sqlserver_database};"
            f"UID={self.settings.sqlserver_user};PWD={self.settings.sqlserver_password};"
            f"Encrypt={self.settings.sqlserver_encrypt};"
            f"TrustServerCertificate={self.settings.sqlserver_trust_cert};"
            f"ApplicationIntent=ReadOnly;"
            f"Connection Timeout={self.settings.sqlserver_timeout};"
        )
        engine = create_engine(f"mssql+pyodbc:///?odbc_connect={quote_plus(conn_str)}")
        chunks: list[dict] = []
        with engine.connect() as conn:
            tables = conn.execute(text("SELECT TABLE_CATALOG, TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE FROM INFORMATION_SCHEMA.TABLES"))
            for row in tables:
                chunks.append({
                    'object_type': 'view' if 'VIEW' in row.TABLE_TYPE else 'table',
                    'database_name': row.TABLE_CATALOG,
                    'schema_name': row.TABLE_SCHEMA,
                    'table_name': row.TABLE_NAME,
                    'column_name': None,
                    'text': f"{row.TABLE_SCHEMA}.{row.TABLE_NAME}",
                    'tags': ['schema'],
                })
            cols = conn.execute(text("SELECT TABLE_CATALOG, TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME, DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS"))
            for row in cols:
                chunks.append({
                    'object_type': 'column',
                    'database_name': row.TABLE_CATALOG,
                    'schema_name': row.TABLE_SCHEMA,
                    'table_name': row.TABLE_NAME,
                    'column_name': row.COLUMN_NAME,
                    'text': f"{row.TABLE_SCHEMA}.{row.TABLE_NAME}.{row.COLUMN_NAME} ({row.DATA_TYPE})",
                    'tags': ['column'],
                })
        return chunks
