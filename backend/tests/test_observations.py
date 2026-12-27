import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from gncitizen.utils.env import load_config
from server import get_app
from tests.common import getrequest

OBSERVATION_DEFAULTS = {
    "id_observation": 1,
    "id_program": None,
    "cd_nom": None,
    "name": None,
    "date": None,
    "count": None,
    "comment": None,
    "municipality": None,
    "geom": None,
    "json_data": None,
    "obs_txt": None,
    "email": None,
    "id_role": None,
    "validation_status": None,
    "uuid_sinp": None,
    "program_ref": None,
}


def make_fake_observation(**kwargs):
    obs = SimpleNamespace(**{**OBSERVATION_DEFAULTS, **kwargs})
    obs.as_dict = lambda *args, **kwargs: {}
    obs.get_feature = lambda: {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [5, 45]},
        "properties": {"cd_nom": obs.cd_nom, "name": obs.name},
    }
    return obs


class ObservationsTestCase(unittest.TestCase):
    def setUp(self):
        """Define test variables and initialize app."""
        self.app = get_app(load_config())
        self.client = self.app.test_client
        self.observations_post_data = {
            "cd_nom": 3582,
            "obs_txt": "Tada",
            "count": 1,
            "geometry": {"type": "Point", "coordinates": [5, 45]},
        }

    # def login_user(self, data):
    #     return self.client().post(mainUrl + 'login', data=data)

    def test_get_observations(self):
        response = getrequest("observations")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["type"], "FeatureCollection")
        self.assertIsInstance(data["features"], list)

    def _post_observation_without_name(self, taxon_response):
        from gncitizen.core.observations import routes
        from gncitizen.utils import taxonomy

        stored = {}
        form_data = {
            "cd_nom": "3582",
            "id_program": "1",
            "date": "2026-12-27",
            "count": "1",
            "municipality": "Test (00000)",
            "geometry": json.dumps({"type": "Point", "coordinates": [5, 45]}),
        }

        session = MagicMock()

        def add(obs):
            obs.program_ref = SimpleNamespace(registration_required=False, taxonomy_list=1)
            stored["obs"] = obs

        session.add.side_effect = add
        session.query.return_value.options.return_value.get.side_effect = lambda pk: stored["obs"]
        fake_db = SimpleNamespace(session=session, joinedload=lambda model: None)
        fake_programs_model = SimpleNamespace(
            query=SimpleNamespace(
                get=lambda pk: SimpleNamespace(registration_required=False, taxonomy_list=1)
            )
        )
        taxhub_response = Mock()
        taxhub_response.json.return_value = taxon_response

        with patch.object(routes, "db", fake_db), patch.object(
            routes, "ObservationModel", side_effect=make_fake_observation
        ), patch.object(routes, "ProgramsModel", fake_programs_model), patch.object(
            routes, "get_user_if_exists", return_value=None
        ), patch.object(
            routes, "get_one_observation", side_effect=lambda pk: stored["obs"]
        ), patch.object(
            routes, "save_upload_files", return_value=[]
        ), patch.object(
            routes, "taxhub_rest_get_taxon_list", return_value={"items": []}
        ), patch.object(
            taxonomy.session, "get", return_value=taxhub_response
        ):
            response = self.client().post("/api/observations", data=form_data)

        return response, stored["obs"].name

    def test_post_observation_without_name_uses_taxhub_taxon_name(self):
        response, name = self._post_observation_without_name(
            {
                "cd_nom": 3582,
                "cd_ref": 3582,
                "lb_nom": "Vulpes vulpes",
                "nom_valide": "Vulpes vulpes",
                "nom_vern": "Renard roux",
                "medias": [],
                "attributs": [],
            }
        )

        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        self.assertEqual(name, "Renard roux")

    def test_post_observation_without_name_falls_back_to_empty_name(self):
        for taxon_response in (
            {"items": []},
            {
                "cd_nom": 3582,
                "cd_ref": 3582,
                "nom_vern": None,
                "medias": [],
                "attributs": [],
            },
        ):
            with self.subTest(taxon_response=taxon_response):
                response, name = self._post_observation_without_name(taxon_response)

                self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
                self.assertEqual(name, "")

    # def test_post_observation(self):
    #     response = self.client().post(
    #         mainUrl + 'observations', data=self.observations_post_data)
    #     data = response.json()
    #     print(data)
    #     self.assertEqual(response.status_code, 200)
