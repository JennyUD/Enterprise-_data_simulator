import asyncio  # Python's library for running async code

from app.database.connection import engine  # SQLAlchemy async engine (manages database connections)
from app.database.models import Event  # Importing the model registers the events table with SQLAlchemy


async def main():  # Async function that does the work
    async with engine.begin() as conn:  # Open a connection inside a transaction; it commits when the block ends
        await conn.run_sync(Event.metadata.create_all)  # Create every registered table that doesn't exist yet (skips existing ones)
    await engine.dispose()  # Close all pooled database connections so the script can exit cleanly
    print("Tables created.")  # Confirm that it finished


asyncio.run(main())  # Start the event loop and run main() until it completes