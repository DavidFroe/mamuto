import unittest
from mamuto.engines.registry import ENGINES, MODELL_QUELLEN


class EngineRegistry(unittest.TestCase):
    def test_quellen_bekannt(self):
        for e in ENGINES.values():
            for q in e.quellen:
                self.assertIn(q, MODELL_QUELLEN, f"{e.name}: unbekannte Quelle {q}")

    def test_repo_nur_https_oder_none(self):
        for e in ENGINES.values():
            self.assertTrue(e.repo is None or e.repo.startswith("https://github.com/"), e.name)


if __name__ == "__main__":
    unittest.main()
