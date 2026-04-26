from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql://agentobs:agentobs@localhost:5432/agentobs"
    assembler_poll_interval: float = 5.0
    run_timeout_seconds: int = 600

    class Config:
        env_prefix = "AGENTOBS_"

settings = Settings()
