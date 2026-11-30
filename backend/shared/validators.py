"""Validation for structured rich content (no raw HTML is ever stored or rendered)."""
from django.core.exceptions import ValidationError

BLOCK_TYPES = {"paragraph", "math", "table", "image"}
MAX_TEXT = 5000


def validate_content_blocks(value):
    if not isinstance(value, list) or not value:
        raise ValidationError("Content must be a non-empty list of blocks.")
    for i, block in enumerate(value):
        if not isinstance(block, dict) or block.get("type") not in BLOCK_TYPES:
            raise ValidationError(f"Block {i}: type must be one of {sorted(BLOCK_TYPES)}.")
        kind = block["type"]
        if kind in {"paragraph", "math"}:
            text = block.get("text")
            if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
                raise ValidationError(f"Block {i}: 'text' must be a non-empty string up to {MAX_TEXT} characters.")
        elif kind == "table":
            rows = block.get("rows")
            ok = (
                isinstance(rows, list)
                and rows
                and all(isinstance(r, list) and r and all(isinstance(c, str) for c in r) for r in rows)
            )
            if not ok:
                raise ValidationError(f"Block {i}: 'rows' must be a non-empty list of string lists.")
        elif kind == "image":
            if not isinstance(block.get("asset"), str) or not block["asset"]:
                raise ValidationError(f"Block {i}: 'asset' reference is required.")
            if not isinstance(block.get("alt"), str) or not block["alt"].strip():
                raise ValidationError(f"Block {i}: 'alt' text is required for accessibility.")
