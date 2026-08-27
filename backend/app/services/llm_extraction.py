import json
import hashlib
import requests
import os
from dotenv import load_dotenv
from typing import Optional
from pathlib import Path

from app.schemas.quotation import QuotationExtraction

load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")

CACHE_DIR = Path(__file__).resolve().parents[1] / "data" / "cache" / "llm"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

def _get_cache_key(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()

def _load_cache(key: str) -> Optional[QuotationExtraction]:
    cache_file = CACHE_DIR / f"{key}.json"
    if cache_file.exists():
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if data and data.get("items"):
                    return QuotationExtraction(**data)
                else:
                    return None

        except Exception:
            return None

    return None

def _save_cache(key:str, result: QuotationExtraction):
    cache_file = CACHE_DIR / f"{key}.json"
    with open (cache_file, "w") as f:
        json.dump(result.model_dump(), f, indent=2)



def extract_with_llm(text: str) -> Optional[QuotationExtraction]:
    cache_key = _get_cache_key(text)
    cached = _load_cache(cache_key)
    if cached:
        print("LLM cache hit")
        return cached
    
    prompt = f"""
    Extract quotation data from the following document text.
    Return only valid JSON with this structure:
    {{
        "quotation_number": "string or null",
        "supplier_name": "string or null",
        "items": [
            {{
                "description": "string or null",
                "part_number": "string or null",
                "quantity": integer or null,
                "unit_price": number or null,
                "currency": "string or null",
                "lead_time_days": integer or null,
                "warranty_months": integer or null,
                "condition": "string or null"
            }}
        ]
    }}
    If a field is not found, set it to null.
    Document text:
    {text}
    """
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "temperature": 0.0,
            },
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        content = data.get("response", "")

        # Ambil JSON dari respons
        json_start = content.find("{")
        json_end = content.rfind("}") + 1
        if json_start == -1 or json_end == 0:
            return None

        json_str = content[json_start:json_end]
        parsed = json.loads(json_str)

        # Pastikan items selalu list
        if "items" not in parsed or not isinstance(parsed["items"], list):
            parsed["items"] = []

        # Jika supplier_name null, set ke "Unknown" (opsional)
        if not parsed.get("supplier_name"):
            parsed["supplier_name"] = "Unknown"

        # Jika quotation_number null, set ke "Unknown" (opsional)
        if not parsed.get("quotation_number"):
            parsed["quotation_number"] = "Unknown"

        result = QuotationExtraction(**parsed)
        _save_cache(cache_key, result)

        return result

    except Exception as e:
        print(f"LLM extraction failed: {e}")
        return None