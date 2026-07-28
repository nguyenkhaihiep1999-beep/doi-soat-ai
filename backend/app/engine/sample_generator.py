import random
from typing import Any, Dict, List, Tuple

FIRST_NAMES = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý"]
MIDDLE_NAMES = ["Văn", "Thị", "Hoàng", "Minh", "Tuyết", "Anh", "Quốc", "Bích", "Ngọc", "Thanh", "Đức", "Hải", "Phương", "Hữu"]
LAST_NAMES = ["An", "Bình", "Cường", "Đức", "Dũng", "Mai", "Hùng", "Ngọc", "Phương", "Tuấn", "Linh", "Trang", "Huy", "Nam", "Việt", "Hà", "Hương", "Khánh"]

ORDER_PREFIXES = ["DH", "ORD", "DON"]

def generate_200_sample_data() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    random.seed(2026)
    orders: List[Dict[str, Any]] = []
    transfers: List[Dict[str, Any]] = []

    # Generate 200 orders (DH1001 -> DH1200)
    for i in range(1, 201):
        order_num = 1000 + i
        order_id = f"DH{order_num}"
        fn = random.choice(FIRST_NAMES)
        mn = random.choice(MIDDLE_NAMES)
        ln = random.choice(LAST_NAMES)
        name = f"{fn} {mn} {ln}"
        
        # Phone format: 09x, 08x, 03x, 07x
        prefix = random.choice(["09", "08", "03", "07"])
        phone = f"{prefix}{random.randint(10000000, 99999999)}"
        
        # Amounts in multiples of 10,000 VND
        amount = random.randint(15, 450) * 10000
        
        # Dates across July 2026
        day = random.randint(1, 28)
        hour = random.randint(8, 20)
        minute = random.randint(0, 59)
        date_str = f"2026-07-{day:02d} {hour:02d}:{minute:02d}"

        orders.append({
            "order_id": order_id,
            "customer_name": name,
            "phone": phone,
            "amount": amount,
            "date": date_str
        })

    # Generate 200 matching/anomaly transfer records
    for i, order in enumerate(orders):
        tx_id = f"FT2607{i+1:04d}"
        o_id = order["order_id"]
        c_name = order["customer_name"]
        phone = order["phone"]
        amt = order["amount"]
        date_str = order["date"]

        # Mix transfer descriptions (exact match 70%, fuzzy match 20%, anomaly 10%)
        mode = random.random()
        if mode < 0.70:
            # Exact match with order ID & name
            desc = f"CK TIEN DON HANG {o_id} KH {c_name.upper()}"
            tx_amt = amt
        elif mode < 0.85:
            # Phone match or name match without order ID
            desc = f"CHUYEN KHOAN MOI {phone} {c_name}"
            tx_amt = amt
        elif mode < 0.93:
            # High Amount disparity or partial payment
            desc = f"CHUYEN KHOAN DON {o_id}"
            tx_amt = int(amt * random.choice([0.9, 1.1, 0.5]))
        else:
            # Unlinked transaction
            desc = f"NOI DUNG CHUYEN KHOAN KHONG RO {random.randint(100, 999)}"
            tx_amt = amt

        transfers.append({
            "tx_id": tx_id,
            "description": desc,
            "amount": tx_amt,
            "date": date_str
        })

    return orders, transfers
