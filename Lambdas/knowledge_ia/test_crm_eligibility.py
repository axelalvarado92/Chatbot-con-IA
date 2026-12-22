
import unittest

from service.crm_eligibility_service import (
    evaluar_elegibilidad_crm
)


class TestCrmEligibility(unittest.TestCase):

    def setUp(self):
        self.crm_config = {
            "enabled": True,
            "eligibility": {
                "enabled": True,
                "by_channel": {
                    "web": {
                        "all_of": [],
                        "any_of": [
                            "phone_contact",
                            "email"
                        ]
                    }
                }
            }
        }

    def test_phone_contact_present(self):
        memory = {"phone_contact": "+5491122334455"}

        result = evaluar_elegibilidad_crm(
            memory, "web", self.crm_config
        )

        self.assertTrue(result["eligible"])

    def test_email_present(self):
        memory = {"email": "cliente@example.com"}

        result = evaluar_elegibilidad_crm(
            memory, "web", self.crm_config
        )

        self.assertTrue(result["eligible"])

    def test_no_contact_data(self):
        memory = {}

        result = evaluar_elegibilidad_crm(
            memory, "web", self.crm_config
        )

        self.assertFalse(result["eligible"])
        self.assertEqual(
            result["missing_requirements"][0]["type"],
            "any_of"
        )

    def test_all_of_missing(self):
        self.crm_config["eligibility"]["by_channel"]["web"] = {
            "all_of": ["name", "email"],
            "any_of": []
        }

        memory = {"name": "Juan"}

        result = evaluar_elegibilidad_crm(
            memory, "web", self.crm_config
        )

        self.assertFalse(result["eligible"])
        self.assertIn("email", result["missing_requirements"])

    def test_all_of_and_any_of(self):
        self.crm_config["eligibility"]["by_channel"]["web"] = {
            "all_of": ["name"],
            "any_of": ["phone_contact", "email"]
        }

        memory = {
            "name": "Juan",
            "email": "juan@example.com"
        }

        result = evaluar_elegibilidad_crm(
            memory, "web", self.crm_config
        )

        self.assertTrue(result["eligible"])

    def test_empty_and_whitespace_values(self):
        memory = {
            "phone_contact": "",
            "email": "   "
        }

        result = evaluar_elegibilidad_crm(
            memory, "web", self.crm_config
        )

        self.assertFalse(result["eligible"])

    def test_zero_is_valid(self):
        self.crm_config["eligibility"]["by_channel"]["web"] = {
            "all_of": ["quantity"],
            "any_of": []
        }

        memory = {"quantity": 0}

        result = evaluar_elegibilidad_crm(
            memory, "web", self.crm_config
        )

        self.assertTrue(result["eligible"])

    def test_channel_not_configured(self):
        memory = {}

        result = evaluar_elegibilidad_crm(
            memory, "whatsapp", self.crm_config
        )

        self.assertFalse(result["eligible"])
        self.assertIn(
            "channel_not_configured",
            result["missing_requirements"]
        )

    def test_crm_disabled(self):
        self.crm_config["enabled"] = False
        memory = {}

        result = evaluar_elegibilidad_crm(
            memory, "web", self.crm_config
        )

        self.assertIsNone(result)
        self.assertNotIn("crm_eligibility", memory)

    def test_eligibility_disabled(self):
        self.crm_config["eligibility"]["enabled"] = False
        memory = {}

        result = evaluar_elegibilidad_crm(
            memory, "web", self.crm_config
        )

        self.assertIsNone(result)
        self.assertNotIn("crm_eligibility", memory)

    def test_memory_updated(self):
        memory = {"phone_contact": "+5491122334455"}

        result = evaluar_elegibilidad_crm(
            memory, "web", self.crm_config
        )

        self.assertEqual(memory["crm_eligibility"], result)
        self.assertIn("evaluated_at", result)


if __name__ == "__main__":
    unittest.main()
