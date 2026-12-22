# Architecture
    UI / REST --> app.py (guardrails, commerce) --> SQLite
    agent.py --(MCP client)--> /mcp --> app.py
- Tables: rest, dish, user (hashed token, expiry, profile JSON), cart, conf (hash, expiry, used), ord.
- Order: preview issues a single-use ID bound to cart and profile; place consumes it in a transaction. Above 2000 also needs password approval (held in memory).
- Chat: a gate detects restrictions and budget before either the rules or the model run; new restrictions are saved only after "yes".
- The model never receives place_order. The user's "yes" places the previewed order.
- Restaurant descriptions are not returned by any tool or route.
- Trade-off: single process; proposals, holds, approvals and history are in memory. Security headers are added in the ASGI wrapper in app.py.
