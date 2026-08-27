import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

# Tambahkan root project ke path agar bisa import dari app
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.services.document_processor import process_document
from app.schemas.quotation import NormalizedQuotation


def load_ground_truth(ground_truth_path: Path) -> Dict[str, Dict]:
    """Load ground truth and index by file_name."""
    with open(ground_truth_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {entry["file_name"]: entry["expected"] for entry in data}


def flatten_expected(expected: Dict) -> List[Tuple[str, Any]]:
    """Flatten quotation + items into list of (field_path, expected_value)."""
    fields = []
    # Quotation-level fields
    fields.append(("quotation_number", expected.get("quotation_number")))
    fields.append(("supplier_name", expected.get("supplier_name")))

    # Item-level fields
    items = expected.get("items", [])
    for idx, item in enumerate(items):
        for field in [
            "part_number",
            "description",
            "quantity",
            "unit_price",
            "currency",
            "lead_time_days",
            "warranty_months",
            "condition",
        ]:
            fields.append((f"items[{idx}].{field}", item.get(field)))
    return fields


def flatten_actual(actual: NormalizedQuotation) -> List[Tuple[str, Any]]:
    """Flatten actual NormalizedQuotation into same list of field paths."""
    fields = []
    fields.append(("quotation_number", actual.quotation_number))
    fields.append(("supplier_name", actual.supplier_name))

    for idx, item in enumerate(actual.items):
        fields.append((f"items[{idx}].part_number", item.part_number))
        fields.append((f"items[{idx}].description", item.description))
        fields.append((f"items[{idx}].quantity", item.quantity))
        fields.append((f"items[{idx}].unit_price", item.unit_price))
        fields.append((f"items[{idx}].currency", item.currency))
        fields.append((f"items[{idx}].lead_time_days", item.lead_time_days))
        fields.append((f"items[{idx}].warranty_months", item.warranty_months))
        fields.append((f"items[{idx}].condition", item.condition))
    return fields


def evaluate_file(
    raw_file: Path,
    expected: Dict,
) -> Dict:
    """Process a single file and compare against expected."""
    with open(raw_file, "rb") as f:
        content = f.read()

    try:
        actual = process_document(raw_file.name, content)
    except Exception as e:
        return {
            "file_name": raw_file.name,
            "error": str(e),
            "correct": 0,
            "total": 0,
            "fields": [],
        }

    expected_flat = flatten_expected(expected)
    actual_flat = flatten_actual(actual)

    # Check item count
    expected_item_count = len(expected.get("items", []))
    actual_item_count = len(actual.items)
    item_count_match = (expected_item_count == actual_item_count)

    # Build field comparison
    results = []
    for exp_field, exp_val in expected_flat:
        # Find matching actual field
        act_val = None
        for act_field, act_val_candidate in actual_flat:
            if act_field == exp_field:
                act_val = act_val_candidate
                break

        # Compare values
        if exp_val is None and act_val is None:
            is_correct = True
        elif isinstance(exp_val, (int, float)) and isinstance(act_val, (int, float)):
            is_correct = abs(float(exp_val) - float(act_val)) < 1e-6
        else:
            is_correct = (exp_val == act_val)

        results.append({
            "field": exp_field,
            "expected": exp_val,
            "actual": act_val,
            "correct": is_correct,
        })

    correct_count = sum(1 for r in results if r["correct"])
    total_count = len(results)

    return {
        "file_name": raw_file.name,
        "error": None,
        "item_count_match": item_count_match,
        "expected_item_count": expected_item_count,
        "actual_item_count": actual_item_count,
        "correct": correct_count,
        "total": total_count,
        "fields": results,
    }


def run_evaluation(
    raw_dir: Path,
    ground_truth_path: Path,
) -> Dict:
    """Run evaluation over all raw files."""
    ground_truth = load_ground_truth(ground_truth_path)

    results_per_file = []
    total_correct = 0
    total_fields = 0

    for raw_file in raw_dir.glob("*"):
        if raw_file.suffix.lower() not in [".pdf", ".xlsx"]:
            continue
        if raw_file.name not in ground_truth:
            print(f"Warning: No ground truth for {raw_file.name}, skipping")
            continue

        expected = ground_truth[raw_file.name]
        file_result = evaluate_file(raw_file, expected)
        results_per_file.append(file_result)

        total_correct += file_result.get("correct", 0)
        total_fields += file_result.get("total", 0)

    accuracy = total_correct / total_fields * 100 if total_fields > 0 else 0.0

    return {
        "summary": {
            "documents_evaluated": len(results_per_file),
            "fields_evaluated": total_fields,
            "fields_correct": total_correct,
            "field_accuracy": round(accuracy, 2),
        },
        "details": results_per_file,
    }


if __name__ == "__main__":
    import argparse
    PROJECT_ROOT = Path(__file__).resolve().parents[3]
    DATA_DIR = PROJECT_ROOT / "data"

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DATA_DIR / "quotations" / "raw",
        help="Directory containing raw PDF/XLSX files",
    )
    parser.add_argument(
        "--ground-truth",
        type=Path,
        default=DATA_DIR / "quotations" / "ground_truth" / "quotation_ground_truth.json",
        help="Path to ground truth JSON file",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DATA_DIR / "evaluation" / "evaluation_results.json",
        help="Output path for evaluation results",
    )
    args = parser.parse_args()

    result = run_evaluation(args.raw_dir, args.ground_truth)

    # Print summary
    print("\n=== Extraction Evaluation Summary ===")
    print(f"Documents evaluated : {result['summary']['documents_evaluated']}")
    print(f"Fields evaluated    : {result['summary']['fields_evaluated']}")
    print(f"Fields correct      : {result['summary']['fields_correct']}")
    print(f"Field accuracy      : {result['summary']['field_accuracy']:.2f}%")

    # Print per-file details
    for detail in result["details"]:
        print(f"\n--- {detail['file_name']} ---")
        if detail.get("error"):
            print(f"  ERROR: {detail['error']}")
            continue
        print(f"  Item count match: {detail['item_count_match']} (expected {detail['expected_item_count']}, got {detail['actual_item_count']})")
        print(f"  Correct fields : {detail['correct']}/{detail['total']}")
        # Optionally show incorrect fields
        incorrect = [f for f in detail["fields"] if not f["correct"]]
        if incorrect:
            print("  Incorrect fields:")
            for f in incorrect:
                print(f"    ✗ {f['field']}: expected={f['expected']}, actual={f['actual']}")

    # Save detailed results
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, default=str)

    print(f"\nDetailed results saved to {args.output}")