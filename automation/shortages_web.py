"""Add a lossless browser download to an already validated Pages directory.

Only the manifest and its content-addressed payload are new. The ordinary
Shortages JS, JSON, CSV, audit and raw capture stay in the site as supplied.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def serialize(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def same(a, b):
    return type(a) is type(b) and a == b


def encode_column(values):
    if all(same(v, values[0]) for v in values):
        return {"one": values[0]}
    if all(isinstance(v, str) or v is None for v in values):
        codes = {value: i for i, value in enumerate(dict.fromkeys(values))}
        if len(codes) < len(values) * 0.6:
            return {"pool": list(codes), "indices": [codes[v] for v in values]}
    return {"values": values}


def history_column(records, histories):
    # A source can supply multiple observations. Preserve those arrays verbatim.
    if not all(isinstance(h, list) and len(h) == 1 and isinstance(h[0], dict) for h in histories):
        return {"values": histories}
    keys = list(histories[0][0])
    if not all(list(h[0]) == keys for h in histories):
        return {"values": histories}
    fields = {}
    for key in keys:
        values = [h[0][key] for h in histories]
        if (key != "history" and key in records[0]
                and all(same(r[key], v) for r, v in zip(records, values))):
            fields[key] = {"from": key}
        else:
            fields[key] = encode_column(values)
    return {"singleHistory": fields}


def compact(data):
    records = data["records"]
    keys = list(records[0])
    require(all(list(row) == keys for row in records), "Nonuniform report fields")
    require(len({row["record_key"] for row in records}) == len(records), "Duplicate report key")
    columns = {}
    for key in keys:
        values = [row[key] for row in records]
        columns[key] = history_column(records, values) if key == "history" else encode_column(values)
    meta = {k: v for k, v in data.items() if k != "records"}
    return {"format": 1, "meta": meta, "keys": list(data), "columns": columns}


def expand(bundle):
    def item(column, i, row):
        if "one" in column:
            return column["one"]
        if "values" in column:
            return column["values"][i]
        if "from" in column:
            return row[column["from"]]
        return column["pool"][column["indices"][i]]

    records = []
    columns = bundle["columns"]
    fields = columns.get("history", {}).get("singleHistory")
    for i in range(bundle["meta"]["summary"]["total_reports"]):
        row = {k: None if "singleHistory" in c else item(c, i, None) for k, c in columns.items()}
        if fields is not None:
            row["history"] = [{k: item(c, i, row) for k, c in fields.items()}]
        records.append(row)
    return {k: records if k == "records" else bundle["meta"][k] for k in bundle["keys"]}


def atomic_write(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(content)
    os.chmod(tmp.name, 0o644)
    os.replace(tmp.name, path)


def package(site):
    folder = Path(site) / "data"
    manifest = folder / "shortages-web-v1.json"
    require(not manifest.exists(), "Expected a fresh validated site")
    data = json.loads((folder / "consolidated.json").read_bytes())
    require(data["schema_version"] == 2 and data["source_audit"]["passed"] is True,
            "Missing source audit")
    count = len(data["records"])
    require(count >= 20000 and count == data["summary"]["total_reports"]
            == data["source_audit"]["source_records"] == data["provenance"]["source_report_count"],
            "Inconsistent report count")
    body = serialize(compact(data))
    payload = gzip.compress(body, compresslevel=7, mtime=0)
    rebuilt = expand(json.loads(gzip.decompress(payload)))
    require(serialize(rebuilt) == serialize(data), "Round trip changed data")
    require(b"window.SORC_DATA = " + serialize(rebuilt) + b";\n"
            == (folder / "consolidated.js").read_bytes(), "Browser copy differs")
    digest = hashlib.sha256(body).hexdigest()
    info = {"format": 1, "sha": digest, "length": len(body),
            "records": count, "snapshot": data["latest_snapshot"]}
    output = folder / ("shortages-" + digest + ".json.gz")
    require(not output.exists(), "Unexpected preexisting compact download")
    atomic_write(output, payload)
    require(output.read_bytes() == payload, "Incomplete download")
    # Publish the pointer last. A failed optional step leaves the normal data path intact.
    atomic_write(manifest, serialize(info))
    print(f"Verified {count} reports for {info['snapshot']}, {len(payload)} bytes, {digest}")


if __name__ == "__main__":
    package(sys.argv[1])
