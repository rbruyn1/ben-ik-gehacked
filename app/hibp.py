import json
import os
import time

import requests

API = "https://haveibeenpwned.com/api/v3"
BRON = "hibp"
USER_AGENT = "leakmonitor-persoonlijk"


class HibpFout(Exception):
    pass


def breaches_voor(email, api_key=None, pauze=7.0):
    """Geeft lijst breaches voor één e-mailadres. Lege lijst = geen treffers."""
    api_key = api_key or os.environ.get("HIBP_API_KEY")
    if not api_key:
        raise HibpFout("Geen HIBP API-key ingesteld")
    url = f"{API}/breachedaccount/{requests.utils.quote(email)}"
    headers = {"hibp-api-key": api_key, "user-agent": USER_AGENT}
    for _ in range(3):
        r = requests.get(url, headers=headers, params={"truncateResponse": "false"}, timeout=20)
        if r.status_code == 200:
            time.sleep(pauze)
            return r.json()
        if r.status_code == 404:
            time.sleep(pauze)
            return []
        if r.status_code == 429:
            time.sleep(int(r.headers.get("retry-after", 10)) + 1)
            continue
        raise HibpFout(f"HIBP {r.status_code}: {r.text[:200]}")
    raise HibpFout("Rate limit blijft overschreden")


def controleer_alle(con, api_key=None):
    """Controleert alle e-mail-identifiers met toestemming. Geeft lijst nieuwe findings terug."""
    nieuw = []
    rijen = con.execute(
        """SELECT i.id, i.waarde, p.naam FROM identifiers i
           JOIN personen p ON p.id = i.persoon_id
           WHERE i.type = 'email' AND p.toestemming = 1"""
    ).fetchall()
    for rij in rijen:
        for b in breaches_voor(rij["waarde"], api_key):
            cur = con.execute(
                """INSERT OR IGNORE INTO findings
                   (identifier_id, bron, extern_id, titel, datum, data_klassen)
                   VALUES (?,?,?,?,?,?)""",
                (rij["id"], BRON, b["Name"], b.get("Title"), b.get("BreachDate"),
                 json.dumps(b.get("DataClasses", []))),
            )
            if cur.rowcount:
                nieuw.append({"persoon": rij["naam"], "email": rij["waarde"],
                              "breach": b.get("Title"), "datum": b.get("BreachDate"),
                              "data": b.get("DataClasses", [])})
        con.execute("UPDATE identifiers SET laatst_gecontroleerd = datetime('now') WHERE id = ?", (rij["id"],))
        con.commit()
    return nieuw
