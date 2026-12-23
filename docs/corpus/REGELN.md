# Regeln für alle Vorarbeit-Aufträge (Tor-Vereinfachung)
- NUR LESEN. Ändere keine Datei außer deiner eigenen Ergebnisdatei in diesem Ordner (`vorarbeit/`).
- Fasse `such_tor.py`, die Units und alles unter `/etc/systemd` NICHT an. Kein systemctl start/stop/restart, kein curl auf POST-Endpunkte des Tors (`/set`, `/pruefstand`, `/zweit`, `/bedarf`), keine GPU-Tests, kein Neustart, kein sudo.
- Erlaubt: Dateien lesen, grep, `curl -s localhost:8275/status` und `/v1/models` (nur GET), `systemctl cat/list-unit-files/is-active`.
- Arbeitsordner: <repo>/such-set/ (Hauptdatei such_tor.py, ca. 3279 Zeilen; Log such_tor.log). Plan: TOR_PLAN_VEREINFACHUNG_20261221.md, TOR_BESTANDSAUFNAHME_20261221.md.
- Jede Angabe mit Fundstelle (Datei:Zeile). Gesichertes von Vermutetem trennen. Nichts erfinden.
- Bericht an den Auftraggeber: höchstens 8 Zeilen. Details stehen in der Ergebnisdatei.
- Hinweis: Du läufst selbst über das Tor. Hängt/ruckelt deine Verbindung, schreibe in die Ergebnisdatei unter `## Beobachtung` Zeit und Art (Wartezeit, Fehler, Abbruch).
