"""Apply the v2.1 transport changes to a copy of the installed Blessed 1.0 gateway.

Usage: python3 scripts/update_blessed_gateway.py gateway-1.0.py gateway-2.1.py
The input is the original Blessed gateway. Output must be a new file.
"""
import argparse
import hashlib
from pathlib import Path


BASE_SHA256 = "b7aef08293e0d6fd18b948f3c6d66355fef8faf5c76d7b085258838629638574"
EXTENDED_TRANSPORT = '''    if not isinstance(value, dict):
        raise RequestError("unsupported_schema")
    if value.get("schema") == "gx-universal-input-2.1":
        allowed = {"schema", "input_origin", "pillars", "samples", "birth", "observations",
                   "k", "action_scope", "zi_mode"}
        if set(value) - allowed:
            raise RequestError("unexpected_fields")
        for collection in ("samples", "observations"):
            if collection in value and (not isinstance(value[collection], list) or len(value[collection]) > 32):
                raise RequestError("at_most_32_samples_required")
        # The pinned backend validates both request modes and their nested fields.
        return value
    if value.get("schema") != "core-yongshen-input-0.1":'''


def updated_source(previous):
    if hashlib.sha256(previous).hexdigest() != BASE_SHA256:
        raise ValueError("input differs from Blessed gateway 1.0")
    text = previous.decode("utf-8")
    changes = (
        ('VERSION = "blessed-gateway-1.0"', 'VERSION = "blessed-gateway-2.1"'),
        ('if not isinstance(value, dict) or value.get("schema") != "core-yongshen-input-0.1":',
         EXTENDED_TRANSPORT.lstrip()),
        ('"response_schema": "bazi-evidence-chain-0.2", "max_samples": 32,',
         '"request_schemas": ["core-yongshen-input-0.1", "gx-universal-input-2.1"],\n'
         '                           "response_schema": "bazi-evidence-chain-0.2", "max_samples": 32,'),
        ('"calendar": "client_supplied_pillars"', '"calendar": "supplied_pillars_or_civil_datetime"'),
    )
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError("gateway change does not apply once")
        text = text.replace(old, new)
    compile(text, "gateway.py", "exec")
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    text = updated_source(args.previous.read_bytes())
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


if __name__ == "__main__":
    main()
