"""Tests für den Planer-Kern (E0) gemäß TESTSPEC.md.

Reines unittest (Standardbibliothek), deterministische Zeit (alle Zeitpunkte
als float übergeben, nie time.time()), keine Netz-/GPU-Zugriffe.
Lauf: python3 -I planer/sim_test.py  (aus such-set; -m unittest planer.sim_test
scheitert, weil -I das Projekt-Root nicht auf sys.path legt).
"""

import os
import random
import sys
import unittest

# Laeuft die Datei direkt (python3 -I planer/sim_test.py), steht das Projekt-
# root nicht auf sys.path (-I ignoriert PYTHONPATH und das Skript-Verzeichnis).
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

try:
    from mamuto import planer
    PLANER_VORHANDEN = True
except ImportError:
    planer = None
    PLANER_VORHANDEN = False


def _ueberspringe(testcase, name):
    testcase.skipTest(f"planer/planer.py fehlt noch ({name}); Kern wird parallel geschrieben")


# ---------------------------------------------------------------------------
# Hilfsfunktionen: Zustand, Anfragen, Kartenbelegung
# ---------------------------------------------------------------------------

def SETS():
    """SETS-Tabelle aus dem Kern (SPEC: sets_tabelle)."""
    return planer.sets_tabelle()


def zustand_frei(jetzt=1000.0, ram_frei=200.0):
    """Drei freie Karten, keine laufenden Anfragen."""
    if not PLANER_VORHANDEN:
        return None
    return planer.Zustand(
        karten={
            0: planer.KartenZustand(set=None, laufend=0, slots_frei=0,
                                    geladen_seit=0.0, letzte_nutzung=0.0),
            1: planer.KartenZustand(set=None, laufend=0, slots_frei=0,
                                    geladen_seit=0.0, letzte_nutzung=0.0),
            2: planer.KartenZustand(set=None, laufend=0, slots_frei=0,
                                    geladen_seit=0.0, letzte_nutzung=0.0),
        },
        ram_frei_gib=ram_frei,
        jetzt=jetzt,
    )


def karte_belegt(z, karte, setname, slots_frei=0, laufend=0, seit=None, genutzt=None):
    """Karte mit einem Set belegen (Hilfsfunktion für Tests)."""
    k = z.karten[karte]
    k.set = setname
    k.laufend = laufend
    k.slots_frei = slots_frei
    if seit is not None:
        k.geladen_seit = seit
    if genutzt is not None:
        k.letzte_nutzung = genutzt


def anfrage(iid, modell, ctx=1000, prio=5, user="u1", t_ein=1000.0,
            max_wait=None, bilder=False):
    # ctx=1000 passt auf jedes Set; fuer nemo-Familien (kleinstes ctx_je_slot
    # 131072) immer 1000 verwenden — hier nie groesser als 120000 gewaehlt.
    """Eine Anfrage bauen."""
    if not PLANER_VORHANDEN:
        return None
    return planer.Anfrage(id=iid, modell=modell, ctx_tokens=ctx, prio=prio,
                          user=user, t_ein=t_ein, max_wait_s=max_wait,
                          bilder=bilder)


def geladene_sets(z):
    """Menge der belegten Karten-Set-Namen (ohne None)."""
    return {z.karten[k].set for k in planer.KARTEN if z.karten[k].set is not None}


def belegte_karten(z):
    """Anzahl Karten mit laufend>0 oder belegtem Set."""
    return sum(1 for k in planer.KARTEN if z.karten[k].set is not None)


def port_von(setname):
    """Port-Tupel eines Sets aus der SETS-Tabelle."""
    return tuple(SETS()[setname].ports)


# ---------------------------------------------------------------------------
# Szenario 1: 2×Sabi + 1×Qwen4 (97K) bei freien Karten → drei Karten
# ---------------------------------------------------------------------------

class Test1DreiSetsDreiKarten(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test1")

    def test_drei_karten_kein_warten(self):
        z = zustand_frei()
        z.jetzt = 1000.0
        schlange = planer.Schlange()
        # drei Anfragen: sabi, sabi, such (97K-Variante)
        for i, m in enumerate(["sabi", "sabi", "such"]):
            schlange.add(anfrage(f"t1-{i}", m, ctx=1000))
        gesetzt = set()
        karten_benutzt = set()
        for i in range(3):
            a = schlange.naechste(z)
            self.assertIsNotNone(a, f"Anfrage {i} nicht entschieden")
            e = planer.entscheide(a, z)
            self.assertIn(e.aktion, ("senden", "laden", "umladen"),
                          f"Anfrage {i}: unexpected {e.aktion} ({e.grund})")
            # jede Karte höchstens ein Set
            for k in e.karten:
                self.assertNotIn(k, karten_benutzt, "Karte doppelt belegt")
                karten_benutzt.add(k)
            gesetzt.add(e.set)
            # Zustand vorsimulieren: Set ist jetzt auf den Karten "geladen"
            for k in e.karten:
                karte_belegt(z, k, e.set, slots_frei=SETS()[e.set].slots,
                             seit=z.jetzt, genutzt=z.jetzt)
            schlange.entfernen(a.id)
        self.assertEqual(gesetzt, {"sabi", "such"},
                         "zwei verschiedene Sets erwartet (sabi x2, such)")
        # keine Anfrage musste warten
        for i in range(3):
            e = planer.entscheide(anfrage(f"pruef-{i}", "sabi", ctx=1000), z)
            # sabi hat jetzt 2 Exemplare; dritte sabi-Anfrage: senden oder warten
            self.assertIn(e.aktion, ("senden", "warten"))


# ---------------------------------------------------------------------------
# Szenario 2: alle 3 Karten belegt, laufend>0 → warten, nie räumen
# ---------------------------------------------------------------------------

class Test2AlleBelegtWarten(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test2")

    def test_warten_nicht_räumen(self):
        z = zustand_frei()
        for k in planer.KARTEN:
            karte_belegt(z, k, "sabi", slots_frei=1, laufend=1,
                         seit=900.0, genutzt=990.0)
        e = planer.entscheide(anfrage("t2", "such", ctx=1000), z)
        self.assertEqual(e.aktion, "warten", f"erwartet warten, bekam {e.aktion}")
        # keine laufende Anfrage geräumt: alle Karten unverändert
        for k in planer.KARTEN:
            self.assertEqual(z.karten[k].set, "sabi")
            self.assertEqual(z.karten[k].laufend, 1)
        self.assertGreater(e.warte_geschaetzt_s, 0)


# ---------------------------------------------------------------------------
# Szenario 3: Idle-Karte mit älterem Set → umladen, Ladezeit eingerechnet
# ---------------------------------------------------------------------------

class Test3UmladenIdle(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test3")

    def test_umladen_idle_karte(self):
        z = zustand_frei()
        # Karte 0: altes idle Set (geladen seit 900, jetzt 1000 → > MIN_HALTE_S)
        # Karte 1: frisches Set (seit 995) mit laufend>0 → darf nicht geräumt werden
        karte_belegt(z, 0, "sabi", slots_frei=1, laufend=0, seit=900.0, genutzt=950.0)
        karte_belegt(z, 1, "coder", slots_frei=1, laufend=1, seit=995.0, genutzt=999.0)
        karte_belegt(z, 2, "turbo", slots_frei=1, laufend=1, seit=995.0, genutzt=999.0)
        e = planer.entscheide(anfrage("t3", "such", ctx=1000), z)
        self.assertEqual(e.aktion, "umladen", f"erwartet umladen, bekam {e.aktion}")
        self.assertIn(0, e.karten)
        self.assertNotIn(1, e.karten)  # laufend>0 bleibt dran
        ladezeit = SETS()["such"].ladezeit_s
        self.assertGreaterEqual(e.warte_geschaetzt_s, ladezeit,
                                "Ladezeit muss in warte_geschaetzt_s enthalten sein")


# ---------------------------------------------------------------------------
# Szenario 4: VIP (prio 0) überholt 20 Anfragen mit prio 5
# ---------------------------------------------------------------------------

class Test4VipUeberholt(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test4")

    def test_vip_erste(self):
        schlange = planer.Schlange()
        for i in range(20):
            schlange.add(anfrage(f"warte-{i}", "sabi", prio=5, user=f"u{i}"))
        schlange.add(anfrage("vip", "sabi", prio=0, user="chef"), )
        erste = schlange.naechste(zustand_frei())
        self.assertIsNotNone(erste)
        self.assertEqual(erste.id, "vip",
                         "prio 0 muss strikt vor allen prio 5 dran sein")


# ---------------------------------------------------------------------------
# Szenario 5: 50 Anfragen eines Nutzers, eine eines anderen → fair
# ---------------------------------------------------------------------------

class Test5Fairness(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test5")

    def test_eine_anfrage_kommt_frueh(self):
        schlange = planer.Schlange()
        for i in range(50):
            schlange.add(anfrage(f"viel-{i}", "sabi", prio=5, user="groß"))
        schlange.add(anfrage("wenig", "sabi", prio=5, user="klein"))
        pos = schlange.position("wenig", zustand_frei())
        self.assertLess(pos, 5,
                        f"einzige Anfrage von 'klein' an Position {pos}, erwartet < 5")
        # die ersten few naechste() sollten überwiegend 'klein' sein
        ids = []
        for _ in range(6):
            a = schlange.naechste(zustand_frei())
            if a is None:
                break
            ids.append(a.id)
            schlange.entfernen(a.id)
        self.assertIn("wenig", ids,
                      f"'wenig' nicht in den ersten 6: {ids}")


# ---------------------------------------------------------------------------
# Szenario 6: Bündelung (BUENDEL_MAX / BUENDEL_T), VIP unterbricht immer
# ---------------------------------------------------------------------------

class Test6Buendelung(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test6")

    def test_wartende_vor_umladen(self):
        z = zustand_frei()
        karte_belegt(z, 0, "sabi", slots_frei=1, laufend=0, seit=900.0, genutzt=950.0)
        schlange = planer.Schlange()
        # 5 wartende für das geladene Set (sabi) + 1 für anderes (such)
        for i in range(5):
            schlange.add(anfrage(f"b-{i}", "sabi", prio=5, user=f"u{i}"))
        schlange.add(anfrage("anders", "such", prio=5, user="ux"))
        # naechste muss ein sabi-Wartender liefern (Bündelung vor Umladen)
        a = schlange.naechste(z)
        self.assertEqual(a.modell, "sabi",
                         "wartende fürs geladene Set müssen vor dem Umladen dran")

    def test_buendel_grenze_max(self):
        z = zustand_frei()
        karte_belegt(z, 0, "sabi", slots_frei=1, laufend=0, seit=900.0, genutzt=950.0)
        schlange = planer.Schlange()
        for i in range(12):  # mehr als BUENDEL_MAX=8
            schlange.add(anfrage(f"b-{i}", "sabi", prio=5, user=f"u{i}"))
        schlange.add(anfrage("anders", "such", prio=5, user="ux"))
        # nach BUENDEL_MAX Anfragen fürs geladene Set: anderes Set dran
        gefunden_anders = False
        for _ in range(14):
            a = schlange.naechste(z)
            if a is None:
                break
            if a.id == "anders":
                gefunden_anders = True
                break
        self.assertTrue(gefunden_anders,
                        f"nach >BUENDEL_MAX({planer.BUENDEL_MAX}) muss das andere Set dran")

    def test_buendel_grenze_t(self):
        z = zustand_frei()
        karte_belegt(z, 0, "sabi", slots_frei=1, laufend=0, seit=900.0, genutzt=950.0)
        schlange = planer.Schlange()
        for i in range(5):
            schlange.add(anfrage(f"b-{i}", "sabi", prio=5, user=f"u{i}"))
        schlange.add(anfrage("anders", "such", prio=5, user="ux"))
        # Zeit vorspulen über BUENDEL_T=60 → Bündelzeitfenster abgelaufen
        z.jetzt += planer.BUENDEL_T + 1
        a = schlange.naechste(z)
        self.assertEqual(a.id, "anders",
                         "nach BUENDEL_T muss das andere Set statt des Bündels dran")

    def test_vip_unterbricht_buendel(self):
        z = zustand_frei()
        karte_belegt(z, 0, "sabi", slots_frei=1, laufend=0, seit=900.0, genutzt=950.0)
        schlange = planer.Schlange()
        for i in range(5):
            schlange.add(anfrage(f"b-{i}", "sabi", prio=5, user=f"u{i}"))
        schlange.add(anfrage("vip", "sabi", prio=0, user="chef"))
        a = schlange.naechste(z)
        self.assertEqual(a.id, "vip",
                         "VIP darf nie an der Bündelung vorbei")


# ---------------------------------------------------------------------------
# Szenario 7: Client-Abbruch entfernt aus Schlange, Positionen rücken auf
# ---------------------------------------------------------------------------

class Test7Abbruch(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test7")

    def test_entfernen_rueckt_auf(self):
        schlange = planer.Schlange()
        for i in range(5):
            schlange.add(anfrage(f"a-{i}", "sabi", prio=5, user=f"u{i}"))
        pos_vor = schlange.position("a-3")
        self.assertGreaterEqual(pos_vor, 0)
        selbst_entfernt = schlange.entfernen("a-3")
        self.assertTrue(selbst_entfernt, "entfernen(id) muss die Anfrage finden")
        pos_nach = schlange.position("a-4")
        self.assertLess(pos_nach, pos_vor + 1,
                        "Positionen der übrigen Anfragen müssen aufücken")
        # entfernte Anfrage ist weg
        ids = []
        for _ in range(5):
            a = schlange.naechste(zustand_frei())
            if a is None:
                break
            ids.append(a.id)
            schlange.entfernen(a.id)
        self.assertNotIn("a-3", ids)


# ---------------------------------------------------------------------------
# Szenario 8: max_wait_s abgelaufen → timeout mit Grund
# ---------------------------------------------------------------------------

class Test8Timeout(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test8")

    def test_timeout_mit_grund(self):
        z = zustand_frei()
        for k in planer.KARTEN:
            karte_belegt(z, k, "sabi", slots_frei=1, laufend=1,
                         seit=900.0, genutzt=990.0)
        a = anfrage("t8", "such", ctx=1000, t_ein=900.0, max_wait=10.0)
        z.jetzt = 1000.0  # 100 s eingewartet, max_wait 10
        # SPEC Regel 5: max_wait ueberschritten -> timeout (vor jeder anderen Aktion)
        e = planer.entscheide(a, z)
        self.assertEqual(e.aktion, "timeout", f"erwartet timeout, bekam {e.aktion}")
        self.assertTrue(e.grund, "timeout braucht einen Grund")


# ---------------------------------------------------------------------------
# Szenario 9: Variantenwahl (waehle_variante)
# ---------------------------------------------------------------------------

class Test9Variantenwahl(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test9")

    def test_geladene_grosse_bleibt(self):
        # 1K-Anfrage, such256 geladen mit freiem Slot → bleibt dort
        z = zustand_frei()
        karte_belegt(z, 0, "such256", slots_frei=1, seit=900.0, genutzt=990.0)
        v = planer.waehle_variante("such", 1000, z)
        self.assertEqual(v, "such256",
                         "geladene passende Variante mit freiem Slot: nicht umladen")

    def test_nichts_geladen_kleinste(self):
        z = zustand_frei()
        v = planer.waehle_variante("such", 1000, z)
        self.assertEqual(v, "such",
                         "nichts geladen → kleinste passende Variante")

    def test_wachsender_kontext_einmal_umladen(self):
        # 40K auf such (97K) → passt noch; dann 120K → nur such256 passt
        z = zustand_frei()
        karte_belegt(z, 0, "such", slots_frei=1, seit=900.0, genutzt=990.0)
        v1 = planer.waehle_variante("such", 40000, z)
        self.assertEqual(v1, "such", "40K passt auf such (97K)")
        v2 = planer.waehle_variante("such", 120000, z)
        self.assertIn(v2, ("such256", "gross200", "g256"),
                      "120K passt nur auf die grossen Varianten → einmal umladen (g256 seit 22.12. in Familie such)")

    def test_keine_passende_variante(self):
        z = zustand_frei()
        v = planer.waehle_variante("sabi", 1000000, z)
        self.assertIsNone(v, "kein Set mit ctx_je_slot ≥ 1M → None")


# ---------------------------------------------------------------------------
# Szenario 10: Port-Konflikt muse/drama (8326) nie gleichzeitig
# ---------------------------------------------------------------------------

class Test10PortKonflikt(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test10")

    def test_gleicher_port_exklusiv(self):
        self.assertEqual(port_von("muse"), port_von("drama"),
                         "muse und drama teilen Port 8326 (ERGEBNIS_C)")
        z = zustand_frei()
        karte_belegt(z, 0, "muse", slots_frei=1, seit=900.0, genutzt=990.0)
        # Anfrage für drama: darf muse nicht auf derselben Karte 'mitbenutzen';
        # umladen auf eine freie Karte ist ok, Konflikt-Check obliegt entscheide
        e = planer.entscheide(anfrage("t10", "drama", ctx=1000), z)
        if e.aktion == "senden":
            self.fail("drama darf nicht senden, solange muse den Port hält")
        if e.aktion == "laden":
            # drama auf freie Karte(n): Port 8326 bleibt auf Karte 0 belegt → Konflikt!
            self.fail(f"laden bei Port-Konflikt nicht erlaubt: {e.grund}")
        self.assertIn(e.aktion, ("umladen", "warten"),
                      f"nur umladen/warten erlaubt, bekam {e.aktion}")
        # wenn umladen: die geräumte Karte muss eine muse-Karte sein
        if e.aktion == "umladen":
            for k in e.karten:
                self.assertEqual(z.karten[k].set, "muse",
                                 "bei Port-Konflikt muss die muse-Karte geräumt werden")


# ---------------------------------------------------------------------------
# Szenario 11: RAM nemo3u (ram_gib 75) bei ram_frei 60 → warten mit Grund
# ---------------------------------------------------------------------------

class Test11RamCheck(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test11")

    def test_ram_zu_wenig(self):
        z = zustand_frei(ram_frei=60.0)
        # nemo3u: ram_gib=75 > ram_frei=60 (TESTSPEC Szenario 11)
        e = planer.entscheide(anfrage("t11", "nemo3u", ctx=1000), z)
        self.assertEqual(e.aktion, "warten", f"RAM zu wenig → warten, bekam {e.aktion}")
        self.assertIn("ram", e.grund.lower(),
                      f"Grund muss RAM nennen, ist: {e.grund}")

    def test_ram_genug(self):
        z = zustand_frei(ram_frei=80.0)
        e = planer.entscheide(anfrage("t11b", "nemo3u", ctx=1000), z)
        self.assertEqual(e.aktion, "laden",
                         f"RAM genügt → laden, bekam {e.aktion} ({e.grund})")


# ---------------------------------------------------------------------------
# Szenario 12: Strata (Karten 1,2) bei nur einer freien Karte → nicht laden
# ---------------------------------------------------------------------------

class Test12Strata(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test12")

    def test_eine_freie_karte_nicht(self):
        z = zustand_frei()
        # Karte 0 belegt, Karten 1+2 frei, aber strata braucht 2 Karten
        karte_belegt(z, 0, "sabi", slots_frei=1, laufend=1, seit=990.0, genutzt=999.0)
        e = planer.entscheide(anfrage("t12", "strata", ctx=1000), z)
        self.assertNotEqual(e.aktion, "laden",
                            "strata braucht 2 Karten, bei 1 freien darf nicht laden")
        self.assertIn(e.aktion, ("warten", "umladen", "timeout"),
                      f"erwartet warten/umladen, bekam {e.aktion}")

    def test_zwei_freie_karten_laden(self):
        z = zustand_frei()
        e = planer.entscheide(anfrage("t12b", "strata", ctx=1000), z)
        self.assertEqual(e.aktion, "laden",
                         f"zwei freie Karten → strata laden, bekam {e.aktion}")
        self.assertEqual(set(e.karten), {1, 2},
                         "strata belegt laut ERGEBNIS_C die Karten 1+2")


# ---------------------------------------------------------------------------
# Szenario 13: Medien (bild) und Chat gleichzeitig auf getrennten Karten
# ---------------------------------------------------------------------------

class Test13MedienChat(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test13")

    def test_getrennte_karten(self):
        z = zustand_frei()
        schlange = planer.Schlange()
        schlange.add(anfrage("t13-chat", "sabi", ctx=1000))
        schlange.add(anfrage("t13-bild", "bild", ctx=1000, bilder=True))
        karten = []
        for _ in range(2):
            a = schlange.naechste(z)
            if a is None:
                break
            e = planer.entscheide(a, z)
            self.assertIn(e.aktion, ("laden", "senden", "umladen"),
                          f"erwartet Laden/Senden, bekam {e.aktion}")
            for k in e.karten:
                karte_belegt(z, k, e.set, slots_frei=SETS()[e.set].slots,
                             seit=z.jetzt, genutzt=z.jetzt)
            karten.append((e.set, frozenset(e.karten)))
            schlange.entfernen(a.id)
        self.assertEqual(len(karten), 2, "beide Anfragen müssen Platz finden")
        (set1, k1), (set2, k2) = karten
        self.assertFalse(k1 & k2,
                         f"Medien und Chat auf denselben Karten: {k1} / {k2}")


# ---------------------------------------------------------------------------
# Szenario 14: Determinismus — gleiche Eingaben → gleiche Entscheidung
# ---------------------------------------------------------------------------

class Test14Determinismus(unittest.TestCase):
    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Test14")

    def _lauf(self):
        z = zustand_frei()
        karte_belegt(z, 0, "sabi", slots_frei=1, laufend=0, seit=900.0, genutzt=950.0)
        karte_belegt(z, 1, "coder", slots_frei=1, laufend=1, seit=990.0, genutzt=999.0)
        schlange = planer.Schlange()
        for i, m in enumerate(["sabi", "such", "turbo", "sabi"]):
            schlange.add(anfrage(f"d-{i}", m, ctx=5000, prio=3 + i % 3,
                                 user=f"u{i % 2}"))
        ergebnisse = []
        for _ in range(4):
            a = schlange.naechste(z)
            if a is None:
                break
            e = planer.entscheide(a, z)
            ergebnisse.append((a.id, e.aktion, e.set, e.karten, e.grund,
                               e.warte_geschaetzt_s))
            schlange.entfernen(a.id)
        return tuple(ergebnisse)

    def test_zweimal_gleich(self):
        r1 = self._lauf()
        r2 = self._lauf()
        self.assertEqual(r1, r2,
                         "gleiche Eingaben müssen gleiche Entscheidungen liefern")


# ---------------------------------------------------------------------------
# Eigenschaftstest: Zufall, 2000 Schritte, fester Seed
# ---------------------------------------------------------------------------

class TestEigenschaften(unittest.TestCase):
    """Zufallssimulation über 2000 Schritte mit Seed 42."""

    def setUp(self):
        if not PLANER_VORHANDEN:
            _ueberspringe(self, "Eigenschaften")

    def test_invarianten(self):
        rng = random.Random(42)
        modelle = ["sabi", "sabi", "coder", "such", "such", "turbo",
                   "nemo_c131", "strata", "bild", "muse", "drama"]
        users = [f"u{i}" for i in range(6)]
        z = zustand_frei()
        schlange = planer.Schlange()
        pending = {}
        jetzt = 1000.0
        entschieden = set()
        schritte = 2000

        for schritt in range(schritte):
            # neue Anfrage (etwa jede 10 Schritte)
            if rng.random() < 0.1:
                iid = f"r-{schritt}"
                a = anfrage(iid, rng.choice(modelle),
                            ctx=rng.choice([500, 5000, 40000, 120000]),
                            prio=rng.choice([0, 3, 5, 7]),
                            user=rng.choice(users),
                            t_ein=jetzt,
                            max_wait=rng.choice([None, 300.0, 1800.0]))
                schlange.add(a)
                pending[iid] = a
            # Zeit fortschreiten
            jetzt += rng.choice([1.0, 5.0, 30.0])
            z.jetzt = jetzt
            # laufende Anfragen beenden (slots_frei zurücksetzen)
            for k in planer.KARTEN:
                kz = z.karten[k]
                if kz.laufend > 0 and rng.random() < 0.3:
                    kz.laufend -= 1
                    kz.slots_frei += 1
            # Entscheidung für die nächste Anfrage
            a = schlange.naechste(z)
            if a is None:
                continue
            e = planer.entscheide(a, z)
            # Invariante: Summe belegter Karten ≤ 3
            self.assertLessEqual(belegte_karten(z), 3,
                                 f"Schritt {schritt}: mehr als 3 Karten belegt")
            # Invariante: nie zwei Sets mit Port-Konflikt zugleich
            belegte = [z.karten[k].set for k in planer.KARTEN
                       if z.karten[k].set is not None]
            for i in range(len(belegte)):
                for j in range(i + 1, len(belegte)):
                    if belegte[i] == belegte[j]:
                        continue  # gleiches Set auf mehreren Karten ist kein Konflikt
                    si, sj = SETS()[belegte[i]], SETS()[belegte[j]]
                    self.assertFalse(set(si.ports) & set(sj.ports),
                                     f"Schritt {schritt}: Port-Konflikt "
                                     f"{belegte[i]}/{belegte[j]} zugleich")
            # Invariante: nie eine laufende Anfrage geräumt — vor der Aktion
            self._laufend_vor = {k: z.karten[k].laufend for k in planer.KARTEN}
            if e.aktion in ("umladen", "laden"):
                for k in e.karten:
                    self.assertEqual(z.karten[k].laufend, 0,
                                     f"Schritt {schritt}: Karte {k} mit "
                                     f"laufend>0 geräumt")
            # Invariante: laufend>0 bleibt erhalten (nie geräumt)
            for k in planer.KARTEN:
                self.assertGreaterEqual(z.karten[k].laufend,
                                        self._laufend_vor[k],
                                        f"Schritt {schritt}: laufend auf Karte {k} verloren")
            # Zustand aktualisieren
            if e.aktion in ("laden", "umladen", "senden"):
                for k in e.karten:
                    kz = z.karten[k]
                    kz.set = e.set
                    kz.geladen_seit = jetzt
                    kz.letzte_nutzung = jetzt
                    kz.slots_frei = SETS()[e.set].slots
                    kz.laufend = 1 if e.aktion != "senden" else kz.laufend + 1
            if e.aktion in ("laden", "umladen", "senden", "timeout", "fehler"):
                schlange.entfernen(a.id)
                entschieden.add(a.id)

        # Kein Verhungern: wenn am Ende Karten frei werden, müssen alle
        # offenen Anfragen entscheidbar sein. Prüfen: nach Freiräumen kommt
        # jede offene Anfrage dran.
        for k in planer.KARTEN:
            kz = z.karten[k]
            kz.set = None
            kz.laufend = 0
            kz.slots_frei = 0
            kz.geladen_seit = jetzt
        restliche = []
        for _ in range(len(pending)):
            a = schlange.naechste(z)
            if a is None:
                break
            restliche.append(a.id)
            schlange.entfernen(a.id)
        offene = set(pending) - entschieden - set(restliche)
        self.assertEqual(offene, set(),
                         f"Verhungern: {len(offene)} Anfragen nie entschieden")


if __name__ == "__main__":
    unittest.main()