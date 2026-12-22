from html import unescape
import unittest
from urllib.parse import quote
from server import app, categories, issues, departments, steps, predict, bundle


class Website(unittest.TestCase):
    def setUp(self):
        self.web = app.test_client()

    def ask(self, text, previous=""):
        return self.web.post("/analyze", json=dict(text=text, previous=previous))

    def test_catalog(self):
        for cat in categories:
            catalog = self.web.get("/services/" + cat).get_data(as_text=True)
            for key, row in issues.items():
                if row["uiCategory"] != cat:
                    continue
                url = "/solution?issue=" + quote(key)
                self.assertIn(url, catalog)
                html = self.web.get(url).get_data(as_text=True)
                for value in [
                    "Your selection",
                    row["label"],
                    departments[key],
                    *steps[key],
                ]:
                    self.assertIn(value, unescape(html))
                self.assertNotIn("Model prediction", html)

    def test_prediction(self):
        for text, key in [
            ("I lost my card", "lost_or_stolen_card"),
            ("ضاعت بطاقتي", "lost_or_stolen_card"),
            ("الكارت مش شغال", "card_not_working"),
            ("التحويل معلق", "pending_transfer"),
            ("ماكينة الصراف بلعت الكارت", "card_swallowed"),
            ("Activate my card", "activate_my_card"),
        ]:
            result = self.ask(text).json
            self.assertEqual(result["label"], issues[key]["label"])
            page = self.web.get(result["url"]).get_data(as_text=True)
            self.assertIn("Model prediction", page)
            self.assertIn(departments[key], unescape(page))

    def test_confidence(self):
        self.assertEqual(bundle["confidence_threshold"], 0.35)
        self.assertIsNone(predict("it did not work"))
        for text in ["it did not work", "explain photosynthesis", "مشكلة غريبة"]:
            self.assertTrue(self.ask(text).json["clarify"])
        self.assertEqual(
            self.ask("ضاع", "الكارت").json["label"],
            issues["lost_or_stolen_card"]["label"],
        )

    def test_validation(self):
        for invalid in [
            None,
            "",
            "!!!",
            "ab" * 501,
            "PIN is 1234",
            "OTP ١٢٣٤",
            "card 1234 5678",
            "test@example.org",
        ]:
            self.assertEqual(self.ask(invalid).status_code, 400)
        self.assertEqual(self.web.get("/solution?result=forged").status_code, 302)
        self.assertEqual(self.web.get("/services/bogus").status_code, 404)


if __name__ == "__main__":
    unittest.main()
