from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    log_level: str = "INFO"
    # Fuso do usuário: define o "hoje" (e o ciclo atual), já que o container
    # roda em UTC e o dia vira às 21h no Brasil.
    timezone: str = "America/Sao_Paulo"


settings = Settings()
