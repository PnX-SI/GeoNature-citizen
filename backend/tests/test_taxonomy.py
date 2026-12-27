import unittest
from unittest.mock import Mock, patch

from gncitizen.utils.env import load_config
from server import get_app


class TaxonomyTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = get_app(load_config())

    def test_get_taxa_by_cd_nom_returns_taxon_dict(self):
        from gncitizen.utils import taxonomy

        response = Mock()
        response.json.return_value = {
            "cd_nom": 3582,
            "cd_ref": 3582,
            "lb_nom": "Vulpes vulpes",
            "nom_valide": "Vulpes vulpes",
            "nom_vern": "Renard roux",
            "medias": [],
            "attributs": [],
        }

        with patch.object(taxonomy.session, "get", return_value=response):
            taxon = taxonomy.get_taxa_by_cd_nom(3582)

        self.assertIsInstance(taxon, dict)
        self.assertEqual(taxon["cd_nom"], 3582)
        self.assertEqual(taxon["taxref"]["nom_vern"], "Renard roux")

    def test_get_taxa_by_cd_nom_returns_first_item_from_items_envelope(self):
        from gncitizen.utils import taxonomy

        response = Mock()
        response.json.return_value = {
            "items": [
                {
                    "cd_nom": 3582,
                    "cd_ref": 3582,
                    "lb_nom": "Vulpes vulpes",
                    "nom_valide": "Vulpes vulpes",
                    "nom_vern": "Renard roux",
                    "medias": [],
                    "attributs": [],
                }
            ]
        }

        with patch.object(taxonomy.session, "get", return_value=response):
            taxon = taxonomy.get_taxa_by_cd_nom(3582)

        self.assertIsInstance(taxon, dict)
        self.assertEqual(taxon["cd_nom"], 3582)
        self.assertEqual(taxon["taxref"]["nom_vern"], "Renard roux")

    def test_get_taxa_by_cd_nom_returns_empty_dict_when_not_found(self):
        from gncitizen.utils import taxonomy

        response = Mock()
        response.json.return_value = {"items": []}

        with patch.object(taxonomy.session, "get", return_value=response):
            taxon = taxonomy.get_taxa_by_cd_nom(3582)

        self.assertEqual(taxon, {})

    def test_get_taxon_from_cd_nom_route_returns_list(self):
        from gncitizen.core.taxonomy import routes as taxonomy_routes

        taxon = {
            "cd_nom": 3582,
            "taxref": {"nom_vern": "Renard roux"},
        }
        with patch.object(taxonomy_routes, "get_taxa_by_cd_nom", return_value=taxon):
            response = self.app.test_client().get("/api/taxonomy/taxon/3582")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [taxon])

    def test_get_taxon_from_cd_nom_route_returns_empty_list_when_not_found(self):
        from gncitizen.core.taxonomy import routes as taxonomy_routes

        with patch.object(taxonomy_routes, "get_taxa_by_cd_nom", return_value={}):
            response = self.app.test_client().get("/api/taxonomy/taxon/3582")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])
