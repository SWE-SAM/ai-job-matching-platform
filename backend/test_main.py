import os
import unittest
from unittest.mock import patch, Mock

from fastapi.testclient import TestClient
import numpy as np

import main

client = TestClient(main.app)


class TestJobMatching(unittest.TestCase):
    def test_clean_cv_text(self):
        with patch("main.get_stop_words", return_value={"the", "and", "a"}):
            self.assertEqual(main.clean_cv_text("the software engineer and a developer"), "software engineer developer")
            self.assertEqual(main.clean_cv_text("PYTHON Developer"), "python developer")

    def test_health(self):
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": "Backend is running"})

    def test_text_extraction(self):
        self.assertEqual(main.extract_text("sample.txt", b"Sample CV content"), "Sample CV content")

    def test_credentials_required(self):
        with patch.dict(os.environ, {"ADZUNA_APP_ID": "", "ADZUNA_APP_KEY": ""}):
            with patch("main.requests.get") as request:
                with self.assertRaises(main.HTTPException) as cm:
                    main.search_adzuna("developer", 10)
                self.assertEqual(cm.exception.status_code, 503)
                request.assert_not_called()

    def test_http_route_with_fixture(self):
        result = {"results": [], "query_used": "python developer", "debug": "Test fixture"}
        with patch("main.match_real_logic", return_value=result):
            response = client.post("/match-real", json={"cv": "Python developer"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), result)

    def test_upload_route_with_fixture(self):
        result = {"results": [], "query_used": "python developer", "debug": "Test fixture"}
        with patch("main.match_real_logic", return_value=result) as match:
            response = client.post("/match-file", files={"file": ("sample.txt", b"Python developer", "text/plain")})
            self.assertEqual(response.status_code, 200)
            match.assert_called_once_with("Python developer")

    def test_matching_and_seniority(self):
        # A deterministic fake embedding model and synthetic listings: no network.
        model = Mock()
        model.encode.side_effect = lambda texts: np.array([[1.0, 0.0] for _ in texts])
        listings = [
            {"title": "Graduate Engineer", "description": "Python APIs", "company": {"display_name": "Example"}, "location": {"display_name": "UK"}, "redirect_url": "https://example.com"},
            {"title": "Senior Engineer", "description": "Python APIs", "company": {"display_name": "Example"}, "location": {"display_name": "UK"}, "redirect_url": "https://example.com"},
        ]
        with patch("main.infer_query_from_cv", return_value="python engineer"), patch("main.search_adzuna", return_value=listings), patch("main.get_model", return_value=model):
            result = main.match_real_logic("Graduate software engineer with Python experience")
        self.assertEqual(result["query_used"], "python engineer")
        self.assertEqual([row["title"] for row in result["results"]], ["Graduate Engineer", "Senior Engineer"])
        self.assertAlmostEqual(result["results"][0]["score"], 1.0)
        self.assertAlmostEqual(result["results"][1]["score"], 0.4)
        self.assertTrue(result["results"][0]["top_chunks"])

    def test_empty_input(self):
        response = client.post("/match-real", json={"cv": " "})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
