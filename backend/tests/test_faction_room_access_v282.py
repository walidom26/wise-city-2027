import os, tempfile
from pathlib import Path
_tmp = tempfile.TemporaryDirectory()
os.environ['DATABASE_URL'] = 'sqlite:///' + str(Path(_tmp.name) / 'rooms.db')
os.environ['JWT_SECRET'] = 'test-only-faction-rooms-secret-000000000000'
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from app.main import app, SessionLocal, Account, FactionMembership, FactionMemberUnit
client = TestClient(app)

def make(email, name):
    r = client.post('/auth/register', json={'email': email, 'password': 'RoomPass!12345', 'display_name': name})
    assert r.status_code == 200, r.text
    return r.json()['access_token']

member_token = make('investigator@test.invalid', 'Investigator')
wrong_unit_token = make('patrol@test.invalid', 'Patrol')
with SessionLocal() as db:
    a = db.scalar(select(Account).where(Account.email == 'investigator@test.invalid'))
    b = db.scalar(select(Account).where(Account.email == 'patrol@test.invalid'))
    db.add(FactionMembership(account_id=a.id, faction_id='police', rank=6, on_duty=True))
    db.add(FactionMemberUnit(account_id=a.id, unit_id='investigations'))
    db.add(FactionMembership(account_id=b.id, faction_id='police', rank=6, on_duty=True))
    db.add(FactionMemberUnit(account_id=b.id, unit_id='patrol'))
    db.commit()
ha = {'Authorization': 'Bearer ' + member_token}
hb = {'Authorization': 'Bearer ' + wrong_unit_token}
# Gang creation assigns one unique persistent headquarters slot to each gang.
gang_one_response = client.post('/v24/gangs', headers=ha, json={'name':'Crew One','tag':'C1'})
gang_two_response = client.post('/v24/gangs', headers=hb, json={'name':'Crew Two','tag':'C2'})
assert gang_one_response.status_code == 200, gang_one_response.text
assert gang_two_response.status_code == 200, gang_two_response.text
slot_one = gang_one_response.json()['gang_slot']
slot_two = gang_two_response.json()['gang_slot']
assert slot_one != slot_two, (slot_one, slot_two)
# Public lobby can be visited without faction membership.
r = client.post('/v27/factions/rooms/access', headers=ha, json={'faction_id':'police','room_id':'public_lobby'})
assert r.status_code == 200 and r.json()['allowed'] is True, r.text
# Investigations member with sufficient rank and active duty can enter evidence lab.
r = client.post('/v27/factions/rooms/access', headers=ha, json={'faction_id':'police','room_id':'investigation_lab'})
assert r.status_code == 200 and r.json()['allowed'] is True, r.text
# Same rank but wrong unit is denied.
r = client.post('/v27/factions/rooms/access', headers=hb, json={'faction_id':'police','room_id':'investigation_lab'})
assert r.status_code == 200 and r.json()['allowed'] is False and r.json()['reason'] == 'wrong_unit', r.text
# Each gang can enter only its assigned one of the five separate safehouses.
r = client.post('/v27/factions/rooms/access', headers=ha, json={'faction_id':'gang','room_id':f'crew_room_{slot_one:02d}'})
assert r.status_code == 200 and r.json()['allowed'] is True, r.text
r = client.post('/v27/factions/rooms/access', headers=ha, json={'faction_id':'gang','room_id':f'crew_room_{slot_two:02d}'})
assert r.status_code == 200 and r.json()['allowed'] is False and r.json()['reason'] == 'different_gang_headquarters', r.text
r = client.post('/v27/factions/rooms/access', headers=hb, json={'faction_id':'gang','room_id':f'crew_room_{slot_two:02d}'})
assert r.status_code == 200 and r.json()['allowed'] is True, r.text
# Unknown rooms are rejected instead of silently allowing access.
r = client.post('/v27/factions/rooms/access', headers=ha, json={'faction_id':'police','room_id':'secret_room'})
assert r.status_code == 404, r.text
print('PASS: public room, rank/unit protection, gang-specific safehouse isolation, wrong-unit denial, and unknown-room rejection')
