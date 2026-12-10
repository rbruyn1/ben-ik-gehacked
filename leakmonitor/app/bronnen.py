import json

import hibp
import hudsonrock
import leakcheck
import xon

BRONNEN = [xon, leakcheck, hudsonrock, hibp]
NAMEN = [b.BRON for b in BRONNEN]


def controleer_alle(con, actief=None):
    """Controleert alle e-mail-identifiers met toestemming bij alle bronnen. Geeft nieuwe findings terug."""
    nieuw = []
    bronnen_lijst = [b for b in BRONNEN if actief is None or b.BRON in actief]
    rijen = con.execute(
        """SELECT i.id, i.waarde, p.naam FROM identifiers i
           JOIN personen p ON p.id = i.persoon_id
           WHERE i.type = 'email' AND p.toestemming = 1"""
    ).fetchall()
    for rij in rijen:
        gelukt = 0
        for bron in bronnen_lijst:
            try:
                treffers = bron.zoek(rij["waarde"])
            except Exception as e:
                print(f"{bron.BRON} mislukt: {e}", flush=True)
                continue
            gelukt += 1
            for t in treffers:
                cur = con.execute(
                    """INSERT OR IGNORE INTO findings
                       (identifier_id, bron, extern_id, titel, datum, data_klassen)
                       VALUES (?,?,?,?,?,?)""",
                    (rij["id"], bron.BRON, t["extern_id"], t["titel"], t["datum"], json.dumps(t["data"])),
                )
                if not cur.rowcount:
                    con.execute(
                        """UPDATE findings SET datum = COALESCE(datum, ?),
                           data_klassen = CASE WHEN data_klassen IN ('[]', '') THEN ? ELSE data_klassen END
                           WHERE identifier_id = ? AND bron = ? AND extern_id = ?""",
                        (t["datum"], json.dumps(t["data"]), rij["id"], bron.BRON, t["extern_id"]))
                else:
                    nieuw.append({"persoon": rij["naam"], "email": rij["waarde"], "bron": bron.BRON,
                                  "breach": t["titel"], "datum": t["datum"], "data": t["data"]})
        if gelukt:
            con.execute("UPDATE identifiers SET laatst_gecontroleerd = datetime('now') WHERE id = ?", (rij["id"],))
        con.commit()
    return nieuw
