from __future__ import annotations

import time
from dataclasses import dataclass

import pandas as pd

from app.config import get_settings
from app.sql.safety import validate_select_sql


@dataclass
class SQLExecutionResult:
    dataframe: pd.DataFrame
    row_count: int
    execution_ms: int


class SQLServerClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _mock_sales_df(self) -> pd.DataFrame:
        return pd.DataFrame([
            {'ISSUE_DATE': '2025-09-01', 'REGION_DESC': 'APAC', 'COUNTRY_CODE': 'IN', 'NET_SALES_USD': 1200.0},
            {'ISSUE_DATE': '2025-09-02', 'REGION_DESC': 'EMEA', 'COUNTRY_CODE': 'DE', 'NET_SALES_USD': 950.0},
            {'ISSUE_DATE': '2025-09-03', 'REGION_DESC': 'APAC', 'COUNTRY_CODE': 'SG', 'NET_SALES_USD': 800.0},
        ])

    def _mock_execute(self, sql: str) -> pd.DataFrame:
        lowered = sql.lower()
        if 'vw_fr_flown_structure' in lowered:
            return pd.DataFrame([
                {'Booking_flight_date': '2024-12-01', 'Net_revenue': 2200.0, 'REGION_DESC': 'APAC'},
                {'Booking_flight_date': '2024-12-01', 'Net_revenue': 1700.0, 'REGION_DESC': 'EMEA'},
            ])
        if 'vw_fr_gross_vs_prorate_structure' in lowered:
            return pd.DataFrame([
                {'Booking_flight_date': '2025-06-01', 'Net_revenue': 4100.0, 'Gross_revenue': 4600.0}
            ])
        return self._mock_sales_df()

    def execute_select(self, sql: str) -> SQLExecutionResult:
        ok, err = validate_select_sql(sql)
        if not ok:
            raise ValueError(err)
        safe_sql = sql.strip().rstrip(';')
        start = time.perf_counter()
        if self.settings.sqlserver_mock_mode:
            df = self._mock_execute(safe_sql)
        else:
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
            with engine.connect() as conn:
                df = pd.read_sql(text(safe_sql), conn)
        ms = int((time.perf_counter() - start) * 1000)
        return SQLExecutionResult(dataframe=df, row_count=len(df), execution_ms=ms)
