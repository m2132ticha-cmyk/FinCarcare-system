import sqlite3
from datetime import date, datetime, timedelta
import pandas as pd
import streamlit as st

DB_NAME = "carcare_shop_pro.db"

# -------------------- DATABASE --------------------
def get_conn():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        line_id TEXT,
        car_plate TEXT,
        car_model TEXT,
        car_color TEXT,
        customer_type TEXT DEFAULT 'ทั่วไป',
        note TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        service_date TEXT NOT NULL,
        service_type TEXT NOT NULL,
        detail TEXT,
        price REAL NOT NULL,
        cost REAL DEFAULT 0,
        payment_method TEXT DEFAULT 'เงินสด',
        payment_status TEXT DEFAULT 'paid',
        employee TEXT,
        next_service_date TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(customer_id) REFERENCES customers(id)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS parking_rentals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        slot_no TEXT NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        monthly_fee REAL NOT NULL,
        payment_status TEXT DEFAULT 'paid',
        status TEXT DEFAULT 'active',
        note TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(customer_id) REFERENCES customers(id)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS packages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        package_name TEXT NOT NULL,
        total_times INTEGER NOT NULL,
        used_times INTEGER DEFAULT 0,
        price REAL NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT,
        status TEXT DEFAULT 'active',
        note TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(customer_id) REFERENCES customers(id)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        expense_date TEXT NOT NULL,
        category TEXT NOT NULL,
        detail TEXT,
        amount REAL NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)

    defaults = {
        "shop_name": "ร้านคาร์แคร์",
        "oil_reminder_days": "90",
        "parking_reminder_days": "7"
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))

    conn.commit()
    conn.close()

def query_df(sql, params=()):
    conn = get_conn()
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df

def execute(sql, params=()):
    conn = get_conn()
    c = conn.cursor()
    c.execute(sql, params)
    conn.commit()
    conn.close()

def execute_return_id(sql, params=()):
    conn = get_conn()
    c = conn.cursor()
    c.execute(sql, params)
    conn.commit()
    row_id = c.lastrowid
    conn.close()
    return row_id

def get_setting(key, default=""):
    df = query_df("SELECT value FROM settings WHERE key = ?", (key,))
    if df.empty:
        return default
    return df["value"][0]

def set_setting(key, value):
    execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))

def get_customers():
    return query_df("""
        SELECT id, name, phone, line_id, car_plate, car_model, car_color, customer_type
        FROM customers
        ORDER BY id DESC
    """)

def customer_label(row):
    plate = row["car_plate"] or "-"
    phone = row["phone"] or "-"
    return f'{row["id"]} | {row["name"]} | {plate} | {phone}'

def money(x):
    try:
        return f"{float(x):,.0f} บาท"
    except:
        return "0 บาท"

init_db()

# -------------------- UI CONFIG --------------------
st.set_page_config(page_title="ระบบร้านคาร์แคร์ Pro", layout="wide")
shop_name = get_setting("shop_name", "ร้านคาร์แคร์")
st.title(f"🚗 {shop_name} — ระบบจัดการร้าน Pro")

menu = st.sidebar.radio(
    "เมนู",
    [
        "แดชบอร์ด",
        "ลูกค้า",
        "บันทึกงานบริการ",
        "แพ็กเกจ/สมาชิก",
        "เช่าที่จอดรายเดือน",
        "ค่าใช้จ่าย",
        "รายงาน",
        "ตั้งค่า"
    ]
)

today = date.today()
this_month = str(today)[:7]

# -------------------- DASHBOARD --------------------
if menu == "แดชบอร์ด":
    st.subheader("ภาพรวมวันนี้และเดือนนี้")

    today_service_income = query_df("""
        SELECT COALESCE(SUM(price), 0) AS total
        FROM services
        WHERE service_date = ? AND payment_status = 'paid'
    """, (str(today),))["total"][0]

    month_service_income = query_df("""
        SELECT COALESCE(SUM(price), 0) AS total
        FROM services
        WHERE substr(service_date,1,7) = ? AND payment_status = 'paid'
    """, (this_month,))["total"][0]

    month_parking_income = query_df("""
        SELECT COALESCE(SUM(monthly_fee), 0) AS total
        FROM parking_rentals
        WHERE substr(start_date,1,7) = ? AND payment_status = 'paid'
    """, (this_month,))["total"][0]

    month_package_income = query_df("""
        SELECT COALESCE(SUM(price), 0) AS total
        FROM packages
        WHERE substr(start_date,1,7) = ? AND status = 'active'
    """, (this_month,))["total"][0]

    month_expense = query_df("""
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        WHERE substr(expense_date,1,7) = ?
    """, (this_month,))["total"][0]

    active_parking = query_df("""
        SELECT COUNT(*) AS total
        FROM parking_rentals
        WHERE status = 'active' AND date(end_date) >= date(?)
    """, (str(today),))["total"][0]

    active_packages = query_df("""
        SELECT COUNT(*) AS total
        FROM packages
        WHERE status = 'active' AND used_times < total_times
    """)["total"][0]

    total_income_month = month_service_income + month_parking_income + month_package_income
    profit_estimate = total_income_month - month_expense

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("รายรับบริการวันนี้", money(today_service_income))
    col2.metric("รายรับรวมเดือนนี้", money(total_income_month))
    col3.metric("ค่าใช้จ่ายเดือนนี้", money(month_expense))
    col4.metric("กำไรโดยประมาณ", money(profit_estimate))

    col5, col6, col7 = st.columns(3)
    col5.metric("เช่าที่จอด Active", f"{active_parking} ราย")
    col6.metric("แพ็กเกจ Active", f"{active_packages} ราย")
    col7.metric("รายรับที่จอดเดือนนี้", money(month_parking_income))

    st.divider()
    st.subheader("แจ้งเตือนสำคัญ")

    parking_days = int(get_setting("parking_reminder_days", "7"))
    parking_alert = query_df("""
        SELECT c.name, c.phone, c.car_plate, p.slot_no, p.end_date, p.monthly_fee
        FROM parking_rentals p
        LEFT JOIN customers c ON p.customer_id = c.id
        WHERE p.status = 'active'
          AND date(p.end_date) BETWEEN date(?) AND date(?)
        ORDER BY p.end_date ASC
    """, (str(today), str(today + timedelta(days=parking_days))))

    oil_alert = query_df("""
        SELECT c.name, c.phone, c.car_plate, c.car_model, s.service_date, s.next_service_date, s.detail
        FROM services s
        LEFT JOIN customers c ON s.customer_id = c.id
        WHERE s.next_service_date IS NOT NULL
          AND s.next_service_date != ''
          AND date(s.next_service_date) <= date(?)
        ORDER BY s.next_service_date ASC
    """, (str(today),))

    c1, c2 = st.columns(2)
    with c1:
        st.caption(f"ที่จอดใกล้หมดอายุใน {parking_days} วัน")
        st.dataframe(parking_alert, use_container_width=True)

    with c2:
        st.caption("ลูกค้าถึงกำหนดเข้าบริการ/ถ่ายน้ำมัน")
        st.dataframe(oil_alert, use_container_width=True)

    st.divider()
    st.subheader("รายการบริการล่าสุด")
    latest = query_df("""
        SELECT s.service_date, c.name, c.car_plate, s.service_type, s.detail, s.price, s.payment_method, s.payment_status, s.employee
        FROM services s
        LEFT JOIN customers c ON s.customer_id = c.id
        ORDER BY s.id DESC
        LIMIT 30
    """)
    st.dataframe(latest, use_container_width=True)

# -------------------- CUSTOMERS --------------------
elif menu == "ลูกค้า":
    st.subheader("เพิ่มลูกค้า / รถ")
    with st.form("customer_form"):
        col1, col2 = st.columns(2)
        name = col1.text_input("ชื่อลูกค้า *")
        phone = col2.text_input("เบอร์โทร")
        line_id = col1.text_input("LINE ID")
        customer_type = col2.selectbox("ประเภทลูกค้า", ["ทั่วไป", "สมาชิก", "เช่าที่จอด", "ลูกค้าประจำ", "องค์กร"])
        car_plate = col1.text_input("ทะเบียนรถ")
        car_model = col2.text_input("รุ่นรถ")
        car_color = col1.text_input("สีรถ")
        note = st.text_area("หมายเหตุ")
        submitted = st.form_submit_button("บันทึกลูกค้า")

    if submitted:
        if not name.strip():
            st.error("กรุณาใส่ชื่อลูกค้า")
        else:
            execute("""
                INSERT INTO customers (name, phone, line_id, car_plate, car_model, car_color, customer_type, note)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (name, phone, line_id, car_plate, car_model, car_color, customer_type, note))
            st.success("บันทึกลูกค้าเรียบร้อย")

    st.subheader("ค้นหาและรายชื่อลูกค้า")
    keyword = st.text_input("ค้นหาด้วยชื่อ เบอร์ LINE หรือทะเบียน")
    if keyword:
        like = f"%{keyword}%"
        customers = query_df("""
            SELECT * FROM customers
            WHERE name LIKE ? OR phone LIKE ? OR line_id LIKE ? OR car_plate LIKE ?
            ORDER BY id DESC
        """, (like, like, like, like))
    else:
        customers = query_df("SELECT * FROM customers ORDER BY id DESC")
    st.dataframe(customers, use_container_width=True)

# -------------------- SERVICES --------------------
elif menu == "บันทึกงานบริการ":
    st.subheader("บันทึกงานบริการ")
    customers = get_customers()
    if customers.empty:
        st.warning("กรุณาเพิ่มลูกค้าก่อน")
    else:
        labels = [customer_label(row) for _, row in customers.iterrows()]
        selected = st.selectbox("เลือกลูกค้า", labels)
        customer_id = int(selected.split("|")[0].strip())

        active_packages = query_df("""
            SELECT id, package_name, total_times, used_times
            FROM packages
            WHERE customer_id = ? AND status = 'active' AND used_times < total_times
        """, (customer_id,))

        if not active_packages.empty:
            st.info("ลูกค้าคนนี้มีแพ็กเกจที่ยังใช้ได้")
            st.dataframe(active_packages, use_container_width=True)

        with st.form("service_form"):
            col1, col2, col3 = st.columns(3)
            service_date = col1.date_input("วันที่", today)
            service_type = col2.selectbox("ประเภทบริการ", [
                "ล้างรถ",
                "ล้างรถ+ดูดฝุ่น",
                "ซักเบาะ",
                "ซักพรม",
                "ขัดสี",
                "เคลือบสี",
                "ถ่ายน้ำมันเครื่อง",
                "เปลี่ยนไส้กรอง",
                "ปะยาง",
                "ตั้งศูนย์ถ่วงล้อ",
                "ใช้แพ็กเกจ",
                "อื่น ๆ"
            ])
            payment_method = col3.selectbox("วิธีชำระเงิน", ["เงินสด", "โอน", "บัตร", "ค้างจ่าย", "ใช้แพ็กเกจ"])

            detail = st.text_area("รายละเอียด")
            col4, col5, col6 = st.columns(3)
            price = col4.number_input("ราคาขาย", min_value=0.0, step=50.0)
            cost = col5.number_input("ต้นทุนโดยประมาณ", min_value=0.0, step=50.0)
            payment_status = col6.selectbox("สถานะจ่ายเงิน", ["paid", "unpaid"])

            employee = st.text_input("พนักงาน/ผู้รับผิดชอบ")
            use_next = st.checkbox("ตั้งเตือนครั้งถัดไป เช่น ถ่ายน้ำมันเครื่อง")
            if use_next:
                default_days = int(get_setting("oil_reminder_days", "90"))
                next_service_date = st.date_input("วันที่ควรมาอีกครั้ง", today + timedelta(days=default_days))
            else:
                next_service_date = None

            use_package = False
            package_id = None
            if not active_packages.empty:
                use_package = st.checkbox("ตัดจำนวนครั้งจากแพ็กเกจ")
                if use_package:
                    pkg_labels = [
                        f'{row["id"]} | {row["package_name"]} | เหลือ {int(row["total_times"] - row["used_times"])} ครั้ง'
                        for _, row in active_packages.iterrows()
                    ]
                    selected_pkg = st.selectbox("เลือกแพ็กเกจ", pkg_labels)
                    package_id = int(selected_pkg.split("|")[0].strip())

            submitted = st.form_submit_button("บันทึกงานบริการ")

        if submitted:
            execute("""
                INSERT INTO services
                (customer_id, service_date, service_type, detail, price, cost, payment_method, payment_status, employee, next_service_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                customer_id, str(service_date), service_type, detail, price, cost,
                payment_method, payment_status, employee,
                str(next_service_date) if next_service_date else ""
            ))

            if use_package and package_id:
                execute("UPDATE packages SET used_times = used_times + 1 WHERE id = ?", (package_id,))
                execute("""
                    UPDATE packages
                    SET status = 'finished'
                    WHERE id = ? AND used_times >= total_times
                """, (package_id,))

            st.success("บันทึกงานบริการเรียบร้อย")

# -------------------- PACKAGES --------------------
elif menu == "แพ็กเกจ/สมาชิก":
    st.subheader("ขายแพ็กเกจ / ระบบสมาชิก")
    customers = get_customers()
    if customers.empty:
        st.warning("กรุณาเพิ่มลูกค้าก่อน")
    else:
        labels = [customer_label(row) for _, row in customers.iterrows()]
        selected = st.selectbox("เลือกลูกค้า", labels)
        customer_id = int(selected.split("|")[0].strip())

        with st.form("package_form"):
            col1, col2, col3 = st.columns(3)
            package_name = col1.text_input("ชื่อแพ็กเกจ", value="ล้างรถรายเดือน")
            total_times = col2.number_input("จำนวนครั้งทั้งหมด", min_value=1, step=1, value=4)
            price = col3.number_input("ราคาแพ็กเกจ", min_value=0.0, step=100.0)
            start_date = st.date_input("วันเริ่มแพ็กเกจ", today)
            end_date = st.date_input("วันหมดอายุ", today + timedelta(days=30))
            note = st.text_area("หมายเหตุ")
            submitted = st.form_submit_button("บันทึกแพ็กเกจ")

        if submitted:
            execute("""
                INSERT INTO packages (customer_id, package_name, total_times, used_times, price, start_date, end_date, status, note)
                VALUES (?, ?, ?, 0, ?, ?, ?, 'active', ?)
            """, (customer_id, package_name, int(total_times), price, str(start_date), str(end_date), note))
            st.success("บันทึกแพ็กเกจเรียบร้อย")

    st.subheader("รายการแพ็กเกจทั้งหมด")
    df = query_df("""
        SELECT p.id, c.name, c.phone, c.car_plate, p.package_name, p.total_times, p.used_times,
               (p.total_times - p.used_times) AS remaining_times,
               p.price, p.start_date, p.end_date, p.status, p.note
        FROM packages p
        LEFT JOIN customers c ON p.customer_id = c.id
        ORDER BY p.id DESC
    """)
    st.dataframe(df, use_container_width=True)

# -------------------- PARKING --------------------
elif menu == "เช่าที่จอดรายเดือน":
    st.subheader("บันทึกเช่าที่จอดรายเดือน")
    customers = get_customers()
    if customers.empty:
        st.warning("กรุณาเพิ่มลูกค้าก่อน")
    else:
        labels = [customer_label(row) for _, row in customers.iterrows()]
        selected = st.selectbox("เลือกลูกค้า", labels)
        customer_id = int(selected.split("|")[0].strip())

        with st.form("parking_form"):
            col1, col2, col3 = st.columns(3)
            slot_no = col1.text_input("เลขช่องจอด/โซน *")
            start_date = col2.date_input("วันเริ่ม", today)
            end_date = col3.date_input("วันหมดอายุ", today + timedelta(days=30))
            monthly_fee = col1.number_input("ค่าจอดรายเดือน", min_value=0.0, step=100.0)
            payment_status = col2.selectbox("สถานะจ่ายเงิน", ["paid", "unpaid"])
            status = col3.selectbox("สถานะสัญญา", ["active", "ended", "cancelled"])
            note = st.text_area("หมายเหตุ")
            submitted = st.form_submit_button("บันทึกเช่าที่จอด")

        if submitted:
            if not slot_no.strip():
                st.error("กรุณาใส่เลขช่องจอด")
            else:
                execute("""
                    INSERT INTO parking_rentals
                    (customer_id, slot_no, start_date, end_date, monthly_fee, payment_status, status, note)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (customer_id, slot_no, str(start_date), str(end_date), monthly_fee, payment_status, status, note))
                st.success("บันทึกเช่าที่จอดเรียบร้อย")

    st.subheader("รายการเช่าที่จอด")
    df = query_df("""
        SELECT p.id, c.name, c.phone, c.car_plate, p.slot_no, p.start_date, p.end_date,
               p.monthly_fee, p.payment_status, p.status, p.note
        FROM parking_rentals p
        LEFT JOIN customers c ON p.customer_id = c.id
        ORDER BY p.end_date ASC
    """)
    st.dataframe(df, use_container_width=True)

# -------------------- EXPENSES --------------------
elif menu == "ค่าใช้จ่าย":
    st.subheader("บันทึกค่าใช้จ่ายร้าน")
    with st.form("expense_form"):
        col1, col2, col3 = st.columns(3)
        expense_date = col1.date_input("วันที่", today)
        category = col2.selectbox("หมวดค่าใช้จ่าย", [
            "ค่าน้ำ", "ค่าไฟ", "ค่าน้ำยา/อุปกรณ์", "น้ำมันเครื่อง/อะไหล่", "เงินเดือน",
            "ค่าเช่า", "ซ่อมบำรุง", "การตลาด", "อื่น ๆ"
        ])
        amount = col3.number_input("จำนวนเงิน", min_value=0.0, step=100.0)
        detail = st.text_area("รายละเอียด")
        submitted = st.form_submit_button("บันทึกค่าใช้จ่าย")

    if submitted:
        execute("""
            INSERT INTO expenses (expense_date, category, detail, amount)
            VALUES (?, ?, ?, ?)
        """, (str(expense_date), category, detail, amount))
        st.success("บันทึกค่าใช้จ่ายเรียบร้อย")

    st.subheader("รายการค่าใช้จ่ายล่าสุด")
    df = query_df("SELECT * FROM expenses ORDER BY id DESC LIMIT 100")
    st.dataframe(df, use_container_width=True)

# -------------------- REPORTS --------------------
elif menu == "รายงาน":
    st.subheader("รายงานร้าน")
    col1, col2 = st.columns(2)
    start = col1.date_input("จากวันที่", today.replace(day=1))
    end = col2.date_input("ถึงวันที่", today)

    service_df = query_df("""
        SELECT s.service_date, c.name, c.phone, c.car_plate, s.service_type, s.detail,
               s.price, s.cost, (s.price - s.cost) AS gross_profit,
               s.payment_method, s.payment_status, s.employee
        FROM services s
        LEFT JOIN customers c ON s.customer_id = c.id
        WHERE date(s.service_date) BETWEEN date(?) AND date(?)
        ORDER BY s.service_date DESC
    """, (str(start), str(end)))

    parking_df = query_df("""
        SELECT p.start_date, p.end_date, c.name, c.phone, c.car_plate, p.slot_no,
               p.monthly_fee, p.payment_status, p.status
        FROM parking_rentals p
        LEFT JOIN customers c ON p.customer_id = c.id
        WHERE date(p.start_date) BETWEEN date(?) AND date(?)
        ORDER BY p.start_date DESC
    """, (str(start), str(end)))

    expense_df = query_df("""
        SELECT expense_date, category, detail, amount
        FROM expenses
        WHERE date(expense_date) BETWEEN date(?) AND date(?)
        ORDER BY expense_date DESC
    """, (str(start), str(end)))

    tab1, tab2, tab3, tab4 = st.tabs(["บริการ", "ที่จอด", "ค่าใช้จ่าย", "สรุป"])

    with tab1:
        st.dataframe(service_df, use_container_width=True)
        csv = service_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button("ดาวน์โหลดรายงานบริการ CSV", csv, file_name=f"service_report_{start}_to_{end}.csv")

    with tab2:
        st.dataframe(parking_df, use_container_width=True)
        csv = parking_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button("ดาวน์โหลดรายงานที่จอด CSV", csv, file_name=f"parking_report_{start}_to_{end}.csv")

    with tab3:
        st.dataframe(expense_df, use_container_width=True)
        csv = expense_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button("ดาวน์โหลดรายงานค่าใช้จ่าย CSV", csv, file_name=f"expense_report_{start}_to_{end}.csv")

    with tab4:
        service_income = service_df[service_df["payment_status"] == "paid"]["price"].sum() if not service_df.empty else 0
        service_cost = service_df["cost"].sum() if not service_df.empty else 0
        parking_income = parking_df[parking_df["payment_status"] == "paid"]["monthly_fee"].sum() if not parking_df.empty else 0
        expenses = expense_df["amount"].sum() if not expense_df.empty else 0
        total = service_income + parking_income
        profit = total - service_cost - expenses

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("รายรับบริการ", money(service_income))
        col2.metric("รายรับที่จอด", money(parking_income))
        col3.metric("ค่าใช้จ่าย", money(expenses))
        col4.metric("กำไรประมาณ", money(profit))

        by_service = service_df.groupby("service_type", as_index=False)["price"].sum() if not service_df.empty else pd.DataFrame()
        st.caption("ยอดขายแยกตามประเภทบริการ")
        st.dataframe(by_service, use_container_width=True)

# -------------------- SETTINGS --------------------
elif menu == "ตั้งค่า":
    st.subheader("ตั้งค่าร้าน")
    with st.form("settings_form"):
        shop_name_input = st.text_input("ชื่อร้าน", value=get_setting("shop_name", "ร้านคาร์แคร์"))
        oil_days = st.number_input("เตือนถ่ายน้ำมัน/บริการครั้งถัดไปอีกกี่วัน", min_value=1, value=int(get_setting("oil_reminder_days", "90")))
        parking_days = st.number_input("เตือนที่จอดก่อนหมดอายุกี่วัน", min_value=1, value=int(get_setting("parking_reminder_days", "7")))
        submitted = st.form_submit_button("บันทึกตั้งค่า")

    if submitted:
        set_setting("shop_name", shop_name_input)
        set_setting("oil_reminder_days", oil_days)
        set_setting("parking_reminder_days", parking_days)
        st.success("บันทึกตั้งค่าแล้ว กรุณารีเฟรชหน้าเพื่อเห็นชื่อร้านใหม่")

    st.info("ระบบนี้เก็บข้อมูลในไฟล์ carcare_shop_pro.db ควรสำรองไฟล์นี้เป็นประจำ")