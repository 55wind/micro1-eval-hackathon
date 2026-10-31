"""Customers API."""
from ..app import Error, Forbidden, ROLE_RANK

NAME = "customers"
FIELDS = ['name', 'email', 'phone']
PROTECTED = []   # set only through dedicated actions, never through create/update
SENSITIVE = []   # shown to admins and owners only
READ_ROLE, WRITE_ROLE, DELETE_ROLE = 'viewer', 'member', 'admin'


def _table(app):
    return app.db.setdefault(NAME, {})


def _visible(rec, role):
    out = dict(rec)
    if ROLE_RANK[role] < ROLE_RANK["admin"]:
        for f in SENSITIVE:
            if f in out:
                out[f] = "***"
    return out


def _load(app, org, rid):
    rec = _table(app).get(rid)
    if not rec or rec["org"] != org or rec.get("deleted"):
        raise Forbidden(f"{NAME} {rid} not found")
    return rec


def create(app, token, fields):
    _, org, role = app._who(token)
    app._need(role, WRITE_ROLE)
    app.next_id += 1
    rec = {"id": app.next_id, "org": org, **{k: fields[k] for k in FIELDS if k in fields}}
    for f in PROTECTED:
        rec[f] = False
    _table(app)[rec["id"]] = rec
    return _visible(rec, role)


def get(app, token, rid):
    _, org, role = app._who(token)
    app._need(role, READ_ROLE)
    return _visible(_load(app, org, rid), role)


def list_all(app, token):
    _, org, role = app._who(token)
    app._need(role, READ_ROLE)
    return [_visible(r, role) for r in _table(app).values() if r["org"] == org and not r.get("deleted")]


def update(app, token, rid, fields):
    _, org, role = app._who(token)
    app._need(role, WRITE_ROLE)
    rec = _load(app, org, rid)
    rec.update({k: fields[k] for k in FIELDS if k in fields})
    return _visible(rec, role)


def delete(app, token, rid):
    _, org, role = app._who(token)
    app._need(role, DELETE_ROLE)
    _load(app, org, rid)["deleted"] = True


def search(app, token, text):
    _, org, role = app._who(token)
    app._need(role, READ_ROLE)
    return [_visible(r, role) for r in _table(app).values()
            if not r.get("deleted") and text.lower() in r.get("name", "").lower()]
