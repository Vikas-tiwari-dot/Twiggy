"""G3 tracking tests. Requires the app server at localhost:8000."""

import secrets
import json
import httpx

BASE = "http://127.0.0.1:8000"
c = httpx.Client(base_url=BASE, timeout=15)

def check(name, condition):
    print(("PASS" if condition else "FAIL") + ": " + name)
    if not condition:
        raise SystemExit(1)

# Create an independent account.
email = secrets.token_hex(5) + "@g3.test"
signup = c.post("/api/signup", json={
    "email": email,
    "password": "password123",
    "diet": "veg",
    "city": "Mumbai"
})
check("signup", signup.status_code == 200)
token = signup.json()["token"]
c.headers["Authorization"] = "Bearer " + token

# Save a real test delivery coordinate.
address = c.post("/api/addresses", json={
    "label": "G3 test address",
    "lat": 19.0760,
    "lng": 72.8777,
    "default": True
})
check("delivery address saved", address.status_code == 200)

# Create an order through the normal checkout flow.
dish = c.get("/api/dishes").json()[0]["id"]
check("add dish to cart", c.post(
    "/api/cart", json={"dish_id": dish, "quantity": 1}
).status_code == 200)

preview = c.post("/api/checkout/preview")
check("checkout preview", preview.status_code == 200)
confirmation_id = preview.json()["confirmation_id"]

placed = c.post("/api/orders", json={
    "confirmation_id": confirmation_id
})
check("order placed", placed.status_code == 200)
oid = placed.json()["order_id"]

# Verify snapshot and map response.
order = c.get("/api/orders/" + oid).json()
snapshot = order["order"].get("tracking")
check("order location snapshot saved", bool(snapshot))
check("snapshot marked simulated", snapshot.get("source") == "simulated")

map_response = c.get("/api/orders/" + oid + "/map")
check("map endpoint responds", map_response.status_code == 200)
map_data = map_response.json()
check("map has both coordinates", map_data.get("available") is True)
check("map explicitly not live GPS", map_data.get("is_live_gps") is False)
check("map source simulated", map_data.get("source") == "simulated")

# A different account must not read this order's map.
other = httpx.Client(base_url=BASE, timeout=15)
other_signup = other.post("/api/signup", json={
    "email": secrets.token_hex(5) + "@g3.test",
    "password": "password123",
    "diet": "veg",
    "city": "Mumbai"
})
check("second signup", other_signup.status_code == 200)
other.headers["Authorization"] = "Bearer " + other_signup.json()["token"]
foreign = other.get("/api/orders/" + oid + "/map")
check("other account cannot access map", foreign.status_code != 200)

# SSE requires authentication.
unauth = httpx.get(BASE + "/api/orders/" + oid + "/stream", timeout=10)
check("SSE rejects unauthenticated request", unauth.status_code == 401)

# Authenticated SSE should open and emit an event.
with c.stream("GET", "/api/orders/" + oid + "/stream") as stream:
    check("authenticated SSE opens", stream.status_code == 200)
    first_event = next(
        (line for line in stream.iter_lines() if line.startswith("data: ")),
        None
    )
    check("SSE emits order status", first_event is not None)
    event = json.loads(first_event[6:])
    check("SSE event belongs to order", event.get("order_id") == oid)

print("G3 tracking tests: PASS")
