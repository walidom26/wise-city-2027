import os, tempfile
fd, dbpath = tempfile.mkstemp(suffix='.db'); os.close(fd)
os.environ['DATABASE_URL'] = 'sqlite:///' + dbpath
os.environ['JWT_SECRET'] = 'test-secret-v18-only'
from fastapi.testclient import TestClient
from app.main import app, SessionLocal, Account, WorldZone, PlayerState, ZoneSecurityLog

def set_authoritative_position(account_id, x, y, z, heading=0):
    # The HTTP position endpoint must never trust client coordinates as movement.
    # Simulate a pose already accepted by the authenticated world gateway.
    with SessionLocal() as db:
        row = db.get(PlayerState, account_id)
        if row is None:
            row = PlayerState(account_id=account_id)
            db.add(row)
        row.x, row.y, row.z, row.heading = x, y, z, heading
        db.commit()


c=TestClient(app)
def register(email,name):
 r=c.post('/auth/register',json={'email':email,'password':'StrongPass123!','display_name':name}); assert r.status_code==200,r.text
 return r.json()['access_token'],r.json()['account_id']
def h(token): return {'Authorization':'Bearer '+token}
a,aid=register('zonea@example.com','ZoneA'); b,bid=register('zoneb@example.com','ZoneB'); adm,adid=register('zoneadmin@example.com','ZoneAdmin')
with SessionLocal() as db: db.get(Account,adid).role='owner'; db.commit()
# Admin defines safe/public/red zones; player cannot create or mutate zones.
assert c.post('/admin/world-zones',headers=h(a),json={'zone_key':'city_safe','display_name':'مركز المدينة الآمن','zone_type':'safe','x':0,'y':0,'z':0,'radius':100}).status_code==403
safe=c.post('/admin/world-zones',headers=h(adm),json={'zone_key':'city_safe','display_name':'مركز المدينة الآمن','zone_type':'safe','x':0,'y':0,'z':0,'radius':100}); assert safe.status_code==200,safe.text
red=c.post('/admin/world-zones',headers=h(adm),json={'zone_key':'old_harbor_red','display_name':'الميناء القديم','zone_type':'red','x':500,'y':0,'z':500,'radius':100}); assert red.status_code==200,red.text
# Save authoritative server-side state; no coordinates are accepted by combat authorize.
for token, account_id in ((a, aid), (b, bid)):
    set_authoritative_position(account_id, 0, 0, 0)
    response = c.put('/player/position', headers=h(token), json={'x':0,'y':0,'z':0,'heading':0})
    assert response.status_code == 200, response.text
assert c.post('/combat/authorize',headers=h(a),json={'target_account_id':bid}).status_code==403
for token, account_id in ((a, aid), (b, bid)):
    set_authoritative_position(account_id, 500, 0, 500)
    response = c.put('/player/position', headers=h(token), json={'x':500,'y':0,'z':500,'heading':0})
    assert response.status_code == 200, response.text
r=c.post('/combat/authorize',headers=h(a),json={'target_account_id':bid}); assert r.status_code==200,r.text
assert c.get('/world-zones/me',headers=h(a)).json()['combat_allowed'] is True
# Mixed-zone target is blocked.
set_authoritative_position(bid, 0, 0, 0)
response = c.put('/player/position', headers=h(b), json={'x':0,'y':0,'z':0,'heading':0})
assert response.status_code == 200, response.text
assert c.post('/combat/authorize',headers=h(a),json={'target_account_id':bid}).status_code==403
assert len(c.get('/admin/world-zones/security-log',headers=h(adm)).json()) >= 3
assert len(c.get('/world-zones').json()['zones'])==2
print('PASS: V18 zone CRUD authorization, safe-zone denial, same-red-zone PvP allow, mixed-zone denial and security audit')
os.unlink(dbpath)
