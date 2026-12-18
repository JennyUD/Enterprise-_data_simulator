import uuid  # Generates unique identifiers

from datetime import datetime, timezone  # datetime holds dates and times; timezone provides UTC

from sqlalchemy import String, DateTime, JSON, Index  # Column types (String, DateTime, JSON) and database indexes
from sqlalchemy.orm import Mapped, mapped_column  # Mapped gives type hints; mapped_column defines a column

from app.database.connection import Base  # Parent class that all database models inherit from


class Event(Base):  # One Event object represents one row in the database

    __tablename__ = "events"  # Name of the table in the database

    id: Mapped[str] = mapped_column(  # Unique ID column, holding text
        String(36),  # Up to 36 characters, the length of a UUID with hyphens
        primary_key=True,  # Identifies each row; duplicates are not allowed
        default=lambda: str(uuid.uuid4())  # Makes a new random ID for each row
    )  # End of the id column

    source: Mapped[str] = mapped_column(  # System that sent the event, e.g. "erp"
        String(50),  # Text of up to 50 characters
        index=True  # Speeds up searching by source
    )  # End of the source column

    event_type: Mapped[str] = mapped_column(  # What happened, e.g. "order.created"
        String(100),  # Text of up to 100 characters
        index=True  # Speeds up searching by event type
    )  # End of the event_type column

    payload: Mapped[dict] = mapped_column(JSON)  # The event's details, stored as JSON

    created_at: Mapped[datetime] = mapped_column(  # When the event was created
        DateTime(timezone=True),  # Date and time that includes the timezone
        default=lambda: datetime.now(timezone.utc),  # Current UTC time, set when the row is inserted
        index=True  # Speeds up sorting and searching by time
    )  # End of the created_at column

    __table_args__ = (  # Extra settings for the table, written as a tuple
        Index("ix_events_source_created", "source", "created_at"),  # Combined index: one source's events in time order
    )  # End of the table settings; the trailing comma above makes this a tuple