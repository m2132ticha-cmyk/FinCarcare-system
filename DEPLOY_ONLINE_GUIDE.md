# วิธีทำระบบร้านคาร์แคร์ให้เป็นเว็บออนไลน์

ไฟล์นี้เตรียมไว้สำหรับอัปขึ้นออนไลน์แล้ว

## ตัวเลือกที่แนะนำที่สุด: Streamlit Community Cloud

เหมาะสำหรับเริ่มต้น ใช้งานง่าย และเปิดจากมือถือได้

### ขั้นตอน

1. สมัคร/เข้าสู่ระบบ GitHub
2. สร้าง Repository ใหม่ เช่น `carcare-shop-system`
3. อัปโหลดไฟล์ทั้งหมดในโฟลเดอร์นี้เข้า GitHub
4. เข้าเว็บไซต์ Streamlit Community Cloud
5. กด New app
6. เลือก Repository ที่อัปโหลด
7. ตั้งค่า Main file path เป็น:

```text
app.py
```

8. กด Deploy

ระบบจะได้ลิงก์เว็บ เช่น:

```text
https://your-shop-name.streamlit.app
```

นำลิงก์นี้เปิดบนมือถือ iPhone/Android ได้เลย

## ข้อควรรู้สำคัญ

ระบบเวอร์ชันนี้ใช้ฐานข้อมูล SQLite ไฟล์ `carcare_shop_pro.db`

ถ้าใช้ Streamlit Cloud แบบฟรี:
- เปิดออนไลน์ได้
- เหมาะกับทดลองใช้งาน
- ข้อมูลอาจไม่เหมาะกับการใช้งานจริงระยะยาว หากระบบรีสตาร์ทหรือ redeploy

## ถ้าจะใช้งานจริงในร้าน

แนะนำให้ใช้ฐานข้อมูลออนไลน์ เช่น:
- Supabase
- PostgreSQL
- Firebase

เพื่อให้:
- ข้อมูลไม่หาย
- ใช้หลายเครื่องพร้อมกันได้
- พนักงานหลายคนเข้าได้
- สำรองข้อมูลได้ดีกว่า

## ตัวเลือก Render

ไฟล์นี้มี `Procfile` และ `runtime.txt` สำหรับ Deploy บน Render ได้

ตั้งค่า:
- Build Command:

```bash
pip install -r requirements.txt
```

- Start Command:

```bash
streamlit run app.py --server.port=$PORT --server.address=0.0.0.0
```

## โครงสร้างไฟล์

- `app.py` = โปรแกรมหลัก
- `requirements.txt` = รายการไลบรารี
- `.streamlit/config.toml` = ตั้งค่าหน้าเว็บ
- `Procfile` = สำหรับ deploy
- `runtime.txt` = เวอร์ชัน Python
- `README.md` = คู่มือระบบเดิม
- `DEPLOY_ONLINE_GUIDE.md` = คู่มืออัปออนไลน์ไฟล์นี้

## การใช้งานบนมือถือ

หลัง Deploy แล้ว:
1. เปิดลิงก์เว็บบนมือถือ
2. กด Share
3. กด Add to Home Screen
4. จะเหมือนได้แอปร้านบนหน้าจอมือถือ