from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    cookie_secure: bool = True

    # WhatsApp. Sem estas variáveis a API sobe, mas o webhook e a conexão ficam desligados.
    whatsapp_app_secret: str = ""
    whatsapp_verify_token: str = ""
    whatsapp_api_version: str = ""
    encryption_key: str = ""
    redis_url: str = ""
