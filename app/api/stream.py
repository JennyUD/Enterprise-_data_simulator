import asyncio  # Provides asyncio.wait_for and the timeout error used below
import json  # Converts Python dictionaries into JSON text

from fastapi import APIRouter, HTTPException, Query  # Tools for defining routes, errors and URL parameters
from fastapi.responses import StreamingResponse  # A response that sends data piece by piece

from app.generators.engine import INTERVALS  # The valid source names (erp, crm, ...)
from app.services.stream_manager import stream_manager  # The shared object that delivers new events

router = APIRouter()  # A group of routes that main.py plugs into the app


async def event_stream(source: str | None, limit: int | None = None):  # Generator that yields stream text; None means no filter or no limit
    sent = 0  # Counts events sent to this viewer
    queue = stream_manager.subscribe()  # Join the stream and get this viewer's own queue
    try:  # Ensures the cleanup below always runs
        yield ": connected\n\n"  # First message; a line starting with ":" is a comment that browsers ignore
        while limit is None or sent < limit:  # Keep going forever, or until the limit is reached
            try:  # Wait for an event, but not forever
                event = await asyncio.wait_for(queue.get(), timeout=15)  # Take the next event, waiting at most 15 seconds
            except asyncio.TimeoutError:  # Nothing arrived in 15 seconds
                yield ": keep-alive\n\n"  # Send a comment so the connection isn't dropped as idle
                continue  # Go back to waiting

            if source is None or event["source"] == source:  # Send it if there's no filter or the source matches
                yield f"data: {json.dumps(event)}\n\n"  # Send the event as one server-sent event
                sent += 1  # Count it toward the limit
    finally:  # Runs when the viewer disconnects or the limit is reached
        stream_manager.unsubscribe(queue)  # Remove this viewer's queue so it stops collecting events


@router.get("/stream/{source}")  # Handles GET /stream/all, /stream/erp, etc.; {source} comes from the URL
async def stream(source: str, limit: int | None = Query(None, ge=1, le=100)):  # Optional ?limit= from 1 to 100
    if source != "all" and source not in INTERVALS:  # Reject names that aren't "all" or a real source
        raise HTTPException(status_code=404, detail=f"Unknown source: {source}")  # Send a 404 error with a message

    return StreamingResponse(  # Start sending the response in pieces
        event_stream(None if source == "all" else source, limit),  # "all" becomes no filter; otherwise filter by that source
        media_type="text/event-stream",  # Tells the browser this is a server-sent events stream
        headers={"Cache-Control": "no-cache"},  # Stops browsers and proxies from storing the stream
    )  # End of the response