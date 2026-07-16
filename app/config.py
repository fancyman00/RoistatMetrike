import os
from typing import Dict, List

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict
from requests import get

DOTENV = os.path.join(os.path.dirname(__file__), ".env")


class Settings(BaseSettings):
    ROISTAT_API_KEY: str
    ROISTAT_API_URL: str
    ROISTAT_PROJECT: str

    SQLITE_DATABASE_ENGINE: str
    SQLITE_DATABASE_PATH: str

    METRIKA_OAUTH_KEY: str
    METRIKA_EVENTS_FIELDS: str
    METRIKA_VISITS_FIELDS: str
    METRIKA_API: str
    METRIKA_COUNTER: int
    
    BITRIX_PARAMS_UPDATE_URL: str
  
    
    @property
    def metrika_counters(self) -> Dict[int, Dict]:
        response = get(
            "https://api-metrika.yandex.net/management/v1/counters",
            headers={
                "Authorization": f"OAuth {self.METRIKA_OAUTH_KEY}",
            },
        )
        data = response.json()
        return {counter.get("id", None): counter for counter in data.get("counters", [])}
    
    
    @computed_field
    @property
    def database_url(self) -> str:
        return f"{self.SQLITE_DATABASE_ENGINE}:///{self.SQLITE_DATABASE_PATH}"

    def roistat_deal_url(self, project: int) -> str:
        return f"{self.ROISTAT_API_URL}/project/integration/order/list?project={project}"

    def roistat_list_orders_url(self, project: int) -> str:
        return f"{self.ROISTAT_API_URL}/project/analytics/list-orders?project={project}"

    
    @computed_field
    @property
    def metrika_api_url(self) -> str:
        return f"{self.METRIKA_API}/{self.METRIKA_COUNTER}"

    model_config = SettingsConfigDict(env_file=DOTENV)


settings = Settings()


def get_config():
    return settings
