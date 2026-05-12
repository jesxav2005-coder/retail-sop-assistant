import unittest

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


class RetailSOPApiTests(unittest.TestCase):
    def test_home_endpoint(self):
        response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["message"],
            "Retail SOP Assistant Running Successfully",
        )

    def test_customer_cannot_access_stock_sop(self):
        response = client.get("/ask", params={"q": "stock", "role": "Customer"})
        payload = response.json()

        self.assertEqual(response.status_code, 200)
        self.assertIn("Access denied", payload["answer"])
        self.assertEqual(payload["citations"], [])

    def test_cashier_can_access_billing_with_citations(self):
        response = client.get("/ask", params={"q": "billing exception", "role": "Cashier"})
        payload = response.json()

        self.assertEqual(response.status_code, 200)
        self.assertIn("billing", payload["answer"].lower())
        self.assertTrue(payload["citations"])
        self.assertTrue(
            any("billing" in item["source"].lower() for item in payload["citations"])
        )

    def test_manager_can_access_stock_with_citations(self):
        response = client.get("/ask", params={"q": "stock process", "role": "Manager"})
        payload = response.json()

        self.assertEqual(response.status_code, 200)
        self.assertIn("stock", payload["answer"].lower())
        self.assertTrue(payload["citations"])
        self.assertTrue(
            any("stock" in item["source"].lower() for item in payload["citations"])
        )

    def test_feedback_saves_and_dashboard_returns_summary(self):
        feedback_payload = {
            "question": "How to handle barcode failure?",
            "answer": "Use manual product code entry.",
            "feedback_type": "BAD",
            "role": "Cashier",
            "issue": "Not enough detail",
            "suggestion": "Mention admin escalation.",
            "rating": 2,
            "citations": "billing_rules.txt v1",
        }

        save_response = client.post("/feedback", json=feedback_payload)
        dashboard_response = client.get("/feedback")
        dashboard = dashboard_response.json()

        self.assertEqual(save_response.status_code, 200)
        self.assertEqual(dashboard_response.status_code, 200)
        self.assertGreaterEqual(dashboard["summary"]["total"], 1)
        self.assertTrue(dashboard["feedback"])
        self.assertIn("review_status", dashboard["feedback"][0])


if __name__ == "__main__":
    unittest.main()
