import time

import requests

API = "https://haveibeenpwned.com/api/v3"
BRON = "hibp"
USER_AGENT = "leakmonitor-persoonlijk"
API_KEY = None  # wordt door web.py gezet vanuit de opties


class HibpFout(Exception):
    pass


def zoek(email, pauze=7.0):
    """Optionele bron (betaalde key nodig). Zonder key wordt deze bron overgeslagen."""
    if not API_KEY:
        raise HibpFout("Geen HIBP API-key ingesteld")
    url = f"{API}/breachedaccount/{requests.utils.quote(email)}"
    headers = {"hibp-api-key": API_KEY, "user-agent": USER_AGENT}
    for _ in range(3):
        r = requests.get(url, headers=headers, params={"truncateResponse": "false"}, timeout=20)
        if r.status_code == 200:
            time.sleep(pauze)
            return [{"extern_id": b["Name"], "titel": b.get("Title") or b["Name"],
                     "datum": b.get("BreachDate"), "data": b.get("DataClasses", [])} for b in r.json()]
        if r.status_code == 404:
            time.sleep(pauze)
            return []
        if r.status_code == 429:
            time.sleep(int(r.headers.get("retry-after", 10)) + 1)
            continue
        raise HibpFout(f"HIBP {r.status_code}: {r.text[:200]}")
    raise HibpFout("Rate limit blijft overschreden")
