from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import openai


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.decision_json_adapter import parse_decision_json


def load_env_value(name: str) -> Optional[str]:
    for path in (ROOT / ".env", ROOT / ".env.local"):
        if not path.exists():
            continue
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key == name:
                return value
    return None


PROMPT = """
Ты извлекаешь состояние покерного стола с изображения для PokerBOT.

Верни ТОЛЬКО валидный JSON без markdown, комментариев и пояснений.
JSON должен подходить для endpoint `/decision/from-json`.

Обязательная структура:
{
  "game": {
    "type": "nlhe",
    "format": "tournament|cash|unknown",
    "table_size": number,
    "street": "preflop|flop|turn|river"
  },
  "hero": {
    "seat": number,
    "position": "BTN|SB|BB|CO|HJ|UTG|MP|null",
    "cards": ["Ah", "Kh"],
    "stack": number
  },
  "players": [
    {
      "seat": number,
      "position": "BTN|SB|BB|CO|HJ|UTG|MP|null",
      "stack": number,
      "current_bet": number,
      "status": "active|folded|sitting_out|all_in",
      "name": "optional visible name"
    }
  ],
  "board": ["As", "7d", "2c"],
  "pot": {
    "total": number,
    "to_call": number,
    "current_bet": number
  },
  "blinds": {
    "sb": number,
    "bb": number,
    "ante": number
  },
  "dealer": {
    "button_seat": number
  },
  "action_history": [
    {
      "street": "preflop|flop|turn|river",
      "seat": number,
      "action": "fold|check|call|bet|raise|all_in|post_blind|post_ante",
      "amount": number
    }
  ],
  "tournament": {},
  "auto_queue": true,
  "allow_mock_fallback": false,
  "allow_similar": true
}

Правила:
- Карты строго в формате RankSuit: Ah, Kd, Qs, Tc, 9h. Масти: c,d,h,s.
- `hero.cards` всегда ровно 2 карты. Если карты героя не видны, поставь [] и добавь предупреждение в `_warnings`.
- `board` должен содержать 0 карт на preflop, 3 на flop, 4 на turn, 5 на river.
- Все суммы должны быть в одной системе единиц. Если можно, нормализуй в BB: bb=1.0, sb=0.5.
- Если на изображении суммы видны только в фишках, оставь их в фишках, но blinds укажи в тех же единицах.
- `players` содержит оппонентов, hero отдельно в `hero`.
- Не придумывай скрытые карты, скрытые ставки и скрытую историю действий.
- Если поле не видно, используй 0 для чисел, null для неизвестной позиции/имени и добавь объяснение в `_warnings`.
- Определи `street` по количеству карт на столе.
- `pot.current_bet` = максимальная текущая ставка на текущей улице.
- `pot.to_call` = сколько hero нужно доставить сейчас. Если hero может check, это 0.
- `dealer.button_seat` должен совпадать с seat игрока с кнопкой дилера, если кнопка видна.
- Верни дополнительные служебные поля `_confidence` от 0 до 1 и `_warnings` массив строк.
"""


def analyze_poker_table(image_path: Path, *, model: str, api_key: str) -> Dict[str, Any]:
    client = openai.OpenAI(api_key=api_key)
    data_url = _image_data_url(image_path)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": PROMPT},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=2200,
    )
    content = response.choices[0].message.content or "{}"
    return _loads_json_object(content)


def validate_project_json(payload: Dict[str, Any]) -> Dict[str, Any]:
    parsed = parse_decision_json(payload)
    report = {
        "valid": parsed.valid,
        "missing_fields": parsed.missing_fields,
        "errors": parsed.errors,
        "warnings": parsed.warnings,
        "derived": parsed.derived,
    }
    if parsed.situation is not None:
        report["normalized_situation"] = parsed.situation.model_dump(mode="json")
    return report


def _image_data_url(image_path: Path) -> str:
    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
    mime_type = mimetypes.guess_type(str(image_path))[0] or "image/jpeg"
    encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def _loads_json_object(content: str) -> Dict[str, Any]:
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, flags=re.DOTALL)
        if not match:
            raise
        payload = json.loads(match.group(0))
    if not isinstance(payload, dict):
        raise ValueError("Model response must be a JSON object.")
    return payload


def _write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract PokerBOT /decision/from-json payload from a poker table image.")
    parser.add_argument("image", nargs="?", default="poker_table.jpg", help="Path to screenshot/photo of the poker table.")
    parser.add_argument("--model", default="gpt-4.1-mini", help="Vision-capable OpenAI model.")
    parser.add_argument("--output", "-o", help="Optional path to save the extracted project JSON.")
    parser.add_argument("--validation-output", help="Optional path to save the local parser validation report.")
    parser.add_argument("--no-validate", action="store_true", help="Skip local PokerBOT JSON validation.")
    args = parser.parse_args()

    api_key = load_env_value("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY was not found in .env or .env.local.")

    image_path = Path(args.image)
    payload = analyze_poker_table(image_path, model=args.model, api_key=api_key)
    print(json.dumps(payload, indent=2, ensure_ascii=False))

    if args.output:
        _write_json(Path(args.output), payload)

    if not args.no_validate:
        validation = validate_project_json(payload)
        print("\n--- PokerBOT validation ---")
        print(json.dumps(validation, indent=2, ensure_ascii=False))
        if args.validation_output:
            _write_json(Path(args.validation_output), validation)
        return 0 if validation["valid"] else 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
