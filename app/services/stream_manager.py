#Loads Python's library for concurrent tasks, which provides the queues.
import asyncio

#Defines a blueprint for an object that manages viewers.
class StreamManager:
    """Keeps one queue per connected client and copies every event to each."""

#sets up the object when it's created. The __init__ method is called automatically when you create an instance of the class.
#Runs when the object is created. self is the object itself.
    def __init__(self):
        #Creates an empty set to hold one queue per viewer. The part after : is a type hint.
        self.subscribers: set[asyncio.Queue] = set()
#A method that returns a queue.
    def subscribe(self) -> asyncio.Queue:
      #Makes a waiting line that holds up to 100 events.  
        queue = asyncio.Queue(maxsize=100)
        #Registers it so it receives future events.
        self.subscribers.add(queue)
        #Hands it to the caller, which reads events from it.
        return queue

    #A viewer joins the stream by calling this method, which returns a queue that will receive events.
#Takes the viewer's queue and returns nothing.
    def unsubscribe(self, queue: asyncio.Queue) -> None:
        #Removes it, with no error if it's already gone.
        self.subscribers.discard(queue)

#sending an event
#
    async def publish(self, event: dict) -> None:# An asynchronous method that takes an event (a dictionary) and returns nothing.
        #Copies it to each viewer's queue. If a queue is full, it drops its oldest event to make room for the new one.
        for queue in list(self.subscribers):
            if queue.full():#   its oldest event
                await queue.get()  # slow client: drop its oldest event
            await queue.put(event)  # adds the new event to the queue without waiting.


stream_manager = StreamManager()