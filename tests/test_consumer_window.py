import unittest

from ui.consumer_window import parse_decimal_input


class ConsumerWindowTests(unittest.TestCase):
    def test_parse_decimal_input_accepts_dot_and_comma(self):
        self.assertEqual(parse_decimal_input("12.5"), 12.5)
        self.assertEqual(parse_decimal_input("12,5"), 12.5)
        self.assertIsNone(parse_decimal_input(""))
        self.assertIsNone(parse_decimal_input("abc"))


if __name__ == "__main__":
    unittest.main()
