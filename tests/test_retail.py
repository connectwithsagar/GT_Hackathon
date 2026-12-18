import io
import json
import tempfile
import unittest
from pathlib import Path
from src.app_logic import load_catalog, recommend
from src.app import application

CATALOG = load_catalog()


class RankingTests(unittest.TestCase):
    def test_budget_city_category_are_strict(self):
        result = recommend({"city": "Pune", "category": "Drinks", "budget": 120}, CATALOG)
        self.assertTrue(result["items"])
        self.assertTrue(all(x["price"] <= 120 and x["category"] == "Drinks" and "Pune" in x["cities"] for x in result["items"]))

    def test_hot_weather_and_serving_preference_reorder(self):
        result = recommend({"query": "tea", "category": "Drinks", "scenario": "hot", "preference": "cold"}, CATALOG)
        self.assertEqual(result["items"][0]["id"], "P01")
        self.assertEqual(sum(f["points"] for f in result["items"][0]["factors"]), result["items"][0]["score"])

    def test_cold_weather(self):
        rows = recommend({"scenario": "cold", "category": "Drinks", "city": "Delhi"}, CATALOG)["items"]
        self.assertEqual(rows[0]["temperature"], "hot")

    def test_favorites_opt_in_and_scope(self):
        first = recommend({"favorites": ["P04"]}, CATALOG)["items"]
        second = recommend({}, CATALOG)["items"]
        self.assertEqual(first[0]["id"], "P04")
        self.assertTrue(all(x["score"] == 0 for x in second))

    def test_negation_not_inferred(self):
        result = recommend({"query": "no coffee"}, CATALOG)
        self.assertIn("ignored", result["query_notice"])
        self.assertTrue(all(i["score"] == 0 for i in result["items"]))

    def test_empty_result(self):
        self.assertEqual(recommend({"budget": 1}, CATALOG)["items"], [])

    def test_whole_word_intent(self):
        self.assertTrue(all(i["score"] == 0 for i in recommend({"query":"coffeebean"},CATALOG)["items"]))

    def test_invalid_requests(self):
        for item in [{"city":"Unknown"},{"budget":True},{"budget":-1},{"favorites":["P99"]},
                     {"query":"x"*301},{"name":"Alice"},{"query":[]},{"category":{}}]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                recommend(item, CATALOG)

    def test_duplicate_catalog_ids_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"bad.json"
            p.write_text(json.dumps([CATALOG[0],CATALOG[0]]))
            with self.assertRaises(ValueError):
                load_catalog(p)


class ApiTests(unittest.TestCase):
    def request(self, path, method="GET", data=None, content_type="application/json"):
        raw = b"" if data is None else json.dumps(data).encode()
        state = {}
        def start(status, headers):
            state["status"] = status
            state["headers"] = dict(headers)
        body = b"".join(application({"PATH_INFO":path,"REQUEST_METHOD":method,"CONTENT_TYPE":content_type,
                                   "CONTENT_LENGTH":str(len(raw)),"wsgi.input":io.BytesIO(raw)}, start))
        return state, body

    def test_recommend_and_health(self):
        state, body = self.request("/api/recommend","POST",{"query":"tea"})
        self.assertEqual(state["status"],"200 OK")
        self.assertGreater(json.loads(body)["eligible"],0)
        self.assertEqual(self.request("/health")[0]["status"],"200 OK")

    def test_static_and_legacy_data_inaccessible(self):
        self.assertEqual(self.request("/")[0]["status"],"200 OK")
        self.assertEqual(self.request("/data/customers.csv")[0]["status"],"404 Not Found")
        self.assertEqual(self.request("/../data/catalog.json")[0]["status"],"404 Not Found")

    def test_invalid_method_and_input(self):
        self.assertEqual(self.request("/api/recommend")[0]["status"],"405 Method Not Allowed")
        self.assertEqual(self.request("/api/recommend","POST",{"city":"Fake"})[0]["status"],"400 Bad Request")
        self.assertEqual(self.request("/api/recommend","POST",{}, "text/plain")[0]["status"],"415 Unsupported Media Type")

    def test_security_headers_and_no_user_state(self):
        state, _ = self.request("/api/catalog")
        self.assertIn("Content-Security-Policy",state["headers"])
        self.assertEqual(state["headers"]["Cache-Control"],"no-store")
        _, one = self.request("/api/recommend","POST",{"favorites":["P04"]})
        _, two = self.request("/api/recommend","POST",{})
        self.assertEqual(json.loads(one)["items"][0]["id"],"P04")
        self.assertTrue(all(i["score"]==0 for i in json.loads(two)["items"]))


if __name__ == "__main__":
    unittest.main()
