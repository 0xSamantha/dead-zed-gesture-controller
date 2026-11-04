# Dead Zed gesture controller

A preview and external-game runner built alongside the supplied hand-gesture-recognition ZIP (preserved in `vendor/`). The supplied controller has a syntax error and is not called by its camera app. This entry point connects MediaPipe hand landmarks to desktop mouse clicks and R, without loading the ZIP's TensorFlow classifiers. Gesture recognition here uses geometric pinch and finger-extension rules; the ZIP's trained gesture labels are not used.

## First run on macOS

In Terminal:

```bash
cd /Users/samanthac/dead-zed-gesture-controller
./setup.sh
./run.sh
```

Requires Python 3.9–3.12 supported by MediaPipe 0.10.21. Setup installs packages into this project's `.venv`. Allow Camera for the app running Python when macOS asks. No Apple Music, media-library or music/video-activity permission is required. Video is processed locally and is not recorded or uploaded.

Two-hand control is the default. For the one-hand pinch practice described below, launch `./run.sh --shooting pinch`. The camera preview starts PAUSED and sends no desktop input. Click the preview, press **A**, wait three seconds and show one hand. Move your hand to practice tracking. Bring thumb and index fingertips together: the Terminal prints `Preview: FIRE`. Separate them before each shot. Hold four fingers up for 0.6 seconds: Terminal prints `Preview: RELOAD`. Press **P** or **Esc** to pause and **Q** to quit with the preview focused. Losing tracking suspends input; returning resumes aiming automatically. Open your fingers before clicking again.

## Try Dead Zed

Open https://www.newgrounds.com/portal/view/589647 and start the game manually. The developer lists mouse aim/fire, R reload, 1/2 weapon switch and F fire mode. This initial controller maps aim/fire/reload only.

Stop the preview with Q, then run:

```bash
./run.sh --mode external-game
```

macOS may require Accessibility and Input Monitoring for your Terminal/Python host under System Settings → Privacy & Security. These allow pointer input and global pause hotkeys. The controller does not change those settings automatically. If global hotkeys don't work, quit and check permissions before testing live input.

1. Keep the camera preview visible beside the game if possible. Start with thumb/index separated.
2. Press **F8** (on some Macs **Fn+F8**). A three-second countdown gives you time to click the game and focus it. Focus the game before the countdown ends.
3. Move your hand to aim. The base of the index finger anchors the cursor so pinching moves it less than fingertip aiming would.
4. Pinch thumb/index once per shot; separate fully between shots. Holding a pinch does not auto-fire. Aim/firing feel still needs hands-on validation.
5. Hold an open palm for 0.6 seconds to press R once. Lower fingers before another reload.
6. **F9** or **Esc** pauses globally. Lost hand tracking suspends input; returning resumes aiming without re-arming. Q quits when the preview is focused; Ctrl+C quits from Terminal. Moving the physical mouse to a primary-screen corner also triggers PyAutoGUI's stop mechanism.

Input goes to whichever app is focused; automatic game focus detection is not implemented. Pause before switching apps. No keys or mouse buttons are held down.

### Aim calibration

By default, the central 70% of the mirrored camera view maps to the primary screen. For a windowed game, specify the game canvas rectangle (excluding browser toolbar, borders and advertisements) in macOS logical screen coordinates:

```bash
./run.sh --mode external-game --bounds 100 200 800 600
```

The numbers are an example, not a measured Dead Zed rectangle. Calibrate at the game's center and four corners. The primary screen only is supported. Use `--smoothing 0.5` for faster response or `--smoothing 0.2` for steadier movement; the default is 0.35. Camera device **3** (your FaceTime HD camera) is the default for preview and external-game mode. Override it with `--device NUMBER` if needed.

## Verification and remaining test

Run `python3 -m unittest -v`. Tests cover paused input, one click per pinch, startup pinch suppression, tracking-loss pause, reload dwell/reset, bounds/smoothing and invalid landmarks. These are simulated hand coordinates with a fake input backend, not a live gesture connection.

Dependencies were installed and `pip check` found no broken requirements. Live camera recognition, OS event delivery, browser compatibility, real game aiming, shot registration and subjective comfort remain unverified. Browser automation was unavailable in the development session. To validate, try 20 deliberate shots in Dead Zed and note misses, extra shots, delay and cursor movement while pinching; try 5 reloads and tracking loss. Tune bounds and smoothing before considering any purchase.

The upstream source and Apache license are preserved under `vendor/hand-gesture-recognition-main/`. Its original app is not the launcher for this mode.

## Controls TL;DR

- Move one hand: aim / move the pointer.
- Pinch thumb and index: one shot / one menu click. Separate fingers before another click.
- Open palm for 0.6 seconds: reload in game mode.
- F8: enable control after three seconds. F9 or Esc: pause. On some Macs hold Fn with the function key.
- F7: switch between GAME and MENU mode. Switching preserves whether control is enabled or paused; no new countdown is needed.
- MENU mode covers the entire primary screen, including menu items outside your game bounds. It disables the reload gesture. Move onto an item, then pinch to select it. F7 switches back to the configured game bounds.
- Q with camera preview focused, or Ctrl+C in Terminal: quit.
- Practice preview uses A to arm, P to pause and M to switch menu/game; it never moves the real pointer.

Restart the running controller to pick up edits. The menu behavior has been checked with simulated input; live menu selection still needs hands-on testing.

### If F7/F8 do nothing on your Mac

Restart with `./run.sh --mode external-game` (plain `./run.sh` only previews and does not control the pointer). Click the **camera window**, press **M** for menu mode, then **A** to enable. During the three-second countdown, select the game window and show your hand with thumb/index separated. Move your hand and pinch to click. A/M/P work with the camera window selected in both modes; P pauses. F7/F8/F9 are additional global shortcuts in external-game mode only; try Fn+F7/F8/F9 if macOS treats them as media keys. Global shortcuts also need Input Monitoring permission for the app running Python. Esc pauses globally when that permission works. Ctrl+C in Terminal quits.

### Hand dots appear, but the pointer does not move

Check permissions from the same Terminal/app you use to launch the controller:

```bash
./run.sh --diagnose
```

This does not open the camera or send input. If Accessibility says BLOCKED, open System Settings → Privacy & Security → Accessibility and enable the app that launches Python (Terminal, or your editor if using its integrated terminal). Enable that same app under Input Monitoring for global hotkeys. Quit and reopen the launching app after changing permissions, then restart with `./run.sh --mode external-game`.

The camera overlay now reports HAND DETECTED/NO HAND DETECTED and mouse permission status. If permission is blocked, no countdown can enable control. A countdown does not verify game focus. After the countdown, the controller now waits for a detected hand before enabling rather than immediately pausing if no hand is visible. Loss of tracking suspends input. Aiming resumes when the hand returns, with a fresh open-hand gesture required before firing.

## Two-hand aiming and shooting (less aiming disturbance)

Quit the old controller, then run:

```bash
./run.sh --mode external-game --shooting two-hand
```

Camera device 3 remains the default. Click the camera window and press A, then select the game during the countdown.

- **Right hand:** move to aim; keep its shape comfortable and steady.
- **Left hand:** show it open first, then close all four fingers into a fist to fire repeatedly (up to four clicks per second). Open all four fingers to stop. Thumb position does not matter.
- Keep both hands visible and separated in the camera view. The overlay reports the aiming hand and FIST / OPEN / TRIGGER UNKNOWN.
- An unseen or uncertain firing hand stops shooting. Open it before closing it again to resume. Losing the aiming hand suspends input; returning resumes aiming without A/F8. Show the firing hand open before shooting again.
- **R:** reload. Open-palm reload is disabled during two-hand gameplay so aiming does not trigger reloads.
- **M** in the camera window / global **F7:** switch menu/game without re-arming. Menu mode uses the aiming hand's pinch to click once; the other fist cannot click menus.
- **P** in the camera window / global **F9 or Esc:** pause. **Q** in the camera window or **Ctrl+C** in Terminal: quit.

For left-hand aiming and right-fist firing, add `--aim-hand left`. For a practice run without mouse output, use `./run.sh --shooting two-hand`. To return to one-hand aiming/pinch firing, use `--shooting pinch`. Two-hand control is now the default. Repeated firing sends individual clicks, never a held mouse button.

Simulated tests check repeat timing, open-hand stop, startup and tracking-loss suppression, consistent hand roles and menu clicks. Live two-hand recognition and aiming comfort still need checking with your camera.

### Only one hand is tracked

Two-hand mode is now the default, including when launching with no shooting option. Quit older running copies before restarting. `./run.sh --mode external-game` now tracks up to two hands. The overlay shows the shooting mode, number of detected hands, and left/right labels with confidence. Keep both hands separated, fully in view and well lit; first show both hands open. The right hand aims by default. If both hands have landmarks but the trigger says UNKNOWN, open all four fingers, then close all four into a fist. Ambiguous left/right labels or partial finger poses suppress firing. Use `--shooting pinch` only when you want the original one-hand controls.

### Fist tracked but not firing

Restart after the fist-transition fix. The controller now remembers the initial open hand as fingers bend into a fist. CLOSING/OPENING is a visible in-between pose: it does not fire, but it no longer clears that readiness. FIRING HAND LOST still clears readiness; show an open hand again after it returns. In GAME mode, open the left hand once, then close all four fingers. MENU mode uses an aiming-hand pinch instead of the fist trigger.

### Switching menu/game without leaving the game window

Enable once, then keep the game selected. Use global **F7** (possibly **Fn+F7**) to switch MENU/GAME without clicking the camera window. Switching now preserves the enabled state. In MENU, pinch with the aiming hand to click Continue; then switch to GAME with F7. Open the firing hand once before closing it to shoot. Temporary loss of view does not require another countdown: no input is sent while the aiming hand is missing, and aiming resumes when it returns. Explicit P/F9/Esc pause still stays paused until you enable again. The controller never sends Esc on tracking loss; a game may open its own pause menu when it loses focus. Global hotkeys require Input Monitoring permission.

### FIRING is shown but the game does not fire

Desktop clicks now hold the left button for 60 ms before releasing, instead of sending down/up back-to-back. This may help games that poll button state once per frame. The overlay's **Clicks sent** counter counts completed input calls, not confirmed game shots. If it increases but the game does not shoot, verify ammunition and use the physical mouse to click the game canvas once to focus it. Keep the aiming pointer inside the game canvas. Try `./run.sh --mode external-game --click-hold 0.1` for a longer press. This change is tested with a fake mouse backend; delivery to Dead Zed remains unverified. Each press is bounded and releases in a finally block if interrupted.
