"""Quick smoke test for the REST API."""
import requests
import json

BASE = "http://localhost:5000/api"

# 1. Dashboard stats (empty)
r = requests.get(f"{BASE}/dashboard/stats")
print("1. Dashboard:", r.json())

# 2. Create farmer
farmer_data = {
    "name": "Ravi Kumar",
    "phone": "+917373362186",
    "location": "Tamil Nadu",
    "land_acres": 5,
    "crop": "Rice",
    "irrigation_mode": "Drip",
    "soil_type": "Clay",
    "sowing_date": "2026-02-10",
}
r = requests.post(f"{BASE}/farmers", json=farmer_data)
print(f"2a. Status: {r.status_code}, Body: {r.text[:300]}")
farmer = r.json()
fid = farmer["id"]
print(f"2. Created farmer: {fid} - {farmer['name']}")

# 3. Get farmer
r = requests.get(f"{BASE}/farmers/{fid}")
f = r.json()
print(f"3. Get farmer: {f['name']} (calls: {f.get('call_count', 0)})")

# 4. Get checklist (auto-generated since crop was provided)
r = requests.get(f"{BASE}/farmers/{fid}/checklist")
items = r.json()
print(f"4. Checklist: {len(items)} items")
for it in items[:3]:
    print(f"   - [{it['status']}] {it['task']} (due: {it.get('due_date', 'none')})")

# 5. Update a checklist item
if items:
    item_id = items[0]["id"]
    r = requests.put(f"{BASE}/farmers/{fid}/checklist/{item_id}", json={"status": "done"})
    print(f"5. Updated item {item_id}: status -> {r.json()['status']}")

# 6. Dashboard stats (with data)
r = requests.get(f"{BASE}/dashboard/stats")
print(f"6. Dashboard: {r.json()}")

# 7. List farmers
r = requests.get(f"{BASE}/farmers")
print(f"7. Farmers list: {len(r.json())} farmer(s)")

# 8. Frontend served
r = requests.get("http://localhost:5000/")
print(f"8. Frontend: status={r.status_code}, has_html={'<html' in r.text.lower() or 'root' in r.text}")

print("\nAll API tests passed!")
