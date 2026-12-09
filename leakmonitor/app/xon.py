import time

import requests

API = "https://api.xposedornot.com/v1"
BRON = "xposedornot"
USER_AGENT = "leakmonitor-persoonlijk"


class XonFout(Exception):
    pass


def breaches_voor(email, pauze=3.0):
    """Geeft lijst breach-namen voor één e-mailadres. Lege lijst = geen treffers."""
    url = f"{API}/check-email/{requests.utils.quote(email)}"
    for _ in range(3):
        r = requests.get(url, headers={"user-agent": USER_AGENT}, timeout=20)
        if r.status_code == 200:
            namen = []
            for b in r.json().get("breaches", []):
                namen.extend(b if isinstance(b, list) else [b])
            time.sleep(pauze)
            return namen
        if r.status_code == 404:
            time.sleep(pauze)
            return []
        if r.status_code == 429:
            time.sleep(60)
            continue
        raise XonFout(f"XposedOrNot {r.status_code}: {r.text[:200]}")
    raise XonFout("Rate limit blijft overschreden")


def controleer_alle(con):
    """Controleert alle e-mail-identifiers met toestemming. Geeft lijst nieuwe findings terug."""
    nieuw = []
    rijen = con.execute(
        """SELECT i.id, i.waarde, p.naam FROM identifiers i
           JOIN personen p ON p.id = i.persoon_id
           WHERE i.type = 'email' AND p.toestemming = 1"""
    ).fetchall()
    for rij in rijen:
        for naam in breaches_voor(rij["waarde"]):
            cur = con.execute(
                """INSERT OR IGNORE INTO findings (identifier_id, bron, extern_id, titel, data_klassen)
                   VALUES (?,?,?,?,'[]')""",
                (rij["id"], BRON, naam, naam),
            )
            if cur.rowcount:
                nieuw.append({"persoon": rij["naam"], "email": rij["waarde"],
                              "breach": naam, "datum": None, "data": []})
        con.execute("UPDATE identifiers SET laatst_gecontroleerd = datetime('now') WHERE id = ?", (rij["id"],))
        con.commit()
    return nieuw
