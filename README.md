# Event RSVP Service

REST API for publishing events and registering for them, with capacity limits and a waiting list.

**Group:** M636i
**Member:** Ravan Guliyev

Work in progress. Full documentation will be added before version 1.0.0.

## Quick start

```bash
pip install -r requirements-dev.txt
pytest
cd src && uvicorn rsvp.main:app --reload
```
