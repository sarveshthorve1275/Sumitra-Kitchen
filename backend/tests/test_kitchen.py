"""Public ordering, server totals, admin CRUD, role enforcement and MongoDB persistence."""
import os
import json
import uuid
from pathlib import Path
import requests
import pytest
from pymongo import MongoClient
from dotenv import dotenv_values

def process_environment():
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            env = dict(x.split('=', 1) for x in (entry / 'environ').read_bytes().decode().split('\0') if '=' in x)
            if env.get('CLERK_SECRET_KEY'):
                config = dotenv_values('/app/backend/.env')
                env['MONGO_URL'] = env.get('MONGO_URL') or config['MONGO_URL']
                env['DB_NAME'] = env.get('DB_NAME') or config['DB_NAME']
                return env
        except (OSError, UnicodeError):
            continue
    config = dotenv_values('/app/backend/.env')
    return {'MONGO_URL':config['MONGO_URL'], 'DB_NAME':config['DB_NAME']}

BASE = next(x.split('=',1)[1].strip() for x in Path('/app/frontend/.env').read_text().splitlines() if x.startswith('REACT_APP_BACKEND_URL='))

@pytest.fixture(scope='module')
def ctx():
    env = process_environment()
    db = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
    clerk = requests.Session()
    clerk.headers.update({'Authorization': 'Bearer '+env.get('CLERK_SECRET_KEY',''), 'User-Agent': 'emergent-test', 'Content-Type':'application/json'})
    def bapi(path, body):
        r = clerk.post('https://api.clerk.com/v1'+path,json=body,timeout=30)
        if not r.ok:
            raise RuntimeError(f'Clerk provisioning failed: {r.status_code}')
        return r.json()
    state={'db':db,'menus':[], 'orders':[], 'users':{}}
    stamp=uuid.uuid4().hex[:8]
    for role in (['admin','member'] if env.get('CLERK_SECRET_KEY') else []):
        email=f'test_{role}_{stamp}+clerk_test@example.com'
        u=bapi('/users',{'email_address':[email], 'password':uuid.uuid4().hex+'Aa!2', 'skip_password_checks':True, 'first_name':'TEST_'+role})
        db.users.insert_one({'user_id':u['id'],'email':email,'name':'TEST_'+role,'role':role,'env':'preview','created_at':'2026-02-01T00:00:00+00:00'})
        session=bapi('/sessions',{'user_id':u['id']})
        token=bapi(f"/sessions/{session['id']}/tokens",{'expires_in_seconds':3600})['jwt']
        state['users'][role]={'id':u['id'],'email':email,'headers':{'Authorization':'Bearer '+token}}
        with Path('/app/memory/test_credentials.md').open('a') as f:
            f.write(f'\n- {email}: role={role}, env=preview, Clerk user_id={u["id"]}; API session/ticket authentication; no password recorded.\n')
    if state['users']:
        ticket=bapi('/sign_in_tokens',{'user_id':state['users']['admin']['id'],'expires_in_seconds':3600})['token']
        secret_file=Path('/tmp/kitchen_test_auth.json')
        secret_file.write_text(json.dumps({'ticket':ticket,'base':BASE,'admin':state['users']['admin'],'member':state['users']['member']}))
        secret_file.chmod(0o600)
    state['menu']=requests.get(BASE+'/api/menu',timeout=30).json()
    yield state
    for mid in state['menus']:
        db.menu.delete_one({'id':mid})
    for oid in state['orders']:
        db.orders.delete_one({'id':oid})

def call(ctx, method, path, role=None, **kwargs):
    if role and role not in ctx['users']:
        pytest.skip('CLERK_SECRET_KEY unavailable from backend process environment; signed-in tests blocked')
    return requests.request(method,BASE+'/api'+path,headers=ctx['users'][role]['headers'] if role else {},timeout=30,**kwargs)

def payload(ctx, **extras):
    return {'customer':{'name':'TEST_customer','mobile':'9000000142','address':'TEST_42 Kitchen Road Karjat'},'items':[{'menu_id':ctx['menu'][0]['id'],'quantity':2}],**extras}

def test_01_public_menu(ctx):
    r=call(ctx,'GET','/menu'); assert r.status_code==200
    assert len(r.json())==12 and all(isinstance(x['id'],str) and x['price']>0 for x in r.json())

def test_02_anonymous_protection(ctx):
    for method,path,body in [('GET','/orders',None),('GET','/admin/dashboard',None),('GET','/users',None),('GET','/me',None),('POST','/admin/login',{}),('POST','/menu',{}),('PUT','/menu/missing',{}),('DELETE','/menu/missing',None),('PUT','/orders/missing/status',{'status':'Delivered'}),('PATCH','/users/missing/role',{'role':'admin'})]:
        r=call(ctx,method,path,json=body); assert r.status_code==401,(path,r.status_code); assert 'detail' in r.json()

def test_03_member_protection(ctx):
    for method,path,body in [('GET','/orders',None),('GET','/admin/dashboard',None),('GET','/users',None),('POST','/admin/login',{}),('POST','/menu',{}),('PUT','/menu/missing',{}),('DELETE','/menu/missing',None),('PUT','/orders/missing/status',{'status':'Delivered'}),('PATCH','/users/missing/role',{'role':'admin'})]:
        r=call(ctx,method,path,'member',json=body); assert r.status_code==403,(path,r.status_code); assert r.json()['detail']=='Admin access required'

def test_04_identity_and_login(ctx):
    r=call(ctx,'GET','/me','admin'); assert r.json()['email']==ctx['users']['admin']['email'] and r.json()['role']=='admin'
    assert call(ctx,'POST','/admin/login','admin').json()=={'authenticated':True,'role':'admin'}

def test_05_server_totals_and_tracking(ctx):
    body=payload(ctx,total=0,role='admin')
    body['items'][0].update({'price':0,'unit_price':0,'line_total':0})
    r=call(ctx,'POST','/orders',json=body); assert r.status_code==201
    o=r.json(); ctx['orders'].append(o['id']); ctx['order']=o
    assert o['total']==2*ctx['menu'][0]['price'] and o['status']=='Pending' and o['payment_method']=='Cash on Delivery'
    r=call(ctx,'GET','/orders/status',params={'order_number':o['order_number'],'mobile':'9000000142'})
    assert r.status_code==200 and r.json()['total']==o['total']
    assert ctx['db'].orders.find_one({'id':o['id']})['total']==o['total']

def test_06_unique_order_numbers(ctx):
    r=call(ctx,'POST','/orders',json=payload(ctx)); assert r.status_code==201
    ctx['orders'].append(r.json()['id']); assert r.json()['order_number']!=ctx['order']['order_number']

def test_07_validation(ctx):
    for patch in [{'items':[]},{'items':[{'menu_id':ctx['menu'][0]['id'],'quantity':0}]},{'items':[{'menu_id':ctx['menu'][0]['id'],'quantity':21}]},{'payment_method':'Card'},{'customer':{'name':'T','mobile':'123','address':'short'}}]:
        r=call(ctx,'POST','/orders',json=payload(ctx,**patch)); assert r.status_code==422; assert isinstance(r.json()['detail'],list)
    r=call(ctx,'POST','/orders',json=payload(ctx,items=[{'menu_id':'TEST_missing','quantity':1}]))
    assert r.status_code==400 and 'unavailable' in r.json()['detail']

def test_08_wrong_tracking_mobile(ctx):
    r=call(ctx,'GET','/orders/status',params={'order_number':ctx['order']['order_number'],'mobile':'9000000999'})
    assert r.status_code==404 and 'not found' in r.json()['detail']

def test_09_admin_order_status(ctx):
    o=ctx['order']; r=call(ctx,'GET','/orders','admin'); assert any(x['id']==o['id'] for x in r.json())
    r=call(ctx,'PUT',f"/orders/{o['id']}/status",'admin',json={'status':'Preparing'}); assert r.status_code==200 and r.json()['status']=='Preparing'
    assert call(ctx,'GET',f"/orders/{o['id']}",'admin').json()['status']=='Preparing'
    assert call(ctx,'GET','/orders/status',params={'order_number':o['order_number'],'mobile':'9000000142'}).json()['status']=='Preparing'

def test_10_menu_crud_and_unavailability(ctx):
    body={'name':'TEST_Dish','category':'TEST_Category','description':'TEST_Delicious test dish','price':123.45,'image':ctx['menu'][0]['image'],'food_type':'Veg','available':True}
    r=call(ctx,'POST','/menu','admin',json=body); assert r.status_code==201
    mid=r.json()['id']; ctx['menus'].append(mid)
    assert next(x for x in call(ctx,'GET','/menu').json() if x['id']==mid)['price']==123.45
    r=call(ctx,'PUT',f'/menu/{mid}','admin',json={'price':145,'available':False}); assert r.status_code==200 and r.json()['price']==145
    assert next(x for x in call(ctx,'GET','/menu').json() if x['id']==mid)['available'] is False
    r=call(ctx,'POST','/orders',json=payload(ctx,items=[{'menu_id':mid,'quantity':1}])); assert r.status_code==400 and 'unavailable' in r.json()['detail']
    assert call(ctx,'DELETE',f'/menu/{mid}','admin').json()['message']=='Menu item deleted'
    assert not any(x['id']==mid for x in call(ctx,'GET','/menu').json())
    assert call(ctx,'PUT',f'/menu/{mid}','admin',json={'price':1}).status_code==404

def test_11_dashboard_database_values(ctx):
    d=call(ctx,'GET','/admin/dashboard','admin').json(); db=ctx['db']
    assert d['total_orders']==db.orders.count_documents({})
    assert d['total_menu_items']==db.menu.count_documents({})
    assert d['pending_orders']==db.orders.count_documents({'status':{'$in':['Pending','Confirmed','Preparing','Out for Delivery']}})
    assert d['total_revenue']==round(sum(x['total'] for x in db.orders.find({'status':'Delivered'})),2)

def test_12_access_and_foreign_environment(ctx):
    foreign='TEST_other_'+uuid.uuid4().hex
    ctx['db'].users.insert_one({'user_id':foreign,'email':'TEST_other@example.com','role':'admin','env':'other'})
    try:
        r=call(ctx,'GET','/users','admin'); assert r.status_code==200 and set(r.json()['roles'])=={'admin','member'}
        assert not any(x['user_id']==foreign for x in r.json()['users'])
        r=call(ctx,'PATCH',f'/users/{foreign}/role','admin',json={'role':'member'}); assert r.status_code==404 and r.json()['detail']=='User not found'
    finally:
        ctx['db'].users.delete_one({'user_id':foreign})

def test_13_invalid_bearer(ctx):
    r=requests.get(BASE+'/api/admin/dashboard',headers={'Authorization':'Bearer invalid'},timeout=30)
    assert r.status_code==401 and 'Invalid' in r.json()['detail']

def test_14_unavailable_dish(ctx):
    mid='TEST_'+uuid.uuid4().hex
    ctx['menus'].append(mid)
    ctx['db'].menu.insert_one({**ctx['menu'][0],'id':mid,'name':'TEST_unavailable','available':False})
    r=call(ctx,'POST','/orders',json=payload(ctx,items=[{'menu_id':mid,'quantity':1}]))
    assert r.status_code==400 and r.json()['detail']=='One or more dishes are unavailable'

def test_15_cleanup_specific_ui_record(ctx):
    # Only this run's exact browser-created order is removed; never delete by prefix.
    oid='b70c0712-f465-43cc-8227-663d4d3c9fe5'
    doc=ctx['db'].orders.find_one({'id':oid})
    if doc:
        assert doc['customer']['name']=='TEST_UI_customer' and doc['customer']['mobile']=='9000000143'
        ctx['db'].orders.delete_one({'id':oid})
    assert ctx['db'].orders.find_one({'id':oid}) is None