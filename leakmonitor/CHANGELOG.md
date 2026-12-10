# Changelog

## 0.6.0
- XposedOrNot levert nu ook datum en gelekte gegevenstypes waar de API die geeft; bestaande treffers worden aangevuld.
- Gelekte gegevenstypes (bv. wachtwoorden) staan in de treffer.
- Optionele bron: Have I Been Pwned, alleen actief als `hibp_api_key` is ingevuld (betaalde key).
- Het aantal bronnen in "N van M bronnen" telt alleen actieve bronnen.

## 0.5.1
- Tijdstippen worden getoond in Belgische tijd (Europe/Brussels) in plaats van UTC.

## 0.5.0
- Nieuwe layout: kaart per persoon met statuslabel, treffers met bronnenindicator, donkere modus, geschikt voor smalle schermen.
- Tijdstippen zijn nu als UTC gelabeld.

## 0.4.1
- Fix: ontbrekende datum werd als "None" getoond.

## 0.4.0
- Dezelfde breach uit meerdere bronnen wordt samengevoegd tot één regel met het aantal bevestigende bronnen (vet bij 2 of meer).
- Per bron aan of uit te zetten via de opties `bron_xposedornot`, `bron_leakcheck` en `bron_hudsonrock`.

## 0.3.0
- Bronnen toegevoegd: LeakCheck (publieke API) en Hudson Rock (infostealer-logs), naast XposedOrNot.
- Een mislukte bron blokkeert de andere bronnen niet meer.
- Bron wordt getoond in de interface en in notificaties.

## 0.2.0
- Overgeschakeld van HIBP (betaald) naar de gratis XposedOrNot-API; geen API-key meer nodig.
- Optie `hibp_api_key` verwijderd.

## 0.1.0
- Eerste versie: webinterface via ingress, periodieke controle, notificaties.
