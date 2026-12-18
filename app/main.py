import asyncio  # Python's library for running tasks concurrently
from pathlib import Path  # Handles file paths in a way that works on any operating system

from fastapi import FastAPI  # The web framework that builds the API
from fastapi.responses import FileResponse  # Sends a file (the dashboard page) as the response

from app.api.history import router as history_router  # Routes for /history/{source}
from app.api.stream import router as stream_router  # Routes for /stream/{source}
from app.generators.engine import run_simulator  # The function that generates and saves events

app = FastAPI(title="Enterprise Data Simulator")  # Create the app; the title appears in Swagger UI
app.include_router(stream_router)  # Add the live stream routes to the app
app.include_router(history_router)  # Add the history routes to the app

engine_task: asyncio.Task | None = None  # Holds the running engine task; None means it has never been started


def is_running() -> bool:  # Reports whether the engine is currently running
    return engine_task is not None and not engine_task.done()  # True only if a task exists and hasn't finished or been cancelled


@app.get("/", include_in_schema=False)  # Handles GET /; include_in_schema=False hides it from Swagger
async def dashboard():  # Serves the dashboard page
    return FileResponse(Path(__file__).with_name("dashboard.html"))  # Send dashboard.html, found in the same folder as main.py


@app.get("/engine/status")  # Handles GET /engine/status
async def engine_status():  # Lets the dashboard ask whether the engine is on
    return {"running": is_running()}  # Reply with {"running": true} or {"running": false}


@app.post("/engine/start")  # Handles POST /engine/start
async def start_engine():  # Starts the engine
    global engine_task  # We're assigning to the module-level variable, not creating a local one
    if not is_running():  # Only start it if it isn't already running
        engine_task = asyncio.create_task(run_simulator())  # Launch the simulator in the background and keep a reference to it
    return {"running": True}  # Reply that the engine is running


@app.post("/engine/stop")  # Handles POST /engine/stop
async def stop_engine():  # Stops the engine
    if is_running():  # Only act if it's running
        engine_task.cancel()  # Ask the task to stop
        try:  # Cancelling raises an error that we expect
            await engine_task  # Wait until the task has actually finished stopping
        except asyncio.CancelledError:  # The normal result of a cancel
            pass  # Nothing to do, so ignore it
    return {"running": False}  # Reply that the engine is stopped