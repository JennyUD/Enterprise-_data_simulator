import os  # Gives access to environment variables

from dotenv import load_dotenv  # Reads settings from a .env file
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker  # Async database tools
from sqlalchemy.orm import DeclarativeBase  # SQLAlchemy's starting point for database models

load_dotenv()  # Load the values in .env, such as DATABASE_URL


class Base(DeclarativeBase):  # Parent class for models such as Event; it keeps track of their tables
    pass  # Nothing extra to add


engine = create_async_engine(os.environ["DATABASE_URL"])  # Manages database connections; KeyError if the URL is missing
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)  # Makes sessions; objects stay readable after saving