import unittest
from unittest.mock import patch, Mock

from service.bitrix_service import (
    construir_campos_bitrix,
    enviar_lead_bitrix
)


class TestConstruirCamposBitrix(unittest.TestCase):

    def setUp(self):
        self.crm_config = {
            "field_mapping": {
                "destination": "UF_DESTINATION",
                "origin": "UF_ORIGIN",
                "budget": "OPPORTUNITY"
            },
            "value_mapping": {
                "italia": "1347",
                "españa": "1367"
            },
            "origin": {
                "argentina": "263",
                "españa": "261"
            }
        }

    def test_email_present(self):
        memory = {"email": "cliente@example.com"}

        fields = construir_campos_bitrix(
            memory, self.crm_config
        )

        self.assertEqual(
            fields["EMAIL"],
            [{
                "VALUE": "cliente@example.com",
                "VALUE_TYPE": "WORK"
            }]
        )

    def test_phone_present(self):
        memory = {"phone_contact": "+5491122334455"}

        fields = construir_campos_bitrix(
            memory, self.crm_config
        )

        self.assertEqual(
            fields["PHONE"],
            [{
                "VALUE": "+5491122334455",
                "VALUE_TYPE": "WORK"
            }]
        )

    def test_email_and_phone_present(self):
        memory = {
            "email": "cliente@example.com",
            "phone_contact": "+5491122334455"
        }

        fields = construir_campos_bitrix(
            memory, self.crm_config
        )

        self.assertIn("EMAIL", fields)
        self.assertIn("PHONE", fields)

    def test_no_contact_data(self):
        fields = construir_campos_bitrix(
            {}, self.crm_config
        )

        self.assertNotIn("EMAIL", fields)
        self.assertNotIn("PHONE", fields)

    def test_destination_and_origin_mapping(self):
        memory = {
            "destination": "Italia",
            "origin": "Argentina",
            "budget": 1500
        }

        fields = construir_campos_bitrix(
            memory, self.crm_config
        )

        self.assertEqual(fields["UF_DESTINATION"], "1347")
        self.assertEqual(fields["UF_ORIGIN"], "263")
        self.assertEqual(fields["OPPORTUNITY"], 1500)

    
class TestEnviarLeadBitrix(unittest.TestCase):

    def setUp(self):
        self.memory = {
            "email": "cliente@example.com",
            "history": []
        }

        self.business_config = {
            "assistant_name": "Asistente",
            "company_name": "Empresa Demo",
            "crm": {
                "field_mapping": {},
                "value_mapping": {},
                "origin": {}
            }
        }

        self.ai_response = {
            "answer": "¿En qué podemos ayudarte?"
        }

    @patch("service.bitrix_service.requests.post")
    def test_create_lead_success(self, mock_post):
        mock_post.return_value = Mock(
            status_code=200,
            json=lambda: {"result": 123}
        )

        enviar_lead_bitrix(
            self.memory,
            "user-1",
            "Quiero información",
            self.ai_response,
            self.business_config,
            "https://bitrix.example.com/rest/1/token/"
        )

        self.assertEqual(self.memory["lead_id"], 123)
        self.assertTrue(self.memory["lead_sent"])
        self.assertEqual(mock_post.call_count, 2)

    @patch("service.bitrix_service.requests.post")
    def test_create_lead_error_does_not_mark_sent(self, mock_post):
        mock_post.return_value = Mock(
            status_code=200,
            json=lambda: {
                "error": "ERROR_ACCESS_DENIED",
                "error_description": "Access denied"
            }
        )

        enviar_lead_bitrix(
            self.memory,
            "user-1",
            "Quiero información",
            self.ai_response,
            self.business_config,
            "https://bitrix.example.com/rest/1/token/"
        )

        self.assertNotIn("lead_id", self.memory)
        self.assertFalse(self.memory.get("lead_sent", False))
        self.assertEqual(mock_post.call_count, 1)

    @patch("service.bitrix_service.requests.post")
    def test_update_lead_success(self, mock_post):
        self.memory["lead_id"] = 123

        mock_post.return_value = Mock(
            status_code=200,
            json=lambda: {"result": True}
        )

        enviar_lead_bitrix(
            self.memory,
            "user-1",
            "Nuevo mensaje",
            self.ai_response,
            self.business_config,
            "https://bitrix.example.com/rest/1/token/"
        )

        self.assertEqual(self.memory["lead_id"], 123)
        self.assertEqual(mock_post.call_count, 2)
    

    @patch("service.bitrix_service.requests.post")
    def test_timeline_failure_does_not_lose_created_lead(self, mock_post):
        create_response = Mock(
            status_code=200,
            json=lambda: {"result": 123}
        )
        timeline_response = Mock(
            status_code=200,
            json=lambda: {
                "error": "ERROR_ACCESS_DENIED"
            }
        )

        mock_post.side_effect = [
            create_response,
            timeline_response
        ]

        enviar_lead_bitrix(
            self.memory,
            "user-1",
            "Quiero información",
            self.ai_response,
            self.business_config,
            "https://bitrix.example.com/rest/1/token/"
        )

        self.assertEqual(self.memory["lead_id"], 123)
        self.assertTrue(self.memory["lead_sent"])

    @patch("service.bitrix_service.requests.post")
    def test_http_error_does_not_mark_lead_as_sent(self, mock_post):
        response = Mock()
        response.raise_for_status.side_effect = Exception("HTTP 500")
        mock_post.return_value = response

        enviar_lead_bitrix(
            self.memory,
            "user-1",
            "Quiero información",
            self.ai_response,
            self.business_config,
            "https://bitrix.example.com/rest/1/token/"
        )

        self.assertNotIn("lead_id", self.memory)
        self.assertFalse(self.memory.get("lead_sent", False))

    @patch("service.bitrix_service.requests.post")
    def test_update_failure_preserves_existing_lead_id(self, mock_post):
        self.memory["lead_id"] = 123

        response = Mock()
        response.raise_for_status.side_effect = Exception("HTTP 500")
        mock_post.return_value = response

        enviar_lead_bitrix(
            self.memory,
            "user-1",
            "Nuevo mensaje",
            self.ai_response,
            self.business_config,
            "https://bitrix.example.com/rest/1/token/"
        )

        self.assertEqual(self.memory["lead_id"], 123)
    

    @patch("service.bitrix_service.requests.post")
    def test_invalid_json_does_not_create_lead(self, mock_post):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = None
        mock_post.return_value = response

        enviar_lead_bitrix(
            self.memory,
            "user-1",
            "Quiero información",
            self.ai_response,
            self.business_config,
            "https://bitrix.example.com/rest/1/token/"
        )

        self.assertNotIn("lead_id", self.memory)
        self.assertFalse(self.memory.get("lead_sent", False))

    @patch("service.bitrix_service.requests.post")
    def test_timeline_http_error_preserves_created_lead(self, mock_post):
        create_response = Mock(
            status_code=200,
            json=lambda: {"result": 123}
        )

        timeline_response = Mock()
        timeline_response.raise_for_status.side_effect = Exception("HTTP 500")

        mock_post.side_effect = [
            create_response,
            timeline_response
        ]

        enviar_lead_bitrix(
            self.memory,
            "user-1",
            "Quiero información",
            self.ai_response,
            self.business_config,
            "https://bitrix.example.com/rest/1/token/"
        )

        self.assertEqual(self.memory["lead_id"], 123)
        self.assertTrue(self.memory["lead_sent"])



if __name__ == "__main__":
    unittest.main()
