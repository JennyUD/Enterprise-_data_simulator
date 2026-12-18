import asyncio  # Python's library for running many tasks concurrently
import random  # Picks random numbers and random items
import uuid  # Creates unique random identifiers

from faker import Faker  # Library that invents realistic names, emails, countries, etc.

from app.database.connection import SessionLocal  # Factory that opens async database sessions
from app.database.models import Event  # Python class that maps to the events table
from app.services.stream_manager import stream_manager  # Shared object that sends events to live listeners

fake = Faker()  # One fake-data generator, reused everywhere

# ---------------------------------------------------------------------------
# Shared reference data: built once at startup, so an ID always means the
# same customer or employee for as long as the simulator is running.
# ---------------------------------------------------------------------------
CUSTOMERS = [  # Start a list of customers
    {  # Each customer is a dictionary
        "customer_id": f"CUST-{number}",  # ID built from the loop number, e.g. CUST-1000
        "customer_name": fake.name(),  # Made-up full name
        "email": fake.email(),  # Made-up email (not matched to the name)
        "industry": random.choice(["Technology", "Healthcare", "Finance", "Retail"]),  # One random industry
        "country": fake.country(),  # Made-up choice of country
        "customer_segment": random.choice(["Enterprise", "SMB", "Individual"]),  # One random segment
    }  # End of one customer
    for number in range(1000, 1200)  # Repeat for 1000 to 1199: 200 customers
]  # End of the customer list

EMPLOYEES = [  # Start a list of employees
    {  # Each employee is a dictionary
        "employee_id": f"EMP-{number}",  # ID such as EMP-1000
        "employee_name": fake.name(),  # Made-up full name
        "department": random.choice(["IT", "Finance", "HR", "Sales", "Operations"]),  # Fixed for this run
    }  # End of one employee
    for number in range(1000, 1100)  # Repeat for 1000 to 1099: 100 employees
]  # End of the employee list

# Product name -> (lowest price, highest price) in USD
PRODUCTS = {  # Start the product catalogue
    "Laptop": (800, 2000),  # Laptop price range
    "Monitor": (150, 600),  # Monitor price range
    "Keyboard": (20, 150),  # Keyboard price range
    "Docking Station": (80, 300),  # Docking station price range
    "Headset": (30, 250),  # Headset price range
}  # End of the catalogue

# Seconds between events for each source
INTERVALS = {  # Start the schedule
    "erp": 0.5,  # Orders: wait half a second
    "crm": 2,  # Customer updates: wait 2 seconds
    "finance": 1.5,  # Invoices: wait 1.5 seconds
    "hr": 3,  # Employee activity: wait 3 seconds
    "cloud": 0.3,  # Cloud metrics: wait 0.3 seconds
    "files": 5,  # Files: wait 5 seconds
}  # End of the schedule

# Raise this (for example to 10) to slow everything down during development
INTERVAL_SCALE = 1.0  # Multiplier applied to every wait time
 

def generate_event(source: str) -> dict:  # Takes a source name, returns one event
    """Build one fake event for the given source system."""  # Describes the function

    if source == "crm":  # Is this the customer system?
        # These customers already exist, so the event is an update
        return {  # Send back the event
            "event_type": "customer.updated",  # What happened
            "payload": dict(random.choice(CUSTOMERS)),  # A copy of one random customer
        }  # End of the CRM event

    if source == "erp":  # Is this the order system?
        product = random.choice(list(PRODUCTS))  # Pick a product name
        quantity = random.randint(1, 10)  # Order 1 to 10 units
        unit_price = round(random.uniform(*PRODUCTS[product]), 2)  # Price within that product's range, 2 decimals

        return {  # Send back the event
            "event_type": "order.created",  # What happened
            "payload": {  # Order details
                "order_id": f"ORD-{uuid.uuid4().hex[:8].upper()}",  # ORD- plus 8 random hex characters
                "customer_id": random.choice(CUSTOMERS)["customer_id"],  # Link to an existing customer
                "product": product,  # The chosen product
                "quantity": quantity,  # Number of units
                "unit_price": unit_price,  # Price of one unit
                "total_amount": round(quantity * unit_price, 2),  # Quantity times price
                "status": "Pending",  # New orders start as pending
            },  # End of order details
        }  # End of the ERP event

    if source == "finance":  # Is this the finance system?
        return {  # Send back the event
            "event_type": "invoice.created",  # What happened
            "payload": {  # Invoice details
                "invoice_id": f"INV-{uuid.uuid4().hex[:8].upper()}",  # Random invoice ID
                "customer_id": random.choice(CUSTOMERS)["customer_id"],  # Link to an existing customer
                "amount": round(random.uniform(100, 50000), 2),  # Amount from 100 to 50,000
                "currency": "USD",  # Always US dollars
                "payment_status": "Pending",  # New invoices are unpaid
            },  # End of invoice details
        }  # End of the finance event

    if source == "hr":  # Is this the HR system?
        return {  # Send back the event
            "event_type": "employee.activity",  # What happened
            "payload": {  # Activity details
                **random.choice(EMPLOYEES),  # Copy one employee's ID, name and department
                "attendance_status": random.choice(["Present", "Absent", "On Leave"]),  # Random attendance
            },  # End of activity details
        }  # End of the HR event

    if source == "cloud":  # Is this the cloud system?
        service = random.choice(["EC2", "S3", "Lambda", "RDS"])  # Pick an AWS service
        payload = {  # Start with fields every service has
            "service": service,  # The chosen service
            "request_count": random.randint(100, 10000),  # Number of requests
        }  # End of the common fields

        if service == "S3":  # S3 is file storage
            payload["storage_gb"] = round(random.uniform(10, 5000), 2)  # Add storage used
        elif service in ("EC2", "RDS"):  # Servers and databases
            payload["cpu_usage"] = round(random.uniform(5, 95), 2)  # Add CPU percentage
            payload["memory_usage"] = round(random.uniform(10, 90), 2)  # Add memory percentage
        else:  # Lambda  (the only service left)
            payload["avg_duration_ms"] = round(random.uniform(20, 3000), 2)  # Add average run time
            payload["error_count"] = random.randint(0, 20)  # Add number of errors

        return {"event_type": "infrastructure.metric", "payload": payload}  # Send back the metric event

    if source == "files":  # Is this the file system?
        file_format = random.choice(["JSON", "CSV", "XML"])  # Pick a format

        return {  # Send back the event
            "event_type": "file.received",  # What happened
            "payload": {  # File details
                "file_name": fake.file_name(extension=file_format.lower()),  # Name with a matching extension
                "format": file_format,  # The chosen format
                "file_size_bytes": random.randint(1024, 10_000_000),  # Size from 1 KB to about 10 MB
                "records": random.randint(10, 10000),  # Number of records inside
            },  # End of file details
        }  # End of the file event

    raise ValueError(f"Unknown source: {source}")  # Fail clearly if no source matched


async def run_source(source: str, interval: float):  # Async loop for one source
    """Independent loop for a single source system."""  # Describes the function
    while True:  # Repeat until cancelled
        try:  # Watch for errors
            generated = generate_event(source)  # Make a new fake event

            async with SessionLocal() as session:  # Open a database session; it closes automatically
                event = Event(  # Build a database row object
                    source=source,  # Which system sent it
                    event_type=generated["event_type"],  # What happened
                    payload=generated["payload"],  # Details, stored as JSON
                )  # Row object is ready
                session.add(event)  # Queue it for saving
                await session.commit()  # Save it permanently
                await session.refresh(event)  # Reload the saved row from the database

                event_data = {  # Make a plain dictionary for streaming
                    "id": event.id,  # Unique ID of the row
                    "source": event.source,  # Source system
                    "event_type": event.event_type,  # Event type
                    "payload": event.payload,  # Event details
                    "created_at": event.created_at.isoformat(),  # Timestamp converted to text
                }  # End of the dictionary

            await stream_manager.publish(event_data)  # Send it to live listeners
            print(f"Generated: {source} -> {generated['event_type']}")  # Show progress in the terminal

            await asyncio.sleep(interval)  # Wait, letting other sources run

        except asyncio.CancelledError:  # The task is being stopped
            print(f"{source} simulator stopped.")  # Report it
            raise  # Pass the cancellation on so the task really ends

        except Exception as error:  # Any other problem, such as the database being down
            print(f"{source} simulator error: {error}")  # Report it
            await asyncio.sleep(2)  # Pause before trying again


async def run_simulator():  # Starts every source
    """Run all source loops concurrently."""  # Describes the function
    print("Enterprise Data Simulator started...")  # Startup message

    await asyncio.gather(  # Run several async tasks together
        *(  # Unpack the items below into separate arguments
            run_source(source, interval * INTERVAL_SCALE)  # One loop with its scaled wait time
            for source, interval in INTERVALS.items()  # For each source in the schedule
        )  # End of the unpacked items
    )  # End of gather; the loops keep running


if __name__ == "__main__":  # True only when this file is the program being run
    asyncio.run(run_simulator())  # Create the event loop and start the simulator