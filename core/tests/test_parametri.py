"""Validarea parametrilor din URL (B34: `?inv=` invalid nu trebuie să dea 500)."""
import uuid

from django.test import SimpleTestCase

from core.services.parametri import uuid_valid


class UuidValidTest(SimpleTestCase):
    def test_uuid_valid_e_intors_canonic(self):
        valoare = uuid.uuid4()
        self.assertEqual(uuid_valid(str(valoare).upper()), str(valoare))
        self.assertEqual(uuid_valid(f"  {valoare}  "), str(valoare))

    def test_valori_invalide_devin_sir_gol(self):
        for valoare in (None, "", "abc", "nu-e-uuid", "1", "<script>", 123, ["x"]):
            with self.subTest(valoare=valoare):
                self.assertEqual(uuid_valid(valoare), "")
