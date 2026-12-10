import os

import requests


def stuur(service, nieuw):
    token = os.environ.get("SUPERVISOR_TOKEN")
    if not token:
        print("Geen SUPERVISOR_TOKEN; notificatie overgeslagen", flush=True)
        return
    domein, _, naam = (service or "persistent_notification.create").partition(".")
    regels = [
        f"{f['persoon']} ({f['email']}): {f['breach']}" + (f" ({f['datum']})" if f['datum'] else "") + f" [{f['bron']}]"
        for f in nieuw
    ]
    r = requests.post(
        f"http://supervisor/core/api/services/{domein}/{naam}",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Nieuwe datalekken gevonden", "message": "\n".join(regels)},
        timeout=10,
    )
    if r.status_code >= 300:
        print(f"Notificatie mislukt: {r.status_code} {r.text[:200]}", flush=True)
