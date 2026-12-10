import time

import requests

API = "https://cavalier.hudsonrock.com/api/json/v2/osint-tools/search-by-email"
BRON = "hudsonrock"
USER_AGENT = "leakmonitor-persoonlijk"


class HudsonRockFout(Exception):
    pass


def zoek(email, pauze=3.0):
    """Controleert of het adres voorkomt in infostealer-logs (besmette computers)."""
    for _ in range(3):
        r = requests.get(API, params={"email": email}, headers={"user-agent": USER_AGENT}, timeout=20)
        if r.status_code == 429:
            time.sleep(60)
            continue
        if r.status_code == 404:
            return []
        if r.status_code != 200:
            raise HudsonRockFout(f"Hudson Rock {r.status_code}: {r.text[:200]}")
        time.sleep(pauze)
        out = []
        for i, s in enumerate(r.json().get("stealers", [])):
            gedaan = s.get("date_compromised") or ""
            out.append({
                "extern_id": f"stealer-{gedaan or i}",
                "titel": "Infostealer-infectie",
                "datum": gedaan[:10] or None,
                "data": ["Inloggegevens uit infostealer-logs"],
            })
        return out
    raise HudsonRockFout("Rate limit blijft overschreden")
