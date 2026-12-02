"""Disable Windows EcoQoS power throttling for the current process (no-op elsewhere).
Only affects speed, never results."""
import os, sys


def unthrottle():
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    if sys.platform != 'win32':
        return False
    try:
        import ctypes
        from ctypes import wintypes

        class PPTS(ctypes.Structure):
            _fields_ = [('Version', wintypes.ULONG), ('ControlMask', wintypes.ULONG),
                        ('StateMask', wintypes.ULONG)]
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.GetCurrentProcess.restype = wintypes.HANDLE
        k.GetCurrentThread.restype = wintypes.HANDLE
        k.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        k.SetThreadInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        s = PPTS(1, 1 | 4, 0)
        ok = k.SetProcessInformation(k.GetCurrentProcess(), 4, ctypes.byref(s), ctypes.sizeof(s))
        t = PPTS(1, 1, 0)
        k.SetThreadInformation(k.GetCurrentThread(), 3, ctypes.byref(t), ctypes.sizeof(t))
        return bool(ok)
    except Exception:
        return False
