from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # This matches the variable name in your .env file
    DATABASE_URL: str

    class Config:
        # This tells Pydantic to read from the .env file automatically
        env_file = ".env"

# We initialize it here so we can import 'settings' elsewhere
settings = Settings()