from app.config import get_settings
from app.llm.base import BaseLLMService


class AzureOpenAILLMService(BaseLLMService):
    def __init__(self) -> None:
        self.settings = get_settings()
        self._client = None
        if self.settings.azure_openai_endpoint and self.settings.azure_openai_api_key and self.settings.azure_openai_deployment_name:
            try:
                from langchain_openai import AzureChatOpenAI
                self._client = AzureChatOpenAI(
                    azure_endpoint=self.settings.azure_openai_endpoint,
                    api_key=self.settings.azure_openai_api_key,
                    api_version=self.settings.azure_openai_api_version,
                    deployment_name=self.settings.azure_openai_deployment_name,
                    temperature=0,
                )
            except Exception:
                self._client = None

    def _fallback_sql(self, question: str) -> str:
        q = question.lower()
        if 'flown' in q:
            return "SELECT TOP 50 Booking_flight_date, REGION_DESC, SUM(Net_revenue) AS Net_revenue FROM COPA_REV_ACC.dbo.VW_FR_flown_Structure WITH (NOLOCK) GROUP BY Booking_flight_date, REGION_DESC"
        if 'forecast' in q or 'prorate' in q or 'gross' in q:
            return "SELECT TOP 50 Booking_flight_date, SUM(Net_revenue) AS Net_revenue, SUM(Gross_revenue) AS Gross_revenue FROM COPA_REV_ACC.dbo.VW_FR_Gross_vs_Prorate_Structure WITH (NOLOCK) GROUP BY Booking_flight_date"
        return "SELECT TOP 50 ISSUE_DATE, REGION_DESC, SUM(NET_SALES_USD) AS NET_SALES_USD FROM COPA_REV_ACC.dbo.VW_FR_Sales_Structure WITH (NOLOCK) GROUP BY ISSUE_DATE, REGION_DESC"

    def generate_sql(self, question: str, schema_context: list[dict], business_rules: list[str]) -> str:
        if self._client is None:
            return self._fallback_sql(question)
        schema_text = "\n".join(
            c.get('payload', {}).get('text', '') if isinstance(c, dict) else str(c) for c in schema_context
        )
        prompt = (
            'Generate SQL Server SELECT only. No markdown. No explanation. '
            f'Question: {question}\nSchema: {schema_text}\nRules: {business_rules}'
        )
        return str(self._client.invoke(prompt).content).strip()

    def summarize(self, question: str, sql: str, row_count: int, columns: list[str], preview_rows: list[dict]) -> str:
        if self._client is None:
            return f"Found {row_count} rows for: {question}. Columns: {', '.join(columns[:6])}."
        prompt = (
            'Provide a concise business summary in 1-3 sentences. '
            f'Question: {question}\nSQL: {sql}\nRow count: {row_count}\nColumns: {columns}\nPreview: {preview_rows[:5]}'
        )
        return str(self._client.invoke(prompt).content).strip()
