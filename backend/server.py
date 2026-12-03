import asyncio, logging, os, re, uuid
from contextlib import suppress
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
import requests
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, ConfigDict, Field, field_validator
from pymongo import ASCENDING, DESCENDING, IndexModel, ReturnDocument
from starlette.concurrency import run_in_threadpool
from starlette.middleware.cors import CORSMiddleware
try:
    from backend.clerk_auth import clerk_router, require_user
except ModuleNotFoundError:
    from clerk_auth import clerk_router, require_user

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")
client = AsyncIOMotorClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]
app = FastAPI(title="SUMITRA HOTEL API")
api_router = APIRouter(prefix="/api")

IMAGES = [
"https://images.unsplash.com/photo-1606491956391-70868b5d0f47?auto=format&fit=crop&w=900&q=80",
"https://images.unsplash.com/photo-1631451457509-454a498df1c0?auto=format&fit=crop&w=900&q=80",
"https://images.unsplash.com/photo-1619193100179-af4cc742ed3e?auto=format&fit=crop&w=900&q=80",
"https://images.unsplash.com/photo-1606491956689-2ea866880c84?auto=format&fit=crop&w=900&q=80",
"https://images.unsplash.com/photo-1542367592-8849eb950fd8?auto=format&fit=crop&w=900&q=80",
"https://images.unsplash.com/photo-1559561724-732dbca7be1e?auto=format&fit=crop&w=900&q=80",
"https://images.unsplash.com/photo-1588644525273-f37b60d78512?auto=format&fit=crop&w=900&q=80",
"https://images.unsplash.com/photo-1589778655375-3e622a9fc91c?auto=format&fit=crop&w=900&q=80"]
IMAGE_BY_DISH = {
 "Pithla Bhakri":"https://images.unsplash.com/photo-1542367592-8849eb950fd8?auto=format&fit=crop&w=900&q=80",
 "Zunka Bhakri":"https://images.unsplash.com/photo-1559561724-732dbca7be1e?auto=format&fit=crop&w=900&q=80",
 "Misal Pav":"https://images.unsplash.com/photo-1606491956689-2ea866880c84?auto=format&fit=crop&w=900&q=80",
 "Vada Pav":"https://images.unsplash.com/photo-1631451457509-454a498df1c0?auto=format&fit=crop&w=900&q=80",
 "Maharashtrian Thali":"https://images.unsplash.com/photo-1589778655375-3e622a9fc91c?auto=format&fit=crop&w=900&q=80",
 "Bharli Vangi":"https://images.unsplash.com/photo-1565557623262-b51c2513a641?auto=format&fit=crop&w=900&q=80",
 "Masale Bhaat":"https://images.unsplash.com/photo-1588644525273-f37b60d78512?auto=format&fit=crop&w=900&q=80",
 "Varhadi Chicken":"https://images.unsplash.com/photo-1619193100179-af4cc742ed3e?auto=format&fit=crop&w=900&q=80",
 "Kanda Bhaji":"https://images.unsplash.com/photo-1601050690117-94f5f6fa8bd7?auto=format&fit=crop&w=900&q=80",
 "Kothimbir Vadi":"https://images.unsplash.com/photo-1606491956391-70868b5d0f47?auto=format&fit=crop&w=900&q=80",
 "Solkadhi":"https://images.unsplash.com/photo-1588710929895-6ee7a0a4d155?auto=format&fit=crop&w=900&q=80",
 "Taak":"https://images.unsplash.com/photo-1630409346699-79481a79db52?auto=format&fit=crop&w=900&q=80"
}
SEED_MENU = [
 ("Pithla Bhakri","Bhakri Specials","Rustic gram flour curry with fresh jowar bhakri.",140,"Veg"),
 ("Zunka Bhakri","Bhakri Specials","Dry spiced gram flour with onion and traditional bhakri.",130,"Veg"),
 ("Misal Pav","Street Favourites","Spicy sprout curry, farsan, onion and soft pav.",110,"Veg"),
 ("Vada Pav","Street Favourites","Mumbai-style potato vada, chutneys and toasted pav.",45,"Veg"),
 ("Maharashtrian Thali","Thali","A complete seasonal meal with bhakri, rice, dal and sides.",240,"Veg"),
 ("Bharli Vangi","Main Course","Baby brinjal stuffed with roasted peanut and coconut masala.",180,"Veg"),
 ("Masale Bhaat","Rice","Fragrant spiced rice with vegetables and roasted coconut.",150,"Veg"),
 ("Varhadi Chicken","Non-Veg Specials","Bold Vidarbha-style chicken curry with fiery house masala.",290,"Non-Veg"),
 ("Kanda Bhaji","Snacks","Crisp onion fritters served hot with green chutney.",90,"Veg"),
 ("Kothimbir Vadi","Snacks","Steamed coriander and gram flour bites, lightly crisped.",110,"Veg"),
 ("Solkadhi","Beverages","Cooling kokum and coconut milk digestive.",60,"Veg"),
 ("Taak","Beverages","Fresh spiced buttermilk with coriander and cumin.",40,"Veg")]

INDEXES = {
 "menu":[IndexModel([("id",ASCENDING)],unique=True,name="menu_id"),IndexModel([("category",ASCENDING)],name="menu_category")],
 "orders":[IndexModel([("id",ASCENDING)],unique=True,name="order_id"),IndexModel([("order_number",ASCENDING)],unique=True,name="order_number"),IndexModel([("created_at",DESCENDING)],name="orders_date"),IndexModel([("status",ASCENDING)],name="orders_status")],
 "users":[IndexModel([("user_id",ASCENDING)],unique=True,name="user_id")]
}

class MenuBase(BaseModel):
    name: str = Field(min_length=2,max_length=80)
    category: str = Field(min_length=2,max_length=40)
    description: str = Field(min_length=5,max_length=220)
    price: float = Field(gt=0,le=10000)
    image: str = Field(min_length=8,max_length=500)
    food_type: Literal["Veg","Non-Veg"]
    available: bool = True
class MenuCreate(MenuBase): pass
class MenuItem(MenuBase):
    model_config=ConfigDict(extra="ignore")
    id: str
class MenuUpdate(BaseModel):
    name: str|None=Field(None,min_length=2,max_length=80); category: str|None=Field(None,min_length=2,max_length=40)
    description: str|None=Field(None,min_length=5,max_length=220); price: float|None=Field(None,gt=0,le=10000)
    image: str|None=Field(None,min_length=8,max_length=500); food_type: Literal["Veg","Non-Veg"]|None=None; available: bool|None=None

class OrderLineIn(BaseModel):
    menu_id: str; quantity: int=Field(ge=1,le=20)
class CustomerIn(BaseModel):
    name: str=Field(min_length=2,max_length=80); mobile: str; address: str=Field(min_length=10,max_length=400)
    @field_validator("mobile")
    @classmethod
    def valid_mobile(cls,v):
        digits=re.sub(r"\D","",v)
        if len(digits)!=10: raise ValueError("Enter a valid 10-digit mobile number")
        return digits
class OrderCreate(BaseModel):
    customer: CustomerIn; items: list[OrderLineIn]=Field(min_length=1,max_length=30); payment_method: Literal["Cash on Delivery"]="Cash on Delivery"
class StatusUpdate(BaseModel): status: Literal["Pending","Confirmed","Preparing","Out for Delivery","Delivered","Cancelled"]
class RoleUpdate(BaseModel): role: Literal["admin","member"]

ENV="live" if os.environ.get("CLERK_PUBLISHABLE_KEY","").startswith("pk_live_") else "preview"
async def current_member(user:dict=Depends(require_user)):
    uid=user["user_id"]
    member=await db.users.find_one({"user_id":uid,"env":{"$in":[ENV,None]}},{"_id":0})
    if not member:
        if await db.users.find_one({"user_id":uid,"env":{"$nin":[ENV,None]}},{"_id":1}):
            raise HTTPException(403,"Account is not available in this environment")
        admins={x.strip().lower() for x in os.environ.get("ADMIN_EMAIL","").split(",") if x.strip()}
        def fetch_clerk():
            r=requests.get(f"https://api.clerk.com/v1/users/{uid}",timeout=10,headers={"Authorization":f"Bearer {os.environ['CLERK_SECRET_KEY']}","User-Agent":"sumitra-hotel"}); r.raise_for_status(); return r.json()
        profile=await run_in_threadpool(fetch_clerk)
        verified=[e["email_address"].lower() for e in profile.get("email_addresses",[]) if (e.get("verification") or {}).get("status")=="verified"]
        role="admin" if any(e in admins for e in verified) else "member"
        doc={"user_id":uid,"email":verified[0] if verified else "","name":f"{profile.get('first_name') or ''} {profile.get('last_name') or ''}".strip(),"role":role,"env":ENV,"created_at":datetime.now(timezone.utc).isoformat()}
        await db.users.insert_one(doc.copy()); member={k:v for k,v in doc.items() if k!="_id"}
    return {**member,"role":"admin" if member.get("role")=="admin" else "member"}
async def require_admin(member:dict=Depends(current_member)):
    if member.get("role")!="admin": raise HTTPException(403,"Admin access required")
    return member

@api_router.get("/")
async def root(): return {"message":"SUMITRA HOTEL API is ready"}
@api_router.get("/menu",response_model=list[MenuItem])
async def get_menu(): return await db.menu.find({}, {"_id":0}).sort("name",1).to_list(200)
@api_router.post("/menu",response_model=MenuItem,status_code=201)
async def add_menu(body:MenuCreate,_=Depends(require_admin)):
    doc={"id":str(uuid.uuid4()),**body.model_dump()}; await db.menu.insert_one(doc.copy()); return doc
@api_router.put("/menu/{item_id}",response_model=MenuItem)
async def update_menu(item_id:str,body:MenuUpdate,_=Depends(require_admin)):
    changes={k:v for k,v in body.model_dump().items() if v is not None}
    doc=await db.menu.find_one_and_update({"id":item_id},{"$set":changes},projection={"_id":0},return_document=ReturnDocument.AFTER)
    if not doc: raise HTTPException(404,"Menu item not found")
    return doc
@api_router.delete("/menu/{item_id}")
async def delete_menu(item_id:str,_=Depends(require_admin)):
    if not (await db.menu.delete_one({"id":item_id})).deleted_count: raise HTTPException(404,"Menu item not found")
    return {"message":"Menu item deleted"}

@api_router.post("/orders",status_code=201)
async def create_order(body:OrderCreate):
    ids=[x.menu_id for x in body.items]; menu=await db.menu.find({"id":{"$in":ids},"available":True},{"_id":0}).to_list(100); by_id={x["id"]:x for x in menu}
    lines=[]
    for req in body.items:
        item=by_id.get(req.menu_id)
        if not item: raise HTTPException(400,"One or more dishes are unavailable")
        lines.append({"menu_id":item["id"],"name":item["name"],"quantity":req.quantity,"unit_price":item["price"],"line_total":round(item["price"]*req.quantity,2)})
    now=datetime.now(timezone.utc); order_number=f"SUM-{now.strftime('%y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    doc={"id":str(uuid.uuid4()),"order_number":order_number,"customer":body.customer.model_dump(),"items":lines,"total":round(sum(x["line_total"] for x in lines),2),"payment_method":body.payment_method,"status":"Pending","created_at":now.isoformat()}
    await db.orders.insert_one(doc.copy()); return doc
@api_router.get("/orders/status")
async def public_order_status(order_number:str=Query(min_length=8),mobile:str=Query(min_length=10)):
    digits=re.sub(r"\D","",mobile)
    doc=await db.orders.find_one({"order_number":order_number.strip().upper(),"customer.mobile":digits},{"_id":0})
    if not doc: raise HTTPException(404,"Order not found. Check the order number and mobile.")
    return {"order_number":doc["order_number"],"status":doc["status"],"total":doc["total"],"created_at":doc["created_at"],"items":doc["items"]}
@api_router.get("/orders")
async def list_orders(_=Depends(require_admin)): return await db.orders.find({}, {"_id":0}).sort("created_at",-1).limit(500).to_list(500)
@api_router.get("/orders/{order_id}")
async def get_order(order_id:str,_=Depends(require_admin)):
    doc=await db.orders.find_one({"id":order_id},{"_id":0})
    if not doc: raise HTTPException(404,"Order not found")
    return doc
@api_router.put("/orders/{order_id}/status")
async def update_status(order_id:str,body:StatusUpdate,_=Depends(require_admin)):
    doc=await db.orders.find_one_and_update({"id":order_id},{"$set":{"status":body.status,"updated_at":datetime.now(timezone.utc).isoformat()}},projection={"_id":0},return_document=ReturnDocument.AFTER)
    if not doc: raise HTTPException(404,"Order not found")
    return doc

@api_router.post("/admin/login")
async def admin_login(admin=Depends(require_admin)): return {"authenticated":True,"role":admin["role"]}
@api_router.get("/me")
async def me(member=Depends(current_member)): return {"user_id":member["user_id"],"email":member.get("email",""),"name":member.get("name",""),"role":member["role"]}
@api_router.get("/admin/dashboard")
async def dashboard(_=Depends(require_admin)):
    total_orders=await db.orders.count_documents({}); pending=await db.orders.count_documents({"status":{"$in":["Pending","Confirmed","Preparing","Out for Delivery"]}}); menu_count=await db.menu.count_documents({})
    delivered=await db.orders.find({"status":"Delivered"},{"_id":0,"total":1}).to_list(10000)
    return {"total_orders":total_orders,"total_revenue":round(sum(x.get("total",0) for x in delivered),2),"pending_orders":pending,"total_menu_items":menu_count}
@api_router.get("/users")
async def users(_=Depends(require_admin)):
    records=await db.users.find({"env":{"$in":[ENV,None]}},{"_id":0}).sort("created_at",1).to_list(500)
    return {"roles":["admin","member"],"users":[{**user,"role":"admin" if user.get("role")=="admin" else "member"} for user in records]}
@api_router.patch("/users/{user_id}/role")
async def update_role(user_id:str,body:RoleUpdate,admin=Depends(require_admin)):
    target=await db.users.find_one({"user_id":user_id,"env":{"$in":[ENV,None]}},{"_id":0})
    if not target: raise HTTPException(404,"User not found")
    if target["role"]=="admin" and body.role!="admin" and await db.users.count_documents({"role":"admin","env":{"$in":[ENV,None]}})<=1: raise HTTPException(409,"At least one admin is required")
    await db.users.update_one({"user_id":user_id},{"$set":{"role":body.role}})
    return {**target,"role":body.role}

async def ensure_indexes():
    for collection,models in INDEXES.items():
        for model in models:
            try: await db[collection].create_indexes([model])
            except Exception as exc: logging.error("Index error %s: %s",collection,exc)
async def seed_menu():
    if await db.menu.count_documents({})==0:
        docs=[{"id":str(uuid.uuid4()),"name":n,"category":c,"description":d,"price":p,"image":IMAGE_BY_DISH[n],"food_type":t,"available":True} for i,(n,c,d,p,t) in enumerate(SEED_MENU)]
        await db.menu.insert_many(docs)
@app.on_event("startup")
async def startup(): app.state.index_task=asyncio.create_task(ensure_indexes()); await seed_menu()
@app.on_event("shutdown")
async def shutdown():
    app.state.index_task.cancel()
    with suppress(asyncio.CancelledError): await app.state.index_task
    client.close()

app.include_router(api_router); app.include_router(clerk_router)
app.add_middleware(CORSMiddleware,allow_credentials=True,allow_origins=os.environ.get("CORS_ORIGINS","*").split(","),allow_methods=["*"],allow_headers=["*"])