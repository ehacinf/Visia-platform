def test_login_and_dashboard(client,admin):
    response=client.get("/api/v1/dashboard",headers=admin)
    assert response.status_code==200
    assert response.json()["cameras"]["total"]==4

def test_organization_isolation(client,admin):
    admin_devices=client.get("/api/v1/devices",headers=admin).json()
    response=client.post("/api/v1/auth/login",json={"email":"auditor@andes.visia","password":"VisiaDemo2026!"})
    token=response.json()["access_token"]
    me=client.get("/api/v1/auth/me",headers={"Authorization":f"Bearer {token}"}).json()
    andes=me["memberships"][0]["organization"]["id"]
    andes_devices=client.get("/api/v1/devices",headers={"Authorization":f"Bearer {token}","X-Organization-Id":andes}).json()
    assert len(admin_devices)==1 and len(andes_devices)==1
    assert admin_devices[0]["external_ref"] != andes_devices[0]["external_ref"]
    forbidden=client.get("/api/v1/devices",headers={"Authorization":f"Bearer {token}","X-Organization-Id":admin["X-Organization-Id"]})
    assert forbidden.status_code==403

def test_event_deduplication_and_incident_flow(client,admin):
    payload={"organization_ref":"logistica-horizonte","site_ref":"bodega-principal","events":[{"event_id":"test-event-dedup-1","event_type":"intrusion","occurred_at":"2026-12-17T12:00:00Z","device_ref":"edge-demo-01","camera_ref":"camera-01","severity":"critical","evidence":{"kind":"snapshot","status":"pending"}}]}
    edge_headers={"X-Device-Key":"visia-edge-demo-local"}
    first=client.post("/api/v1/edge/events/batch",json=payload,headers=edge_headers); second=client.post("/api/v1/edge/events/batch",json=payload,headers=edge_headers)
    assert first.json()["accepted_count"]==1
    assert second.json()["duplicates"]==["test-event-dedup-1"]
    incidents=client.get("/api/v1/incidents",headers=admin).json(); incident=next(x for x in incidents if x["severity"]=="critical")
    updated=client.patch(f"/api/v1/incidents/{incident['id']}",json={"status":"acknowledged","comment":"Verificación iniciada"},headers=admin)
    assert updated.status_code==200 and updated.json()["status"]=="acknowledged"

def test_site_creation_without_code_change(client,admin):
    response=client.post("/api/v1/sites",json={"name":"Centro Sur","code":"centro-sur","timezone":"America/Santiago"},headers=admin)
    assert response.status_code==200
    assert response.json()["code"]=="centro-sur"

