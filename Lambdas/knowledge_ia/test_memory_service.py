
import unittest
from unittest.mock import Mock

from service.memory_service import obtener_memoria


class TestObtenerMemoria(unittest.TestCase):

    def setUp(self):
        self.memory = {
            "user_id": "user-123",
            "lead_id": "456",
            "lead_sent": True,
            "history": [],
            "conversation_owner": "bot"
        }

        self.table = Mock()
        self.table.get_item.return_value = {
            "Item": self.memory.copy()
        }

    def test_crm_disabled_preserves_lead_reference(self):
        business_config = {
            "crm": {
                "enabled": False
            }
        }

        memory = obtener_memoria(
            self.table,
            "user-123",
            business_config
        )

        self.assertEqual(memory["lead_id"], "456")
        self.assertTrue(memory["lead_sent"])

    def test_crm_enabled_preserves_lead_reference(self):
        business_config = {
            "crm": {
                "enabled": True
            }
        }

        memory = obtener_memoria(
            self.table,
            "user-123",
            business_config
        )

        self.assertEqual(memory["lead_id"], "456")
        self.assertTrue(memory["lead_sent"])

    def test_memory_without_lead_reference_remains_valid(self):
        self.table.get_item.return_value = {
            "Item": {
                "user_id": "user-123",
                "history": []
            }
        }

        memory = obtener_memoria(
            self.table,
            "user-123",
            {"crm": {"enabled": False}}
        )

        self.assertNotIn("lead_id", memory)
        self.assertNotIn("lead_sent", memory)


if __name__ == "__main__":
    unittest.main()
