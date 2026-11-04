"""Preview and external-game runner for the supplied hand-gesture project."""
import argparse
import queue
import time
from controller import Controller, fist_state, select_hands
from diagnostics import mouse_access
from mouse_output import MouseOutput


def args_parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=('preview', 'external-game'), default='preview')
    p.add_argument('--diagnose', action='store_true', help='report input permissions without opening the camera')
    p.add_argument('--device', type=int, default=3,
                   help='camera device index (default: 3, your FaceTime HD camera)')
    p.add_argument('--bounds', nargs=4, type=int, metavar=('X', 'Y', 'WIDTH', 'HEIGHT'),
                   help='Game rectangle in desktop logical coordinates; defaults to full primary display')
    p.add_argument('--shooting', choices=('pinch', 'two-hand'), default='two-hand',
                   help='other hand as a fist trigger (default), or pinch with aiming hand')
    p.add_argument('--aim-hand', choices=('right', 'left'), default='right',
                   help='aiming hand in two-hand mode (default: right)')
    p.add_argument('--click-hold', type=float, default=0.06,
                   help='mouse button press duration, 0.02 to 0.2 seconds (default: 0.06)')
    p.add_argument('--smoothing', type=float, default=0.35)
    return p


class Preview:
    def moveTo(self, x, y):
        pass

    def click(self):
        print('Preview: FIRE', flush=True)

    def press(self, key):
        print('Preview: RELOAD', flush=True)


def main():
    args = args_parser().parse_args()
    if args.diagnose:
        from diagnostics import report
        report()
        return
    if not 0.02 <= args.click_hold <= 0.2:
        raise SystemExit('--click-hold must be between 0.02 and 0.2 seconds')
    if not 0 < args.smoothing <= 1:
        raise SystemExit('--smoothing must be greater than 0 and at most 1')
    if args.bounds and (min(args.bounds[:2]) < 0 or min(args.bounds[2:]) < 2):
        raise SystemExit('--bounds needs nonnegative X/Y and width/height >= 2')
    try:
        import cv2 as cv
        import mediapipe as mp
    except ImportError as exc:
        raise SystemExit(f'Missing camera dependency: {exc}. Run ./setup.sh first.')
    if not hasattr(mp, 'solutions'):
        raise SystemExit('This runner needs MediaPipe 0.10.21. Run ./setup.sh.')
    events = queue.Queue()
    listener = None
    output = Preview()
    bounds = args.bounds or (0, 0, 1000, 700)
    if args.mode == 'external-game':
        try:
            import pyautogui
            from pynput import keyboard
        except ImportError as exc:
            raise SystemExit(f'Missing input dependency: {exc}. Run ./setup.sh first.')
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0
        output = MouseOutput(pyautogui, args.click_hold)
        screen = pyautogui.size()
        bounds = args.bounds or (0, 0, screen.width, screen.height)
        if bounds[0] + bounds[2] > screen.width or bounds[1] + bounds[3] > screen.height:
            raise SystemExit('--bounds must fit the primary display in logical coordinates.')
        def on_press(key):
            if key == keyboard.Key.f7:
                events.put('menu')
            elif key == keyboard.Key.f8:
                events.put('arm')
            elif key in (keyboard.Key.f9, keyboard.Key.esc):
                events.put('pause')
        listener = keyboard.Listener(on_press=on_press)
        listener.start()
    desktop_bounds = (0, 0, screen.width, screen.height) if args.mode == 'external-game' else bounds
    menu = False
    control = Controller(output, bounds, args.smoothing, two_hand=args.shooting == 'two-hand')
    cap = cv.VideoCapture(args.device)
    pending = None
    allowed = True
    permission_check = 0
    last_status = None
    tracking_note = None
    try:
        if not cap.isOpened():
            raise RuntimeError('Camera unavailable. Check Camera permission and --device (default 3).')
        with mp.solutions.hands.Hands(max_num_hands=2 if args.shooting == 'two-hand' else 1, min_detection_confidence=0.7,
                                      min_tracking_confidence=0.7) as hands:
            print(f'Started {args.mode}, shooting={args.shooting}, on camera {args.device}. Camera stays on this Mac.', flush=True)
            print('Click camera window: A = enable in 3 seconds, M = menu/game, P/Esc = pause, Q = quit.', flush=True)
            if args.mode == 'preview':
                print('PREVIEW ONLY: no real pointer movement. Use ./run.sh --mode external-game to control menus/game.', flush=True)
            else:
                print('Global shortcuts: F7 = menu/game, F8 = enable, F9/Esc = pause. Mac may need Fn.', flush=True)
            if args.shooting == 'two-hand':
                print(f'{args.aim_hand.upper()} hand aims. Other hand: open first, then close fist to fire; open to stop. R reloads. Menu mode uses aiming-hand pinch.', flush=True)
            status = 'PAUSED'
            while True:
                while not events.empty():
                    event = events.get_nowait()
                    if event == 'menu':
                        menu = not menu
                        control.set_menu(menu, desktop_bounds if menu else bounds)
                        tracking_note = None
                        state = 'enabled' if control.armed else 'paused'
                        print(f'{"MENU" if menu else "GAME"} mode selected; {state}.', flush=True)
                    else:
                        control.disarm()
                        pending = time.monotonic() + 3 if event == 'arm' else None
                    if event == 'arm':
                        tracking_note = None
                        print('Enabling in 3 seconds. Show your hand and select the game window.', flush=True)
                    elif event == 'pause':
                        print('Paused.', flush=True)
                ok, frame = cap.read()
                if not ok:
                    raise RuntimeError('Camera stopped. Controller paused.')
                frame = cv.flip(frame, 1)
                result = hands.process(cv.cvtColor(frame, cv.COLOR_BGR2RGB))
                points = None
                trigger = None
                detections = []
                if result.multi_hand_landmarks:
                    for hand, handedness in zip(result.multi_hand_landmarks, result.multi_handedness):
                        label = handedness.classification[0]
                        landmarks = [(p.x, p.y) for p in hand.landmark]
                        detections.append((label.label, label.score, landmarks))
                        mp.solutions.drawing_utils.draw_landmarks(frame, hand, mp.solutions.hands.HAND_CONNECTIONS)
                    if args.shooting == 'two-hand':
                        points, firing_points = select_hands(detections, args.aim_hand.title())
                        trigger = fist_state(firing_points)
                    else:
                        points = detections[0][2]
                now = time.monotonic()
                if args.mode == 'external-game' and now >= permission_check:
                    allowed = mouse_access()
                    permission_check = now + 1
                if not allowed:
                    control.disarm()
                    pending = None
                    status = 'BLOCKED: enable Accessibility for the app running Python; restart'
                elif pending is not None:
                    if now < pending:
                        status = f'ARMING in {max(1, int(pending - now) + 1)} - show hand'
                    elif points is None:
                        status = 'WAITING FOR HAND - show one hand to camera; P cancels'
                    else:
                        pending = None
                        control.arm()
                        status = control.update(points, trigger)
                else:
                    was_armed = control.armed
                    status = control.update(points, trigger)
                    if was_armed and not control.armed:
                        tracking_note = status
                    if tracking_note and not control.armed:
                        status = tracking_note
                if status != last_status and not status.startswith('ARMING'):
                    print(status, flush=True)
                    last_status = status
                if args.mode == 'preview':
                    status = status.replace('F8', 'A')
                status = f'{"MENU" if menu else "GAME"}: {status}'
                cv.putText(frame, status, (10, 30), cv.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 255), 2)
                shortcuts = 'Click this window: A enable, M menu, P pause'
                cv.putText(frame, f'{args.mode} | {shortcuts}, Q quit', (10, 55),
                           cv.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                count = len(detections)
                hand_status = f'{args.shooting}: {count} hand(s) | ' + ('AIM OK' if points is not None else 'NO AIM HAND')
                if args.shooting == 'two-hand':
                    hand_status += ' | FIST' if trigger is True else (' | OPEN' if trigger is False else (' | CLOSING/OPENING' if trigger == 'transition' else ' | FIRING HAND LOST'))
                input_status = ('PREVIEW: mouse output OFF' if args.mode == 'preview' else
                                ('Mouse permission OK' if allowed else 'Mouse permission BLOCKED'))
                cv.putText(frame, f'{hand_status} | {input_status}', (10, 80),
                           cv.FONT_HERSHEY_SIMPLEX, 0.5, (0, 220, 255), 1)
                if args.shooting == 'two-hand':
                    labels = ', '.join(f'{label} {score:.0%}' for label, score, _ in detections) or 'none'
                    cv.putText(frame, f'Detected: {labels} | Aim: {args.aim_hand}', (10, 105),
                               cv.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                if args.mode == 'external-game':
                    cv.putText(frame, f'Clicks sent: {output.clicks_sent} (not confirmed game hits)', (10, 130),
                               cv.FONT_HERSHEY_SIMPLEX, 0.5, (0, 220, 255), 1)
                cv.imshow('Zombie controller', frame)
                key = cv.waitKey(1) & 0xff
                if key == ord('q') or cv.getWindowProperty('Zombie controller', cv.WND_PROP_VISIBLE) < 1:
                    break
                if key == 27:
                    events.put('pause')
                if key == ord('a'):
                    events.put('arm')
                elif key == ord('m'):
                    events.put('menu')
                elif key == ord('p'):
                    events.put('pause')
    finally:
        control.disarm()
        cap.release()
        cv.destroyAllWindows()
        if listener:
            listener.stop()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('Stopped.')
    except Exception as exc:
        raise SystemExit(f'Controller stopped: {exc}')
