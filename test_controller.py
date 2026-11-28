import unittest
from controller import Controller, fist_state, select_hands


class Output:
    def __init__(self):
        self.moves, self.shots, self.keys = [], 0, []
    def moveTo(self, x, y):
        self.moves.append((x, y))
    def click(self):
        self.shots += 1
    def press(self, key):
        self.keys.append(key)


def hand(pinched=False, palm=False):
    points = [(0.5, 0.6)] * 21
    points[0], points[9], points[5] = (0.5, 0.8), (0.5, 0.5), (0.5, 0.5)
    points[8] = (0.5, 0.3)
    points[4] = (0.51, 0.3) if pinched else (0.8, 0.3)
    for tip, joint in ((8, 6), (12, 10), (16, 14), (20, 18)):
        points[joint] = (0.5, 0.5)
        points[tip] = (0.5, 0.3 if palm or tip == 8 else 0.7)
    return points


class Tests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.output = Output()
        self.c = Controller(self.output, (100, 200, 800, 600), clock=lambda: self.now)

    def test_paused_emits_nothing(self):
        self.c.update(hand(True))
        self.assertEqual(self.output.moves, [])
        self.assertEqual(self.output.shots, 0)

    def test_pinch_requires_release_after_arm_and_clicks_once(self):
        self.c.arm()
        self.c.update(hand(True))
        self.assertEqual(self.output.shots, 0)
        self.c.update(hand())
        self.c.update(hand(True))
        self.now = 1
        self.c.update(hand(True))
        self.assertEqual(self.output.shots, 1)
        self.c.update(hand())
        self.c.update(hand(True))
        self.assertEqual(self.output.shots, 2)

    def test_tracking_loss_waits_and_resumes_without_click(self):
        self.c.arm()
        self.c.update(hand())
        self.c.update(None)
        self.c.update(hand(True))
        self.assertTrue(self.c.armed)
        self.assertEqual(self.output.shots, 0)

    def test_reload_dwell_and_reset(self):
        self.c.arm()
        self.c.update(hand(palm=True))
        self.now = 0.7
        self.c.update(hand(palm=True))
        self.now = 2
        self.c.update(hand(palm=True))
        self.assertEqual(self.output.keys, ['r'])
        self.c.update(hand())
        self.c.update(hand(palm=True))
        self.now = 3
        self.c.update(hand(palm=True))
        self.assertEqual(self.output.keys, ['r', 'r'])

    def test_bounds_and_smoothing(self):
        self.c.arm()
        points = hand()
        points[5] = (-1, 2)
        self.c.update(points)
        self.assertEqual(self.output.moves[-1], (100, 799))
        points[5] = (2, -1)
        self.c.update(points)
        x, y = self.output.moves[-1]
        self.assertTrue(100 < x < 899)
        self.assertTrue(200 < y < 799)

    def test_desktop_bounds_click_and_reload_in_one_mode(self):
        c = Controller(self.output, (0, 0, 1440, 900), clock=lambda: self.now)
        c.arm()
        c.update(hand(palm=True))
        self.now = 1
        status = c.update(hand(palm=True))
        self.assertIn('LIVE', status)
        self.assertEqual(self.output.keys, ['r'])
        c.update(hand())
        c.update(hand(True))
        self.assertEqual(self.output.shots, 1)

    def test_fist_repeat_option_fires_while_held(self):
        c = Controller(self.output, (100, 200, 800, 600),
                       clock=lambda: self.now, two_hand=True, repeat=True)
        c.arm()
        c.update(hand(), True)  # Startup closed hand must not shoot.
        self.assertEqual(self.output.shots, 0)
        c.update(hand(), False)
        c.update(hand(), True)
        self.now = 0.1
        c.update(hand(), True)
        self.assertEqual(self.output.shots, 1)
        self.now = 0.3
        c.update(hand(), True)
        self.assertEqual(self.output.shots, 2)
        self.now = 0.6
        c.update(hand(), False)
        self.assertEqual(self.output.shots, 2)
        self.assertEqual(self.output.keys, [])
        self.assertTrue(all(p == self.output.moves[0] for p in self.output.moves))

    def test_held_fist_fires_once_by_default(self):
        c = Controller(self.output, (100, 200, 800, 600),
                       clock=lambda: self.now, two_hand=True)
        c.arm()
        c.update(hand(), False)
        c.update(hand(), True)       # The fist that clicks Start in a menu.
        self.assertEqual(self.output.shots, 1)
        self.now = 0.5
        c.update(hand(), True)       # Still closed while the game loads.
        self.assertEqual(self.output.shots, 1)
        self.now = 1
        c.update(hand(), True)
        self.assertEqual(self.output.shots, 1)
        c.update(hand(), False)      # Open the fist...
        c.update(hand(), True)       # ...then close it to shoot deliberately.
        self.assertEqual(self.output.shots, 2)

    def test_two_hand_loss_requires_open_hand_before_resuming(self):
        c = Controller(self.output, (0, 0, 800, 600),
                       clock=lambda: self.now, two_hand=True)
        c.arm()
        c.update(hand(), False)
        c.update(hand(), True)
        c.update(hand(), None)
        self.now = 1
        c.update(hand(), True)
        self.assertEqual(self.output.shots, 1)
        c.update(hand(), False)
        c.update(hand(), True)
        self.assertEqual(self.output.shots, 2)
        c.update(None, True)
        self.assertTrue(c.armed)
        self.now = 2
        c.update(hand(), True)
        self.assertEqual(self.output.shots, 2)

    def test_fist_geometry_and_unknown(self):
        points = hand(palm=True)
        self.assertIs(fist_state(points), False)
        for tip in (8, 12, 16, 20):
            points[tip] = (0.5, 0.7)
        self.assertIs(fist_state(points), True)
        self.assertIsNone(fist_state(None))
        points[8] = (0.5, 0.3)
        self.assertEqual(fist_state(points), 'transition')

    def test_gradual_fist_closure_does_not_erase_open_hand(self):
        c = Controller(self.output, (0, 0, 800, 600),
                       clock=lambda: self.now, two_hand=True)
        c.arm()
        firing = hand(palm=True)
        c.update(hand(), fist_state(firing))
        for tip in (8, 12, 16, 20):
            firing[tip] = (0.5, 0.5)
        self.assertEqual(fist_state(firing), 'transition')
        c.update(hand(), fist_state(firing))
        self.assertEqual(self.output.shots, 0)
        for tip in (8, 12, 16, 20):
            firing[tip] = (0.5, 0.7)
        c.update(hand(), fist_state(firing))
        self.assertEqual(self.output.shots, 1)
        self.now = 1
        c.update(hand(), 'transition')
        self.assertEqual(self.output.shots, 1)  # Opening stops immediately.
        c.update(hand(), False)
        self.assertEqual(self.output.shots, 1)

    def test_transition_cannot_bypass_startup_open_hand(self):
        c = Controller(self.output, (0, 0, 800, 600),
                       clock=lambda: self.now, two_hand=True)
        c.arm()
        c.update(hand(), 'transition')
        c.update(hand(), True)
        self.assertEqual(self.output.shots, 0)

    def test_hand_roles_do_not_follow_detection_order(self):
        left, right = hand(True), hand()
        for detections in ([('Left', 0.9, left), ('Right', 0.9, right)],
                           [('Right', 0.9, right), ('Left', 0.9, left)]):
            aim, firing = select_hands(detections, 'Right')
            self.assertIs(aim, right)
            self.assertIs(firing, left)
        aim, firing = select_hands([('Left', 0.9, left)], 'Right')
        self.assertIsNone(aim)
        self.assertIs(firing, left)
        aim, _ = select_hands([('Right', 0.5, right)], 'Right')
        self.assertIsNone(aim)

    def test_two_hand_fist_fires_and_pinch_never_clicks(self):
        c = Controller(self.output, (0, 0, 1440, 900),
                       clock=lambda: self.now, two_hand=True)
        c.arm()
        c.update(hand(True), False)  # Aiming-hand pinch is not a click.
        self.assertEqual(self.output.shots, 0)
        c.update(hand(), False)
        c.update(hand(), True)
        self.assertEqual(self.output.shots, 1)

    def test_invalid_bounds_and_smoothing_rejected(self):
        with self.assertRaises(ValueError):
            Controller(self.output, (0, 0, 1, 600))
        with self.assertRaises(ValueError):
            Controller(self.output, (0, 0, 800, 600), smoothing=0)

    def test_tracking_loss_does_not_emit_escape_or_pointer_events(self):
        self.c.arm()
        self.c.update(hand())
        count = len(self.output.moves)
        for _ in range(20):
            self.c.update(None)
        self.assertEqual(len(self.output.moves), count)
        self.assertEqual(self.output.keys, [])
        self.assertEqual(self.output.shots, 0)
        self.c.update(hand())
        self.assertEqual(len(self.output.moves), count + 1)
        self.c.disarm()
        self.c.update(hand())
        self.assertEqual(len(self.output.moves), count + 1)

    def test_invalid_landmarks_disarm(self):
        self.c.arm()
        points = hand()
        points[8] = (float('nan'), 0)
        self.c.update(points)
        self.assertFalse(self.c.armed)
        self.assertEqual(self.output.moves, [])


if __name__ == '__main__':
    unittest.main()
