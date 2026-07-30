# Event Bus

## Purpose
In-process async pub/sub using asyncio queues. Each module publishes domain events.

## Components
- [[Event Publishers]] - Module-specific event emitters
- [[Event Handlers]] - Subscriber callbacks
- [[Async Queues]] - Message buffering

## Connections
- Central nervous system connecting all modules
- [[Market Data]] → [[Market Structure]]
- [[Smart Money]] → [[Evidence]]
- [[Scenarios]] → [[Decision]]

## Files
- `backend/app/events/bus.py`
- Module-specific `events.py` files

#event-bus #pubsub #async
