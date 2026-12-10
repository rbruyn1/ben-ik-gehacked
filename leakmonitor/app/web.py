import json
import os
import re
import threading
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import Flask, redirect, render_template_string, request

import bronnen
import db
import hibp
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


def actieve_bronnen(o):
    actief = [n for n in bronnen.NAMEN if o.get(f"bron_{n}", True)]
    if not o.get("hibp_api_key"):
        actief = [n for n in actief if n != "hibp"]
    return actief


def controle():
    if not slot.acquire(blocking=False):
        return
    try:
        o = opties()
        hibp.API_KEY = o.get("hibp_api_key")
        con = db.connect(DB_PAD)
        try:
            nieuw = bronnen.controleer_alle(con, actieve_bronnen(o))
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


PAGINA = """<!doctype html>
<html lang="nl">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Leak Monitor</title>
<style>
:root{
  --bg:#f3f5f7; --kaart:#ffffff; --tekst:#16202b; --gedempt:#5b6978; --rand:#d9e0e7;
  --accent:#0b6e6e; --accent-tekst:#ffffff;
  --ok:#1a7f4b; --nieuw:#b26a00; --nieuw-bg:#fff3de; --ernst:#b3261e; --ernst-bg:#fdebe9; --bekeken:#7a8794; --leeg:#a3aeb9;
}
@media (prefers-color-scheme:dark){
  :root{
    --bg:#0e1319; --kaart:#161d25; --tekst:#e8edf2; --gedempt:#9aa8b6; --rand:#2a3541;
    --accent:#45b9b3; --accent-tekst:#062220;
    --ok:#4cc38a; --nieuw:#f0b34a; --nieuw-bg:#2a2113; --ernst:#ff8f85; --ernst-bg:#2e1a18; --bekeken:#7f8c99; --leeg:#5d6b78;
  }
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tekst);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:880px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:1.6rem;line-height:1.2;margin:0;font-weight:700;letter-spacing:-.01em}
h2{font-size:1.15rem;margin:0;font-weight:650}
.gedempt{color:var(--gedempt)}
.kop{display:flex;justify-content:space-between;align-items:flex-start;gap:16px;flex-wrap:wrap;margin-bottom:20px}
.kop p{margin:.35rem 0 0}
button{font:inherit;cursor:pointer;border-radius:6px}
.primair{background:var(--accent);color:var(--accent-tekst);border:0;padding:.55rem 1rem;font-weight:600}
.klein{background:transparent;color:var(--tekst);border:1px solid var(--rand);padding:.25rem .7rem}
.klein:hover{border-color:var(--accent)}
.tekstknop{background:none;border:0;color:var(--gedempt);padding:.25rem .4rem}
.tekstknop:hover{color:var(--ernst);text-decoration:underline}
button:focus-visible,summary:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.persoon{background:var(--kaart);border:1px solid var(--rand);border-left:4px solid var(--leeg);border-radius:8px;margin:0 0 16px;padding:14px 16px}
.persoon.ok{border-left-color:var(--ok)}
.persoon.nieuw{border-left-color:var(--nieuw)}
.persoon.ernstig{border-left-color:var(--ernst)}
.persoon.bekeken{border-left-color:var(--bekeken)}
.persoon-kop{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.persoon-kop form{margin-left:auto}
.status{font-size:.85rem;font-weight:600;padding:.1rem .6rem;border-radius:99px;border:1px solid currentColor}
.status.ok{color:var(--ok)} .status.nieuw{color:var(--nieuw)} .status.ernstig{color:var(--ernst)}
.status.bekeken{color:var(--bekeken)} .status.leeg{color:var(--gedempt)}
.adres{margin-top:14px}
.adres-kop{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:.9rem}
.mail{font-weight:600;font-size:1rem;overflow-wrap:anywhere}
.treffers{list-style:none;margin:8px 0 0;padding:0;border:1px solid var(--rand);border-radius:8px;overflow:hidden}
.treffer{display:grid;grid-template-columns:minmax(0,1fr) 5.5rem 11rem 5rem;gap:2px 16px;align-items:center;padding:10px 12px;border-top:1px solid var(--rand)}
.treffer:first-child{border-top:0}
.treffer.nieuw{background:var(--nieuw-bg)}
.treffer.ernstig{background:var(--ernst-bg)}
.naam strong{display:block;overflow-wrap:anywhere}
.naam span{display:block;font-size:.85rem;color:var(--gedempt)}
.datum{color:var(--gedempt);font-size:.9rem}
.bevestiging{display:flex;align-items:center;gap:8px;font-size:.9rem}
.stippen{display:inline-flex;gap:4px}
.stip{width:10px;height:10px;border-radius:50%;border:1.5px solid var(--gedempt)}
.stip.vol{background:var(--accent);border-color:var(--accent)}
.actie{text-align:right}
.uitleg{grid-column:1/-1;margin:6px 0 0;font-size:.9rem;color:var(--ernst)}
.leeg-tekst{margin:8px 0 0;color:var(--gedempt);font-size:.9rem}
.waarschuwing{margin:10px 0 0;font-size:.9rem;color:var(--nieuw)}
details.toevoegen{margin-top:14px}
details.toevoegen summary{cursor:pointer;color:var(--accent);font-weight:600;width:fit-content}
details.toevoegen form{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:10px}
input[type=text],input[type=email]{font:inherit;padding:.45rem .65rem;border:1px solid var(--rand);border-radius:6px;background:var(--bg);color:var(--tekst);min-width:15rem;flex:1 1 15rem;max-width:26rem}
label.toestemming{display:flex;gap:8px;align-items:center;font-size:.9rem}
.nieuwe-persoon{background:var(--kaart);border:1px dashed var(--rand);border-radius:8px;padding:12px 16px}
.nieuwe-persoon details.toevoegen{margin-top:0}
@media (max-width:640px){
  .treffer{display:flex;flex-wrap:wrap;gap:4px 16px}
  .naam{flex:1 1 100%}
  .actie{margin-left:auto}
}
</style>
<main>
  <header class="kop">
    <div>
      <h1>Leak Monitor</h1>
      <p class="gedempt">{{ samenvatting }}{% if laatste %}. Laatst gecontroleerd {{ laatste }}{% endif %}</p>
    </div>
    <form method="post" action="controle"><button class="primair">Nu controleren</button></form>
  </header>

  {% for p in personen %}
  <section class="persoon {{ p.staat }}">
    <div class="persoon-kop">
      <h2>{{ p.naam }}</h2>
      <span class="status {{ p.staat }}">{{ p.label }}</span>
      <form method="post" action="verwijder/{{ p.id }}"><button class="tekstknop">Verwijder</button></form>
    </div>
    {% if not p.toestemming %}<p class="waarschuwing">Geen toestemming vastgelegd: deze adressen worden niet gecontroleerd.</p>{% endif %}

    {% for i in p.identifiers %}
    <div class="adres">
      <div class="adres-kop">
        <span class="mail">{{ i.waarde }}</span>
        <span class="gedempt">{% if i.laatst_gecontroleerd %}Gecontroleerd {{ i.laatst_tekst }}{% else %}Nog niet gecontroleerd{% endif %}</span>
      </div>
      {% if i.findings %}
      <ul class="treffers">
        {% for f in i.findings %}
        <li class="treffer {{ f.status }}{% if f.ernstig %} ernstig{% endif %}">
          <div class="naam"><strong>{{ f.titel }}</strong><span>{{ f.bron_namen }}</span>{% if f.data_klassen %}<span>Gelekt: {{ f.data_klassen }}</span>{% endif %}</div>
          <div class="datum">{{ f.datum or '' }}</div>
          <div class="bevestiging">
            {% set totaal = [aantal_bronnen, f.bronnen|length]|max %}
            <span class="stippen" aria-hidden="true">{% for n in range(totaal) %}<span class="stip{% if n < f.bronnen|length %} vol{% endif %}"></span>{% endfor %}</span>
            <span>{{ f.bronnen|length }} van {{ totaal }} bronnen</span>
          </div>
          <div class="actie">
            {% if f.status == 'nieuw' %}<form method="post" action="gezien/{{ f.ids }}"><button class="klein">Gezien</button></form>
            {% else %}<span class="gedempt">Gezien</span>{% endif %}
          </div>
          {% if f.ernstig %}<p class="uitleg">Een computer met dit adres was besmet met infostealer-malware. Wijzig de wachtwoorden die daarop gebruikt zijn.</p>{% endif %}
        </li>
        {% endfor %}
      </ul>
      {% elif i.laatst_gecontroleerd %}
      <p class="leeg-tekst">Geen treffers gevonden.</p>
      {% endif %}
    </div>
    {% endfor %}

    <details class="toevoegen">
      <summary>E-mailadres toevoegen</summary>
      <form method="post" action="identifier">
        <input type="hidden" name="persoon_id" value="{{ p.id }}">
        <input name="email" type="email" placeholder="naam@voorbeeld.be" required aria-label="E-mailadres">
        <button class="klein">Toevoegen</button>
      </form>
    </details>
  </section>
  {% endfor %}

  <div class="nieuwe-persoon">
    <details class="toevoegen"{% if not personen %} open{% endif %}>
      <summary>Persoon toevoegen</summary>
      <form method="post" action="persoon">
        <input name="naam" type="text" placeholder="Naam" required aria-label="Naam">
        <label class="toestemming"><input type="checkbox" name="toestemming" value="1"> Deze persoon (of ouder) geeft toestemming</label>
        <button class="klein">Toevoegen</button>
      </form>
    </details>
  </div>
</main>
</html>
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
             "data_klassen": ", ".join(g["data"]), "bronnen": g["bronnen"], "status": g["status"],
             "bron_namen": ", ".join(BRON_LABELS.get(b, b) for b in g["bronnen"]),
             "ernstig": "hudsonrock" in g["bronnen"]}
            for g in groepen.values()]


BRON_LABELS = {"xposedornot": "XposedOrNot", "leakcheck": "LeakCheck", "hudsonrock": "Hudson Rock", "hibp": "Have I Been Pwned"}


def lokaal(ts):
    """Zet een UTC-tijdstip uit de database om naar Belgische tijd."""
    if not ts:
        return None
    utc = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    try:
        return utc.astimezone(ZoneInfo("Europe/Brussels")).strftime("%Y-%m-%d %H:%M")
    except ZoneInfoNotFoundError:
        return utc.strftime("%Y-%m-%d %H:%M") + " UTC"


def mv(n, enkel, meer):
    return f"{n} {enkel if n == 1 else meer}"


@app.get("/")
def index():
    con = db.connect(DB_PAD)
    personen = []
    laatste = None
    adressen = 0
    for p in con.execute("SELECT * FROM personen ORDER BY naam"):
        p = dict(p)
        p["identifiers"] = []
        alle = []
        gecontroleerd = False
        for i in con.execute("SELECT * FROM identifiers WHERE persoon_id=?", (p["id"],)):
            i = dict(i)
            i["findings"] = samenvoegen(con.execute(
                "SELECT * FROM findings WHERE identifier_id=? ORDER BY datum DESC", (i["id"],)).fetchall())
            i["laatst_tekst"] = lokaal(i["laatst_gecontroleerd"])
            alle += i["findings"]
            adressen += 1
            if i["laatst_gecontroleerd"]:
                gecontroleerd = True
                laatste = max(laatste or "", i["laatst_gecontroleerd"])
            p["identifiers"].append(i)
        nieuw = [f for f in alle if f["status"] == "nieuw"]
        p["nieuw"] = len(nieuw)
        if not p["toestemming"]:
            p["staat"], p["label"] = "leeg", "Geen toestemming"
        elif not gecontroleerd:
            p["staat"], p["label"] = "leeg", "Nog niet gecontroleerd"
        elif any(f["ernstig"] for f in nieuw):
            p["staat"], p["label"] = "ernstig", "Actie nodig"
        elif nieuw:
            p["staat"], p["label"] = "nieuw", mv(len(nieuw), "nieuwe treffer", "nieuwe treffers")
        elif alle:
            p["staat"], p["label"] = "bekeken", mv(len(alle), "treffer, gezien", "treffers, gezien")
        else:
            p["staat"], p["label"] = "ok", "Geen treffers"
        personen.append(p)
    con.close()
    totaal_nieuw = sum(p["nieuw"] for p in personen)
    samenvatting = ", ".join([
        mv(len(personen), "persoon", "personen"),
        mv(adressen, "e-mailadres", "e-mailadressen"),
        "geen nieuwe treffers" if not totaal_nieuw else mv(totaal_nieuw, "nieuwe treffer", "nieuwe treffers"),
    ])
    return render_template_string(PAGINA, personen=personen, samenvatting=samenvatting, laatste=lokaal(laatste),
                                  aantal_bronnen=len(actieve_bronnen(opties())))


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
