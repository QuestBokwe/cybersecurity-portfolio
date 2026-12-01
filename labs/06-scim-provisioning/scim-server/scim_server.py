"""Minimal SCIM 2.0 test endpoint for Entra ID provisioning (lab use only).

Standard library only. Stores users in users.json and logs every request to
requests.log so each provisioning action can be traced.

Usage:
    set SCIM_TOKEN=<long random value>      (never commit this)
    python scim_server.py [port]

Expose it to Entra over HTTPS with a tunnel, e.g.
    cloudflared tunnel --url http://localhost:8085
and use https://<tunnel-host>/scim/v2 as the Tenant URL.

Deliberate app rule (used in the lab's failure analysis): like many SaaS apps,
this endpoint rejects users without name.familyName (HTTP 400).
"""
import json, os, re, sys, uuid, threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "users.json")
LOG = os.path.join(HERE, "requests.log")
TOKEN = os.environ.get("SCIM_TOKEN", "")
USER_SCHEMA = "urn:ietf:params:scim:schemas:core:2.0:User"
LIST_SCHEMA = "urn:ietf:params:scim:api:messages:2.0:ListResponse"
ERR_SCHEMA = "urn:ietf:params:scim:api:messages:2.0:Error"
PATCH_SCHEMA = "urn:ietf:params:scim:api:messages:2.0:PatchOp"
lock = threading.Lock()


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load():
    if os.path.exists(DB):
        with open(DB, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save(users):
    with open(DB, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)


def log(line):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def as_bool(v):
    # Entra sends booleans as strings in PATCH ("False"/"True").
    return v if isinstance(v, bool) else str(v).strip().lower() == "true"


def set_path(user, path, value):
    """Apply a SCIM attribute path such as 'displayName', 'name.familyName',
    'emails[type eq "work"].value' or 'active'."""
    m = re.fullmatch(r'(\w+)\[type eq "(\w+)"\]\.(\w+)', path)
    if m:
        attr, typ, sub = m.groups()
        items = user.setdefault(attr, [])
        for it in items:
            if it.get("type") == typ:
                it[sub] = value
                return
        items.append({"type": typ, sub: value, "primary": True})
        return
    if path.startswith("urn:"):  # enterprise extension, e.g. ...:User:department
        ext, _, attr = path.rpartition(":")
        user.setdefault(ext, {})[attr] = value
        return
    parts = path.split(".")
    tgt = user
    for p in parts[:-1]:
        tgt = tgt.setdefault(p, {})
    tgt[parts[-1]] = as_bool(value) if parts[-1] == "active" else value


class Handler(BaseHTTPRequestHandler):
    server_version = "LabSCIM/1.0"

    def log_message(self, *a):  # silence default access log; we log ourselves
        pass

    def send(self, code, body=None):
        data = b"" if body is None else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/scim+json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        log(f"{now()}   <- {code}")

    def error(self, code, detail):
        self.send(code, {"schemas": [ERR_SCHEMA], "status": str(code), "detail": detail})

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        return json.loads(raw) if raw else {}

    def authed(self):
        if not TOKEN or self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self.error(401, "Invalid or missing bearer token")
            return False
        return True

    def route(self):
        path = self.path.split("?", 1)[0].rstrip("/")
        m = re.fullmatch(r"/scim/v2/(Users|Groups)(?:/([^/]+))?", path)
        return (m.group(1), m.group(2)) if m else (None, None)

    def handle_any(self, method):
        b = self.body() if method in ("POST", "PUT", "PATCH") else None
        log(f"{now()} {method} {self.path}" + (f"  {json.dumps(b)}" if b else ""))
        if not self.authed():
            return
        res, rid = self.route()
        if res is None:
            return self.error(404, "Not found")
        if res == "Groups":  # groups are out of scope; answer politely
            if method == "GET":
                return self.send(200, {"schemas": [LIST_SCHEMA], "totalResults": 0, "Resources": [], "startIndex": 1, "itemsPerPage": 0})
            return self.error(501, "Groups not supported by this lab endpoint")
        with lock:
            users = load()
            if method == "GET" and rid is None:
                q = self.path.split("?", 1)[1] if "?" in self.path else ""
                m = re.search(r'filter=([^&]+)', q)
                found = list(users.values())
                if m:
                    from urllib.parse import unquote_plus
                    f = unquote_plus(m.group(1))
                    fm = re.fullmatch(r'(\w+) eq "(.*)"', f)
                    if fm:
                        attr, val = fm.groups()
                        found = [u for u in found if str(u.get(attr, "")).lower() == val.lower()]
                return self.send(200, {"schemas": [LIST_SCHEMA], "totalResults": len(found), "Resources": found, "startIndex": 1, "itemsPerPage": len(found)})
            if method == "GET":
                return self.send(200, users[rid]) if rid in users else self.error(404, "User not found")
            if method == "POST":
                if any(u.get("userName", "").lower() == b.get("userName", "").lower() for u in users.values()):
                    return self.error(409, "userName already exists")
                if not (b.get("name") or {}).get("familyName"):
                    return self.error(400, "Missing required attribute name.familyName")
                uid = str(uuid.uuid4())
                b["id"] = uid
                b["meta"] = {"resourceType": "User", "created": now(), "lastModified": now()}
                b.setdefault("active", True)
                users[uid] = b
                save(users)
                return self.send(201, b)
            if rid not in users:
                return self.error(404, "User not found")
            u = users[rid]
            if method == "PATCH":
                for op in b.get("Operations", []):
                    kind = op.get("op", "").lower()
                    if kind in ("replace", "add"):
                        if op.get("path"):
                            set_path(u, op["path"], op.get("value"))
                        else:
                            for k, v in (op.get("value") or {}).items():
                                set_path(u, k, v)
                    elif kind == "remove" and op.get("path"):
                        u.pop(op["path"], None)
                u["meta"]["lastModified"] = now()
                save(users)
                return self.send(200, u)
            if method == "PUT":
                b["id"] = rid
                b["meta"] = {**u.get("meta", {}), "lastModified": now()}
                users[rid] = b
                save(users)
                return self.send(200, b)
            if method == "DELETE":
                del users[rid]
                save(users)
                return self.send(204)
        self.error(405, "Method not allowed")

    def do_GET(self): self.handle_any("GET")
    def do_POST(self): self.handle_any("POST")
    def do_PATCH(self): self.handle_any("PATCH")
    def do_PUT(self): self.handle_any("PUT")
    def do_DELETE(self): self.handle_any("DELETE")


if __name__ == "__main__":
    if not TOKEN:
        sys.exit("Set SCIM_TOKEN first.")
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8085
    log(f"{now()} server start on 127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
