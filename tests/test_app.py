import unittest

from app import handler
from scripts.verify import verify


class GreetingTests(unittest.TestCase):
    def test_default(self):
        self.assertEqual(handler({}, None)["message"], "Hello, World!")

    def test_spaces_and_unicode(self):
        self.assertEqual(handler({"name": "  Zoë "}, None)["message"], "Hello, Zoë!")

    def test_invalid_input(self):
        for event in [None, [], {"name": 2}, {"name": " "}]:
            with self.subTest(event=event):
                self.assertIn("error", handler(event, None))


class DeploymentTests(unittest.TestCase):
    response = {"message": "Hello, CI!", "revision": "abc"}

    def test_correct_release(self):
        verify({"StatusCode": 200}, self.response, "abc")

    def test_stale_release(self):
        with self.assertRaises(ValueError):
            verify({"StatusCode": 200}, self.response, "def")

    def test_function_error_with_success_status(self):
        with self.assertRaises(ValueError):
            verify({"StatusCode": 200, "FunctionError": "Unhandled"}, self.response, "abc")
