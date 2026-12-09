from pydantic_settings import BaseSettings, SettingsConfigDict
# import os

# from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
# load_dotenv()

# database_url = os.getenv("DATABASE_URL")

class Settings(BaseSettings):
  database_url: str

  model_config=SettingsConfigDict(
    env_file=".env",
    extra="ignore"
  )

settings = Settings()

# The engine manages database connectivity and connection pooling.
engine = create_engine(
  settings.database_url,
  pool_pre_ping=True
)


# A session represents a unit of work with the database.

# We use sessions to insert, update, query and commit records.
SessionLocal = sessionmaker(
  bind=engine,
  autoflush=False,
  expire_on_commit=False
)
