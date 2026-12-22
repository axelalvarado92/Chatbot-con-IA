
import sys
import unittest
from pathlib import Path

PROJECT_PATH = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_PATH))

from service.memory_update_service import _actualizar_senales


BUSINESS_CONFIG = {
    "signal_tracking": {
        "enabled": True
    },
    "lead_scoring": {
        "enabled": False,
        "signals": {
            "purchase_intent_detected": {
                "detection": {"enabled": True},
                "persistence": {
                    "enabled": True,
                    "allow_reset": True
                }
            },
            "disabled_detection": {
                "detection": {"enabled": False},
                "persistence": {
                    "enabled": True,
                    "allow_reset": True
                }
            },
            "disabled_persistence": {
                "detection": {"enabled": True},
                "persistence": {
                    "enabled": False,
                    "allow_reset": True
                }
            },
            "reset_not_allowed": {
                "detection": {"enabled": True},
                "persistence": {
                    "enabled": True,
                    "allow_reset": False
                }
            }
        }
    }
}


class TestSignalTracking(unittest.TestCase):

    def update(self, memory, ai_response, config=None):
        return _actualizar_senales(
            memory=memory,
            ai_response=ai_response,
            business_config=config or BUSINESS_CONFIG
        )

    def test_save_true(self):
        memory = {"signals": {}}

        result = self.update(
            memory,
            {"detected_signals": {"purchase_intent_detected": True}}
        )

        self.assertIs(result["signals"]["purchase_intent_detected"], True)

    def test_update_true_to_false(self):
        memory = {
            "signals": {"purchase_intent_detected": True}
        }

        result = self.update(
            memory,
            {"detected_signals": {"purchase_intent_detected": False}}
        )

        self.assertIs(result["signals"]["purchase_intent_detected"], False)

    def test_null_preserves_previous_value(self):
        memory = {
            "signals": {"purchase_intent_detected": True}
        }

        result = self.update(
            memory,
            {"detected_signals": {"purchase_intent_detected": None}}
        )

        self.assertIs(result["signals"]["purchase_intent_detected"], True)

    def test_omitted_signal_preserves_previous_value(self):
        memory = {
            "signals": {"purchase_intent_detected": True}
        }

        result = self.update(memory, {"detected_signals": {}})

        self.assertIs(result["signals"]["purchase_intent_detected"], True)

    def test_reset_signal(self):
        memory = {
            "signals": {"purchase_intent_detected": True}
        }

        result = self.update(
            memory,
            {"reset_signals": ["purchase_intent_detected"]}
        )

        self.assertIsNone(result["signals"]["purchase_intent_detected"])

    def test_unknown_signal_is_rejected(self):
        memory = {"signals": {}}

        with self.assertRaises(ValueError):
            self.update(
                memory,
                {"detected_signals": {"unknown_signal": True}}
            )

        self.assertEqual(memory["signals"], {})

    def test_disabled_detection_is_rejected(self):
        with self.assertRaises(ValueError):
            self.update(
                {"signals": {}},
                {"detected_signals": {"disabled_detection": True}}
            )

    def test_disabled_persistence_is_rejected(self):
        with self.assertRaises(ValueError):
            self.update(
                {"signals": {}},
                {"detected_signals": {"disabled_persistence": True}}
            )

    def test_invalid_signal_value_is_rejected(self):
        memory = {"signals": {}}

        with self.assertRaises(ValueError):
            self.update(
                memory,
                {"detected_signals": {"purchase_intent_detected": "true"}}
            )

        self.assertEqual(memory["signals"], {})

    def test_numeric_signal_value_is_rejected(self):
        with self.assertRaises(ValueError):
            self.update(
                {"signals": {}},
                {"detected_signals": {"purchase_intent_detected": 1}}
            )

    def test_invalid_detected_signals_structure(self):
        with self.assertRaises(ValueError):
            self.update(
                {"signals": {}},
                {"detected_signals": ["purchase_intent_detected"]}
            )

    def test_invalid_reset_signals_structure(self):
        with self.assertRaises(ValueError):
            self.update(
                {"signals": {}},
                {"reset_signals": "purchase_intent_detected"}
            )

    def test_reset_requires_permission(self):
        with self.assertRaises(ValueError):
            self.update(
                {"signals": {}},
                {"reset_signals": ["reset_not_allowed"]}
            )

    def test_reset_unknown_signal_is_rejected(self):
        with self.assertRaises(ValueError):
            self.update(
                {"signals": {}},
                {"reset_signals": ["unknown_signal"]}
            )

    def test_same_signal_cannot_be_updated_and_reset(self):
        memory = {
            "signals": {"purchase_intent_detected": False}
        }

        with self.assertRaises(ValueError):
            self.update(
                memory,
                {
                    "detected_signals": {
                        "purchase_intent_detected": True
                    },
                    "reset_signals": ["purchase_intent_detected"]
                }
            )

        self.assertIs(memory["signals"]["purchase_intent_detected"], False)

    def test_invalid_response_does_not_partially_update_memory(self):
        memory = {
            "signals": {"purchase_intent_detected": False}
        }

        with self.assertRaises(ValueError):
            self.update(
                memory,
                {
                    "detected_signals": {
                        "purchase_intent_detected": True,
                        "unknown_signal": True
                    }
                }
            )

        self.assertIs(memory["signals"]["purchase_intent_detected"], False)

    def test_invalid_memory_signals_structure(self):
        with self.assertRaises(ValueError):
            self.update(
                {"signals": []},
                {"detected_signals": {"purchase_intent_detected": True}}
            )

    def test_signal_tracking_disabled(self):
        config = {
            "signal_tracking": {"enabled": False},
            "lead_scoring": {
                "enabled": False,
                "signals": BUSINESS_CONFIG["lead_scoring"]["signals"]
            }
        }

        memory = {
            "signals": {"purchase_intent_detected": False}
        }

        result = self.update(
            memory,
            {"detected_signals": {"purchase_intent_detected": True}},
            config
        )

        self.assertIs(result["signals"]["purchase_intent_detected"], False)

    def test_scoring_disabled_does_not_disable_signal_tracking(self):
        memory = {"signals": {}}

        result = self.update(
            memory,
            {"detected_signals": {"purchase_intent_detected": True}}
        )

        self.assertIs(result["signals"]["purchase_intent_detected"], True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
