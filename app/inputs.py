"""Shared input boundary for the command line and local web app."""
import json

from app.budget import validate

LIMIT = 131072


def _unique(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return fields


def parse(raw):
    if len(raw) > LIMIT:
        raise ValueError("Input exceeds 128 KiB")
    try:
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique)
    except (RecursionError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid UTF-8 JSON") from exc
    validate(data)
    return data
