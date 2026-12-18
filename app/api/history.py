from typing import Literal  # Lets us list the exact values a variable is allowed to have
from fastapi import APIRouter, Query  # APIRouter groups routes; Query sets rules for URL parameters
from sqlalchemy import select  # Builds a SELECT database query
from app.database.connection import SessionLocal  # Factory that opens database sessions
from app.database.models import Event  # The model that maps to the events table

router = APIRouter()  # A group of routes that main.py plugs into the app
Source = Literal["all", "erp", "crm", "finance", "hr", "cloud", "files"]  # The only valid sources; Swagger shows them as a dropdown

@router.get("/history/{source}")  # Handles GET /history/all, /history/erp, etc.; {source} comes from the URL
async def history(source: Source, limit: int = Query(10, ge=1, le=100)):  # source must be a valid name; ?limit= defaults to 10, range 1 to 100
    query = select(Event).order_by(Event.created_at.desc()).limit(limit)  # Select events, newest first, keeping only `limit` rows
    if source != "all":  # Is a specific source requested?
        query = query.where(Event.source == source)  # Keep only events from that source
    async with SessionLocal() as session:  # Open a database session; it closes automatically afterwards
        events = (await session.scalars(query)).all()  # Run the query and collect the matching Event objects into a list
    return [{"id": e.id, "source": e.source, "event_type": e.event_type,  # Turn each Event into a dictionary FastAPI can send as JSON
             "payload": e.payload, "created_at": e.created_at} for e in events]  # Include its details and timestamp; repeat for every event