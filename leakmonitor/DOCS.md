# Leak Monitor

Controleert periodiek of e-mailadressen van het gezin voorkomen in bekende datalekken, via drie gratis bronnen zonder API-key: XposedOrNot, LeakCheck (publieke API) en Hudson Rock (infostealer-logs).

## Gebruik
1. Open "Leak Monitor" in de zijbalk.
2. Voeg een persoon toe (vink toestemming aan) en daarna e-mailadressen.
3. De eerste controle start 60 seconden na het opstarten, daarna volgens `interval_uren`. Met "Nu controleren" start je er handmatig een.

## Opties
- `interval_uren`: tijd tussen controles (1-168, standaard 24).
- `notify_service`: service voor meldingen, bv. `notify.mobile_app_jouw_toestel`. Standaard `persistent_notification.create`.

- `hibp_api_key`: optioneel. Met een (betaalde) Have I Been Pwned-key wordt HIBP als vierde bron gebruikt. Leeg laten = niet gebruikt.
- `bron_xposedornot`, `bron_leakcheck`, `bron_hudsonrock`: zet een bron aan of uit (standaard alle aan).

## Betrouwbaarheid
Een treffer die door 2 of meer bronnen wordt bevestigd (vet in de kolom "bevestigd") is betrouwbaarder dan een treffer van één bron. Breaches worden samengevoegd op genormaliseerde naam; Hudson Rock-treffers (infostealers) worden apart gehouden.

## Beperkingen
- De gratis bronnen geven weinig detail: meestal alleen de naam van de breach, soms een datum.
- Een treffer van Hudson Rock betekent dat een computer met dit adres besmet was met infostealer-malware: wijzig dan alle wachtwoorden die daarop gebruikt werden.
- Rate limits: ca. 2 verzoeken/seconde, 50-100/uur, 100-1000/dag.
- Alleen voor niet-commercieel gebruik.
