import random
import json
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

# Konfigurasi
NUM_SAMPLES = 50
DATA_DIR = Path(__file__).parent.parent / "data"
RAW_DIR = DATA_DIR / "quotations" / "raw"
GROUND_TRUTH_FILE = DATA_DIR / "quotations" / "ground_truth" / "quotation_ground_truth.json"

# Data variasi
SUPPLIERS = [
    "BORNEO HEAVY EQUIPMENT",
    "KALIMANTAN MACHINERY SUPPLY",
    "NUSANTARA HEAVY PARTS",
    "SUMATERA POWER SYSTEM",
    "JAVA HYDRAULIC",
    "SULAWESI EQUIPMENT",
    "PAPUA MINING SERVICES",
    "BALI ENGINEERING",
    "ACEH HEAVY INDUSTRIES",
    "RIAU OIL & GAS"
]

PART_NUMBERS = [
    "CAT-HP-390-001", "CAT-HP-390-002", "CAT-HP-390-003",
    "NHP-400-001", "NHP-400-002",
    "JAV-500-001", "JAV-500-002",
    "SUL-600-001",
    "PAP-700-001"
]

DESCRIPTIONS = [
    "Main Hydraulic Pump",
    "Hydraulic Vane Pump",
    "Hydraulic Piston Pump",
    "Hydraulic Gear Pump",
    "Hydraulic Motor",
    "Hydraulic Valve",
    "Hydraulic Cylinder",
    "Hydraulic Filter"
]

CURRENCIES = ["IDR", "USD"]
CONDITIONS = ["OEM", "Aftermarket", "Reman", "Original", None]
QUANTITIES = [1, 2, 3, 4, 5]
UNIT_PRICES = [172_000_000, 179_000_000, 185_000_000, 190_000_000, 210_000_000, 250_000_000, 300_000_000, 500_000_000]
LEAD_TIMES = [3, 5, 7, 10, 14, 21, 30]
WARRANTIES = [6, 12, 18, 24, None]

# Template variasi
TEMPLATES = [
    # 1. Standar (label lengkap)
    lambda d: f"""PT {d['supplier']}
QUOTATION
Quote No: {d['quotation_number']}
Item Description: {d['description']}
Part No: {d['part_number']}
Qty: {d['quantity']} PCS
Unit Price: {d['currency']} {d['unit_price']:,}
Delivery: {d['lead_time']} days
Warranty: {d['warranty']} months
Condition: {d['condition'] or 'N/A'}""",

    # 2. Format tabel (DESCRIPTION CODE QTY)
    lambda d: f"""PT {d['supplier']}
QUOTATION
Quote No: {d['quotation_number']}
DESCRIPTION    CODE    QTY
{d['description']}    {d['part_number']}    {d['quantity']}
PRICE/UNIT: {d['currency']} {d['unit_price']:,}
Estimated Delivery: {d['lead_time']} days
Warranty: {d['warranty']} months
Product Type: {d['condition'] or 'N/A'}""",

    # 3. Tanpa label (nilai berurutan)
    lambda d: f"""PT {d['supplier']}
Quote No: {d['quotation_number']}
{d['description']}
{d['part_number']}
{d['quantity']}
{d['currency']} {d['unit_price']:,}
{d['lead_time']} days
{d['warranty']} months
{d['condition'] or 'N/A'}""",

    # 4. Label berbeda (Part #, Qty:, Unit Price:, ETA, Warranty Period, Product Condition)
    lambda d: f"""PT {d['supplier']}
QUOTATION
Quote No: {d['quotation_number']}
Part #: {d['part_number']}
Description: {d['description']}
Qty: {d['quantity']} unit
Unit Price: {d['currency']} {d['unit_price']:,}
ETA: {d['lead_time']} working days
Warranty Period: {d['warranty']} months
Product Condition: {d['condition'] or 'N/A'}""",

    # 5. Campuran dengan header tambahan
    lambda d: f"""PT {d['supplier']}
INVOICE / QUOTATION
Reference: {d['quotation_number']}
Item: {d['description']}
Part Number: {d['part_number']}
Order Qty: {d['quantity']} pcs
Price per unit: {d['currency']} {d['unit_price']:,}
Shipment: {d['lead_time']} days after order
Guarantee: {d['warranty']} months
Goods Condition: {d['condition'] or 'N/A'}""",
]

def generate_sample(index: int) -> dict:
    supplier = random.choice(SUPPLIERS)
    part = random.choice(PART_NUMBERS)
    currency = random.choice(CURRENCIES)
    condition = random.choice(CONDITIONS)
    return {
        "supplier": supplier,
        "quotation_number": f"QT-{supplier.split()[0][:3].upper()}-2026-{str(index+1).zfill(4)}",
        "description": random.choice(DESCRIPTIONS),
        "part_number": part,
        "quantity": random.choice(QUANTITIES),
        "unit_price": random.choice(UNIT_PRICES),
        "currency": currency,
        "lead_time": random.choice(LEAD_TIMES),
        "warranty": random.choice(WARRANTIES),
        "condition": condition,
    }

def create_pdf(file_path: Path, data: dict, template_func):
    content = template_func(data)
    c = canvas.Canvas(str(file_path), pagesize=letter)
    # Simple text, bisa ditingkatkan dengan Paragraph jika perlu
    lines = content.splitlines()
    y = 750
    for line in lines:
        c.drawString(50, y, line)
        y -= 15
    c.save()

def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    GROUND_TRUTH_FILE.parent.mkdir(parents=True, exist_ok=True)

    # Load existing ground truth (jika ada)
    existing = []
    if GROUND_TRUTH_FILE.exists():
        with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
            existing = json.load(f)

    new_ground_truth = []
    for i in range(NUM_SAMPLES):
        data = generate_sample(i)
        # Pilih template secara acak
        template = random.choice(TEMPLATES)
        filename = f"{data['quotation_number']}.pdf"
        file_path = RAW_DIR / filename

        create_pdf(file_path, data, template)

        new_ground_truth.append({
            "file_name": filename,
            "expected": {
                "quotation_number": data["quotation_number"],
                "supplier_name": f"PT {data['supplier']}",
                "items": [{
                    "part_number": data["part_number"],
                    "description": data["description"],
                    "quantity": data["quantity"],
                    "unit_price": data["unit_price"],
                    "currency": data["currency"],
                    "lead_time_days": data["lead_time"],
                    "warranty_months": data["warranty"],
                    "condition": data["condition"],
                }]
            }
        })

    # Merge dengan existing (atau overwrite)
    all_ground_truth = existing + new_ground_truth
    with open(GROUND_TRUTH_FILE, "w", encoding="utf-8") as f:
        json.dump(all_ground_truth, f, indent=2)

    print(f"Generated {NUM_SAMPLES} PDF samples in {RAW_DIR}")
    print(f"Ground truth updated with {len(new_ground_truth)} entries")

if __name__ == "__main__":
    main()