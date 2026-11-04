"""Dependency-free aiming and firing logic; OS input is supplied by the runner."""
import math
import time


def fist_state(points):
    """True for a fist, False for open, "transition" while bending, None if lost.

    Distances to the wrist work when the hand rotates in the image. The thumb
    is deliberately ignored so it does not need to be tucked into the fist.
    """
    if not points or len(points) != 21 or any(not math.isfinite(v) for p in points for v in p):
        return None
    ratios = []
    for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
        base = math.dist(points[0], points[pip])
        if base < 0.02:
            return None
        ratios.append(math.dist(points[0], points[tip]) / base)
    if all(r < 0.95 for r in ratios):
        return True
    if all(r > 1.15 for r in ratios):
        return False
    return 'transition'


def select_hands(detections, aim_hand):
    """Use mirrored MediaPipe handedness, never detection order, for hand roles."""
    selected = {}
    for label, score, points in detections:
        if score >= 0.7 and label not in selected:
            selected[label] = points
        elif label in selected:
            # Ambiguous duplicate labels: do not guess and swap hand roles.
            selected[label] = None
    other = 'Left' if aim_hand == 'Right' else 'Right'
    return selected.get(aim_hand), selected.get(other)


class Controller:
    def __init__(self, output, bounds, smoothing=0.35, clock=time.monotonic, menu=False, two_hand=False):
        x, y, width, height = bounds
        if width < 2 or height < 2 or not 0 < smoothing <= 1:
            raise ValueError('Bounds must be at least 2x2 and smoothing in (0, 1].')
        self.output, self.bounds, self.smoothing, self.clock = output, bounds, smoothing, clock
        self.menu = menu
        self.two_hand = two_hand
        self.trigger_ready = False
        self.armed = False
        self.position = None
        self.pinched = False
        self.ready = False
        self.last_shot = -math.inf
        self.palm_since = None
        self.reloaded = False

    def arm(self):
        self.disarm()
        self.armed = True

    def disarm(self):
        self.trigger_ready = False
        self.armed = False
        self.position = None
        self.pinched = False
        self.ready = False
        self.palm_since = None
        self.reloaded = False

    def set_menu(self, menu, bounds):
        if bounds[2] < 2 or bounds[3] < 2:
            raise ValueError('Bounds must be at least 2x2.')
        enabled = self.armed
        self.disarm()
        self.menu, self.bounds = menu, bounds
        if enabled:
            self.arm()

    def wait_for_hand(self):
        # Forget gesture edges, but keep the user's enabled/paused choice.
        enabled = self.armed
        self.disarm()
        self.armed = enabled

    def update(self, points, trigger=None):
        """21 mirrored normalized MediaPipe coordinates, or None when tracking fails."""
        if not self.armed:
            return 'PAUSED'
        if points is None:
            self.wait_for_hand()
            return 'WAITING FOR HAND - return to resume aiming'
        if (not points or len(points) != 21 or
                any(not math.isfinite(v) for p in points for v in p)):
            self.disarm()
            return 'TRACKING LOST - press F8 to re-arm'
        scale = math.dist(points[0], points[9])
        if scale < 0.02:
            self.wait_for_hand()
            return 'HAND TOO SMALL - move closer to resume aiming'
        now = self.clock()
        # Palm anchor does not jump when the index finger bends to pinch.
        px, py = points[5]
        # Central 70% of the camera maps to the complete game rectangle.
        u, v = [min(1, max(0, (a - 0.15) / 0.7)) for a in (px, py)]
        x, y, w, h = self.bounds
        target = (x + u * (w - 1), y + v * (h - 1))
        if self.position is None:
            self.position = target
        else:
            self.position = tuple(a + self.smoothing * (b - a)
                                  for a, b in zip(self.position, target))
        self.output.moveTo(*map(round, self.position))
        pinch = math.dist(points[4], points[8]) / scale
        # Hysteresis avoids repeated shots from jitter. Require an open pinch
        # after arming; an already closed hand must never fire on startup.
        if self.two_hand and not self.menu:
            if trigger is False:
                self.trigger_ready = True
            elif trigger is None:
                self.trigger_ready = False
            elif trigger is True and self.trigger_ready and now - self.last_shot >= 0.25:
                self.output.click()
                self.last_shot = now
            if trigger is None:
                return 'AIMING - show other hand open, then close fist to fire'
            if not self.trigger_ready:
                return 'AIMING - open firing hand before shooting'
            if trigger == 'transition':
                return 'AIMING - close all four fingers to finish fist'
            return 'FIRING - open firing hand to stop' if trigger else 'AIMING - close other fist to fire'
        if pinch > 0.5:
            self.pinched = False
            self.ready = True
        elif pinch < 0.3 and not self.pinched:
            self.pinched = True
            if self.ready and now - self.last_shot >= 0.25:
                self.output.click()
                self.last_shot = now
            self.ready = False
        palm = all(points[tip][1] < points[joint][1] - 0.025
                   for tip, joint in ((8, 6), (12, 10), (16, 14), (20, 18))) and pinch > 0.5
        if palm and not self.menu:
            if self.palm_since is None:
                self.palm_since = now
            if not self.reloaded and now - self.palm_since >= 0.6:
                self.output.press('r')
                self.reloaded = True
        else:
            self.palm_since = None
            self.reloaded = False
        return ('MENU - move hand to point; pinch to click' if self.menu else
                'LIVE - pinch to shoot; open palm to reload')
