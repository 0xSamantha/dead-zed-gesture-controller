import unittest
from mouse_output import MouseOutput


class Backend:
    FAILSAFE = True
    def __init__(self):
        self.events = []
    def mouseDown(self, **kwargs):
        self.events.append('down')
    def mouseUp(self, **kwargs):
        self.events.append('up')


class MouseTests(unittest.TestCase):
    def test_down_hold_up_and_count(self):
        b = Backend()
        output = MouseOutput(b, sleep=lambda duration: b.events.append(duration))
        output.click()
        self.assertEqual(b.events, ['down', 0.06, 'up'])
        self.assertEqual(output.clicks_sent, 1)
        self.assertTrue(b.FAILSAFE)

    def test_interrupt_releases_button_and_restores_failsafe(self):
        b = Backend()
        def interrupt(_):
            raise KeyboardInterrupt()
        output = MouseOutput(b, sleep=interrupt)
        with self.assertRaises(KeyboardInterrupt):
            output.click()
        self.assertEqual(b.events, ['down', 'up'])
        self.assertTrue(b.FAILSAFE)
        self.assertEqual(output.clicks_sent, 0)
