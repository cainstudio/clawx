"""Generate the versioned JSON Schema for the wire contract."""

import json

from . import registry as r


def obj(properties, required=None):
    return {"type": "object", "properties": properties, "additionalProperties": False,
            "required": list(properties if required is None else required)}


def schema():
    hex64 = {"type": "string", "pattern": "^[0-9a-f]{64}$"}
    spec = {}
    for kind, required in r.KINDS.items():
        kind_schema = obj({
            "schema": {"const": f"clawx.{kind}.v1"},
            "kind": {"const": kind}, "origin": {"const": r.NATIVE[kind]},
            "subject": {"type": "string", "pattern": f"^{r.TOKEN.pattern}$"},
            "outcome": {"enum": list(r.OUTCOME[kind])}, "artifact": hex64,
            "links": obj({name: hex64 for name in required + r.OPTIONAL.get(kind, ())}, required),
        })
        spec[kind] = obj({"id": hex64, "body": kind_schema})
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://github.com/cainstudio/clawx/blob/main/schemas/evidence-bundle.schema.json",
        **obj({
            "schema": {"const": r.SCHEMA}, "sha256": hex64,
            "records": {"type": "array", "minItems": 1, "maxItems": 512,
                        "items": {"oneOf": [{"$ref": f"#/$defs/{name}"} for name in spec]}},
            "artifacts": {"type": "object", "minProperties": 1, "maxProperties": 512,
                          "propertyNames": hex64, "additionalProperties": {"type": "string", "contentEncoding": "base64"}},
        }), "$defs": spec,
    }


if __name__ == "__main__":
    print(json.dumps(schema(), indent=2, sort_keys=True))
