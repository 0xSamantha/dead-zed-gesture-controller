"""Desktop output with a brief button press for games that poll mouse state."""
import time


class MouseOutput:
    def __init__(self, backend, hold=0.06, sleep=time.sleep):
        if not 0.02 <= hold <= 0.2:
            raise ValueError('Click hold must be between 0.02 and 0.2 seconds.')
        self.backend, self.hold, self.sleep = backend, hold, sleep
        self.clicks_sent = 0

    def moveTo(self, x, y):
        self.backend.moveTo(x, y)

    def press(self, key):
        self.backend.press(key)

    def click(self):
        try:
            self.backend.mouseDown(button='left')
            self.sleep(self.hold)
        finally:
            # Release even if sleep is interrupted or the mouse reaches a
            # failsafe corner during the press. Restore the failsafe at once.
            failsafe = self.backend.FAILSAFE
            try:
                self.backend.FAILSAFE = False
                self.backend.mouseUp(button='left')
            finally:
                self.backend.FAILSAFE = failsafe
        self.clicks_sent += 1
