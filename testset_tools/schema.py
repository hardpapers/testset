"""A small JSON Schema checker: only the words that our own schemas use."""
import re

KNOWN = {"$schema", "$defs", "$ref", "title", "description", "type", "const", "enum", "pattern", "minLength", "maxLength", "minimum",
         "minItems", "maxItems", "items", "required", "properties", "additionalProperties", "oneOf", "anyOf"}
TYPES = {
    "object": lambda x: isinstance(x, dict),
    "array": lambda x: isinstance(x, list),
    "string": lambda x: isinstance(x, str),
    "boolean": lambda x: isinstance(x, bool),
    "null": lambda x: x is None,
    "number": lambda x: isinstance(x, (int, float)) and not isinstance(x, bool),
    "integer": lambda x: not isinstance(x, bool) and (isinstance(x, int) or isinstance(x, float) and x.is_integer()),
}


def errors(value, schema, root=None, at=""):
    """A list of sentences; empty if the value fits."""
    root = root or schema
    unknown = set(schema) - KNOWN
    if unknown:
        raise ValueError(f"schema word not supported: {sorted(unknown)}")
    if "$ref" in schema:
        return errors(value, root["$defs"][schema["$ref"].rsplit("/", 1)[1]], root, at)
    for word in ("oneOf", "anyOf"):
        if word in schema:
            return _choice(value, schema[word], root, at, word == "oneOf")
    where = at or "the line"
    if "type" in schema and not TYPES[schema["type"]](value):
        return [f"{where} must be of type {schema['type']}"]
    if "const" in schema and not _equal(value, schema["const"]):
        return [f"{where} must be {schema['const']!r}"]
    if "enum" in schema and not any(_equal(value, x) for x in schema["enum"]):
        return [f"{where} must be one of {schema['enum']}"]
    found = []
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            found.append(f"{where} is empty")
        if len(value) > schema.get("maxLength", len(value)):
            found.append(f"{where} is longer than {schema['maxLength']} letters")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            found.append(f"{where} does not have the right form ({schema['pattern']}): {value!r}")
    if TYPES["number"](value) and "minimum" in schema and value < schema["minimum"]:
        found.append(f"{where} must be at least {schema['minimum']}")
    if isinstance(value, list):
        if not schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", len(value)):
            found.append(f"{where} has {len(value)} parts, which is not allowed")
        if "items" in schema:
            for n, x in enumerate(value):
                found += errors(x, schema["items"], root, f"{at}[{n}]")
    if isinstance(value, dict):
        known = schema.get("properties", {})
        found += [f"{where}: {k!r} is missing" for k in schema.get("required", []) if k not in value]
        for k, x in value.items():
            if k in known:
                found += errors(x, known[k], root, f"{at}.{k}" if at else k)
            elif schema.get("additionalProperties", True) is False:
                found.append(f"{where}: {k!r} is not known")
    return found


def _equal(a, b):
    return a == b and isinstance(a, bool) == isinstance(b, bool)


def _choice(value, choices, root, at, only_one):
    results = [errors(value, c, root, at) for c in choices]
    fits = results.count([])
    if fits == 1 or fits and not only_one:
        return []
    if fits:
        return [f"{at or 'the line'} fits several forms"]
    # name the faults of the form that was probably meant: the one whose fixed words agree
    if isinstance(value, dict):
        for c, result in zip(choices, results):
            c = root["$defs"][c["$ref"].rsplit("/", 1)[1]] if "$ref" in c else c
            fixed = {k: p["const"] for k, p in c.get("properties", {}).items() if "const" in p}
            if fixed and any(value.get(k) == x for k, x in fixed.items()):
                return result
    return min(results, key=len)
