import time

import requests

API = "https://leakcheck.io/api/public"
BRON = "leakcheck"
USER_AGENT = "leakmonitor-persoonlijk"


class LeakCheckFout(Exception):
    pass


def zoek(email, pauze=3.0):
    for _ in range(3):
        r = requests.get(API, params={"check": email}, headers={"user-agent": USER_AGENT}, timeout=20)
        if r.status_code == 429:
            time.sleep(60)
            continue
        if r.status_code != 200:
            raise LeakCheckFout(f"LeakCheck {r.status_code}: {r.text[:200]}")
        d = r.json()
        time.sleep(pauze)
        if not d.get("success"):
            if "not found" in str(d.get("error", "")).lower():
                return []
            raise LeakCheckFout(f"LeakCheck: {d.get('error')}")
        out = []
        for s in d.get("sources", []):
            naam, datum = (s.get("name"), s.get("date")) if isinstance(s, dict) else (str(s), None)
            if naam:
                out.append({"extern_id": naam, "titel": naam, "datum": datum, "data": []})
        return out
    raise LeakCheckFout("Rate limit blijft overschreden")
