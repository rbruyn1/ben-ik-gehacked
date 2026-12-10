import json
import os
import re
import threading
import time

from flask import Flask, redirect, render_template_string, request

import bronnen
import db
import notify

OPTIONS_PAD = os.environ.get("OPTIONS_PAD", "/data/options.json")
DATA_DIR = os.environ.get("DATA_DIR", "/data")
DB_PAD = os.path.join(DATA_DIR, "leakmonitor.db")

app = Flask(__name__)
slot = threading.Lock()


def opties():
    try:
        with open(OPTIONS_PAD) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def controle():
    if not slot.acquire(blocking=False):
        return
    try:
        o = opties()
        con = db.connect(DB_PAD)
        try:
            nieuw = bronnen.controleer_alle(con, [n for n in bronnen.NAMEN if o.get(f"bron_{n}", True)])
        finally:
            con.close()
        if nieuw:
            notify.stuur(o.get("notify_service"), nieuw)
    except Exception as e:
        print("Controle mislukt:", e, flush=True)
    finally:
        slot.release()


def planner():
    time.sleep(60)
    while True:
        controle()
        time.sleep(max(1, int(opties().get("interval_uren", 24))) * 3600)


PAGINA = """<!doctype html><meta charset="utf-8">
<title>Leak Monitor</title>
<style>
body{font-family:sans-serif;margin:1rem;max-width:900px}
table{border-collapse:collapse;width:100%;margin:.5rem 0}
td,th{border-bottom:1px solid #8884;padding:.3rem;text-align:left}
.nieuw{font-weight:bold}
form.i{display:inline}
.sterk{font-weight:bold;color:#c0392b}
</style>
<h2>Leak Monitor</h2>
<form method="post" action="controle"><button>Nu controleren</button></form>
{% for p in personen %}
<h3>{{ p.naam }} {% if not p.toestemming %}(geen toestemming){% endif %}
  <form class="i" method="post" action="verwijder/{{ p.id }}"><button>Verwijder</button></form></h3>
  <form method="post" action="identifier">
    <input type="hidden" name="persoon_id" value="{{ p.id }}">
    <input name="email" type="email" placeholder="e-mailadres" required>
    <button>Toevoegen</button>
  </form>
  <table>
  {% for i in p.identifiers %}
    <tr><th colspan="5">{{ i.waarde }} <small>(laatst: {{ i.laatst_gecontroleerd or 'nooit' }})</small></th></tr>
    {% for f in i.findings %}
    <tr class="{{ f.status }}">
      <td>{{ f.titel }} <small>({{ f.bronnen|join(', ') }})</small></td><td>{{ f.datum or '' }}</td><td>{{ f.data_klassen }}</td>
      <td class="{{ 'sterk' if f.bronnen|length >= 2 }}">{{ f.bronnen|length }}&times; bevestigd</td>
      <td>{% if f.status == 'nieuw' %}<form method="post" action="gezien/{{ f.ids }}"><button>Gezien</button></form>{% else %}{{ f.status }}{% endif %}</td>
    </tr>
    {% endfor %}
  {% endfor %}
  </table>
{% endfor %}
<h3>Persoon toevoegen</h3>
<form method="post" action="persoon">
  <input name="naam" placeholder="naam" required>
  <label><input type="checkbox" name="toestemming" value="1"> Toestemming van deze persoon (of ouder)</label>
  <button>Toevoegen</button>
</form>
"""


def sleutel(f):
    if f["bron"] == "hudsonrock":
        return "stealer:" + f["extern_id"]
    n = re.sub(r"\.(com|net|org|nl|be|io|co|uk|de|fr|ru)$", "", f["titel"].lower())
    return re.sub(r"[^a-z0-9]", "", n)


def samenvoegen(rijen):
    """Voegt dezelfde breach uit verschillende bronnen samen tot één regel."""
    groepen = {}
    for f in rijen:
        g = groepen.setdefault(sleutel(f), {"ids": [], "titel": f["titel"], "datum": None,
                                            "data": [], "bronnen": [], "status": "gezien"})
        g["ids"].append(str(f["id"]))
        g["datum"] = g["datum"] or f["datum"]
        for d in json.loads(f["data_klassen"] or "[]"):
            if d not in g["data"]:
                g["data"].append(d)
        if f["bron"] not in g["bronnen"]:
            g["bronnen"].append(f["bron"])
        if f["status"] == "nieuw":
            g["status"] = "nieuw"
    return [{"ids": ",".join(g["ids"]), "titel": g["titel"], "datum": g["datum"],
             "data_klassen": ", ".join(g["data"]), "bronnen": g["bronnen"], "status": g["status"]}
            for g in groepen.values()]


@app.get("/")
def index():
    con = db.connect(DB_PAD)
    personen = []
    for p in con.execute("SELECT * FROM personen ORDER BY naam"):
        p = dict(p)
        p["identifiers"] = []
        for i in con.execute("SELECT * FROM identifiers WHERE persoon_id=?", (p["id"],)):
            i = dict(i)
            i["findings"] = []
            i["findings"] = samenvoegen(con.execute(
                "SELECT * FROM findings WHERE identifier_id=? ORDER BY datum DESC", (i["id"],)).fetchall())
            p["identifiers"].append(i)
        personen.append(p)
    con.close()
    return render_template_string(PAGINA, personen=personen)


def _schrijf(sql, args=()):
    con = db.connect(DB_PAD)
    con.execute(sql, args)
    con.commit()
    con.close()


@app.post("/persoon")
def persoon():
    _schrijf("INSERT INTO personen (naam, toestemming) VALUES (?,?)",
             (request.form["naam"].strip(), 1 if request.form.get("toestemming") else 0))
    return redirect("./")


@app.post("/identifier")
def identifier():
    email = request.form["email"].strip().lower()
    if "@" in email:
        _schrijf("INSERT OR IGNORE INTO identifiers (persoon_id, type, waarde) VALUES (?, 'email', ?)",
                 (request.form["persoon_id"], email))
    return redirect("./")


@app.post("/verwijder/<int:pid>")
def verwijder(pid):
    _schrijf("DELETE FROM personen WHERE id=?", (pid,))
    return redirect("../")


@app.post("/gezien/<ids>")
def gezien(ids):
    for fid in ids.split(","):
        if fid.isdigit():
            _schrijf("UPDATE findings SET status='gezien' WHERE id=?", (int(fid),))
    return redirect("../")


@app.post("/controle")
def controle_nu():
    threading.Thread(target=controle, daemon=True).start()
    return redirect("./")


if __name__ == "__main__":
    os.makedirs(DATA_DIR, exist_ok=True)
    db.connect(DB_PAD).close()
    threading.Thread(target=planner, daemon=True).start()
    app.run(host="0.0.0.0", port=8099)
