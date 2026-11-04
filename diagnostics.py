"""Read-only input permission checks. Never requests or changes permissions."""
import sys


def mouse_access():
    if sys.platform != 'darwin':
        return True
    import HIServices
    return bool(HIServices.AXIsProcessTrusted())


def report():
    print(f'Python: {sys.executable}')
    if sys.platform == 'darwin':
        from Quartz import CGPreflightListenEventAccess
        print(f'Accessibility (mouse control): {"ALLOWED" if mouse_access() else "BLOCKED"}')
        print(f'Input Monitoring (global hotkeys): {"ALLOWED" if CGPreflightListenEventAccess() else "BLOCKED"}')
    print('No camera, mouse movement, or permission changes were performed.')


if __name__ == '__main__':
    report()
