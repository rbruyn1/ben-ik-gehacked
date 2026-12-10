import re
import time

import requests

API = "https://api.xposedornot.com/v1"
BRON = "xposedornot"
USER_AGENT = "leakmonitor-persoonlijk"


class XonFout(Exception):
    pass


def _parse(data):
    out = []
    for b in data.get("breaches", []) or []:
        for x in (b if isinstance(b, list) else [b]):
            if isinstance(x, dict):
                naam = x.get("breach_id") or x.get("breach") or x.get("name")
                if not naam:
                    continue
                dk = x.get("xposed_data") or []
                if isinstance(dk, str):
                    dk = [d.strip() for d in re.split(r"[;,]", dk) if d.strip()]
                datum = str(x.get("breached_date") or x.get("xposed_date") or "")[:10] or None
                out.append({"extern_id": naam, "titel": naam, "datum": datum, "data": list(dk)})
            elif x:
                out.append({"extern_id": str(x), "titel": str(x), "datum": None, "data": []})
    return out


def zoek(email, pauze=3.0):
    """Breaches voor één e-mailadres, met details als de API die geeft."""
    url = f"{API}/check-email/{requests.utils.quote(email)}"
    details = True
    for _ in range(4):
        params = {"include_details": "true"} if details else None
        r = requests.get(url, params=params, headers={"user-agent": USER_AGENT}, timeout=20)
        if r.status_code == 200:
            time.sleep(pauze)
            return _parse(r.json())
        if r.status_code == 404:
            time.sleep(pauze)
            return []
        if r.status_code == 429:
            time.sleep(60)
            continue
        if details:
            details = False  # opnieuw proberen zonder details
            continue
        raise XonFout(f"XposedOrNot {r.status_code}: {r.text[:200]}")
    raise XonFout("Rate limit blijft overschreden")
