# AI Spare Parts Procurement – Quotation Extraction API

System to extract quotation data from PDF/XLSX, normalize parts, validate data, assign confidence scores, and store results in PostgreSQL. Supports OCR and LLM fallback (Ollama).
 
---

## Features

* Extract data from PDF (text-based and scanned) and XLSX
* Normalize part numbers using the internal catalog
* Assign confidence scores (0–100) and validate extracted data
* OCR for scanned PDFs (Tesseract)
* LLM fallback (Ollama) if regex extraction fails
* Store data in PostgreSQL
* Dockerized for easy deployment

---

## Tech Stack

* FastAPI, SQLAlchemy, PostgreSQL
* PyPDF, Tesseract, pdf2image
* Ollama (optional)
* Docker & Docker Compose

---

## Run with Docker

### 1. Clone and navigate

```bash
git clone https://github.com/your-username/aspp.git
cd aspp
```

### 2. Start containers

```bash
docker-compose up -d --build
```

### 3. Verify

```bash
docker ps
docker logs -f aspp-app  # View logs
```

### 4. Access API Docs

* Swagger UI: http://localhost:8000/docs
* ReDoc: http://localhost:8000/redoc

---

## API Endpoints

### Upload Quotation

```http
POST /api/v1/quotations/upload
```

Upload a PDF or XLSX file.

### Get Quotation

```http
GET /api/v1/quotations/{id}
```

Retrieve a quotation by ID.

**Request:** `multipart/form-data` with the `file` field.

**Response:** JSON containing the extracted quotation, confidence score, and items.

```json
{
  "id": 1,
  "quotation_number": "QT-NHP-2026-0341",
  "supplier_name": "PT NUSANTARA HEAVY PARTS",
  "confidence_level": "HIGH",
  "confidence_score": 100.0,
  "requires_review": false,
  "items": [...]
}
```

---

## Run Evaluation (Accuracy)

```bash
docker exec -it aspp-app python -m app.evaluation.evaluate \
  --raw-dir /app/data/quotations/raw \
  --ground-truth /app/data/quotations/ground_truth/quotation_ground_truth.json
```

Example output:

```text
Documents evaluated : 63
Fields evaluated    : 630
Fields correct      : 600
Field accuracy      : 95.24%
```

---

## Project Structure (Simplified)

```text
aspp/
├── backend/
│   ├── app/
│   │   ├── api/           # Endpoints
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Extraction, OCR, LLM, validation, confidence
│   │   ├── evaluation/    # Accuracy script
│   │   └── main.py
│   ├── alembic/           # Migrations
│   ├── data/              # Raw samples + ground truth
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── requirements.txt
│   └── entrypoint.sh
├── .env (optional)
└── README.md
```

---

## License

MIT License – free to use and modify.

---

## 📬 Questions?

Open an issue on GitHub or contact the maintainer.
