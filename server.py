import os
import shutil
import threading
import time
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.staticfiles import StaticFiles

app = FastAPI()

UPLOAD_DIR = "videos"
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/videos", StaticFiles(directory=UPLOAD_DIR), name="videos")

orders_db = []
PRICE_PER_KG = 6.0  # Kilosu 6 AZN

# --- HƏR SAAT 24 SAATI KEÇMİŞ VİDEOLARI SİLƏN FUNKSİYA ---
def auto_delete_videos():
  while True:
    now = time.time()
    for filename in os.listdir(UPLOAD_DIR):
      filepath = os.path.join(UPLOAD_DIR, filename)
      if os.path.isfile(filepath) and (now - os.path.getmtime(filepath)) > 86400:
        os.remove(filepath)
        for o in orders_db:
          if o.get("video_url") and filename in o["video_url"]:
            o["video_url"] = None
            o["status"] = "✅ Təhvil verildi (Video müddəti bitdi)"
    time.sleep(3600)

threading.Thread(target=auto_delete_videos, daemon=True).start()

# --- 1. YENİ SİFARİŞ QƏBULU ---
@app.post("/order")
def create_order(
    name: str = Form(...),
    phone: str = Form(...),
    address: str = Form(...),
    quantity: int = Form(...),
):
  order_id = len(orders_db) + 1
  # 2 və daha çox toyuğa çatdırılma pulsuz, 1 toyuğa +2 AZN
  delivery_fee = 0.0 if quantity >= 2 else 2.0

  orders_db.append({
      "id": order_id,
      "name": name,
      "phone": phone,
      "address": address,
      "quantity": quantity,
      "delivery_fee": delivery_fee,
      "weight": None,
      "total_price": None,
      "status": "⏳ Kəsim gözlənilir",
      "video_url": None,
  })
  return {"ok": True, "order_id": order_id}

# --- 2. FERMERİN VİDEO VƏ ÇƏKİ YÜKLƏMƏSİ ---
@app.post("/upload_video/{order_id}")
async def upload_video(
    order_id: int, weight: float = Form(...), file: UploadFile = File(...)
):
  filename = f"kesim_{order_id}_{int(time.time())}.mp4"
  filepath = os.path.join(UPLOAD_DIR, filename)

  with open(filepath, "wb") as buffer:
    shutil.copyfileobj(file.file, buffer)

  for o in orders_db:
    if o["id"] == order_id:
      meat_price = round(weight * PRICE_PER_KG, 2)
      total_price = round(meat_price + o["delivery_fee"], 2)

      o["video_url"] = f"/videos/{filename}"
      o["weight"] = f"{weight} kq"
      o["total_price"] = f"{total_price} AZN"
      o["status"] = (
          f"🎥 Hazırdır • {weight} kq = {total_price} AZN (Video 24 saat"
          " aktivdir)"
      )
      break

  return {"ok": True}

# --- 3. BÜTÜN SİFARİŞLƏRİ GÖRMƏK ---
@app.get("/orders")
def get_orders():
  return orders_db
