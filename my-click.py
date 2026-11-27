#!/usr/bin/env python3
import os
import sys
import configparser

try:
	sys.stdout.reconfigure(errors="replace")
except Exception:
	pass

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame

if getattr(sys, "frozen", False):
	BASE = os.path.dirname(sys.executable)
else:
	BASE = os.path.dirname(os.path.abspath(__file__))


def listen_windows(on_down):
	# Raw Input (WM_INPUT) instead of a low-level mouse hook.
	# No hook in the input path: cannot slow the cursor, cannot be
	# silently removed by Windows (LowLevelHooksTimeout), and sees
	# every HID mouse including Bluetooth ones.
	import ctypes
	from ctypes import wintypes

	user32 = ctypes.WinDLL("user32", use_last_error=True)
	kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

	LRESULT = ctypes.c_ssize_t
	WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

	WM_INPUT = 0x00FF
	RID_INPUT = 0x10000003
	RIM_TYPEMOUSE = 0
	RIDEV_INPUTSINK = 0x00000100
	HWND_MESSAGE = wintypes.HWND(-3)
	PM_REMOVE = 0x0001
	QS_ALLINPUT = 0x04FF
	# LEFT, RIGHT, MIDDLE, X1, X2 button-down flags
	DOWN_MASK = 0x0001 | 0x0004 | 0x0010 | 0x0040 | 0x0100

	class WNDCLASSW(ctypes.Structure):
		_fields_ = [
			("style", wintypes.UINT),
			("lpfnWndProc", WNDPROC),
			("cbClsExtra", ctypes.c_int),
			("cbWndExtra", ctypes.c_int),
			("hInstance", wintypes.HINSTANCE),
			("hIcon", wintypes.HICON),
			("hCursor", wintypes.HANDLE),
			("hbrBackground", wintypes.HBRUSH),
			("lpszMenuName", wintypes.LPCWSTR),
			("lpszClassName", wintypes.LPCWSTR),
		]

	class RAWINPUTDEVICE(ctypes.Structure):
		_fields_ = [
			("usUsagePage", wintypes.USHORT),
			("usUsage", wintypes.USHORT),
			("dwFlags", wintypes.DWORD),
			("hwndTarget", wintypes.HWND),
		]

	class RAWINPUTHEADER(ctypes.Structure):
		_fields_ = [
			("dwType", wintypes.DWORD),
			("dwSize", wintypes.DWORD),
			("hDevice", wintypes.HANDLE),
			("wParam", wintypes.WPARAM),
		]

	class _BTN(ctypes.Structure):
		_fields_ = [("usButtonFlags", wintypes.USHORT), ("usButtonData", wintypes.USHORT)]

	class _BTNU(ctypes.Union):
		_anonymous_ = ("s",)
		_fields_ = [("ulButtons", wintypes.ULONG), ("s", _BTN)]

	class RAWMOUSE(ctypes.Structure):
		_anonymous_ = ("u",)
		_fields_ = [
			("usFlags", wintypes.USHORT),
			("u", _BTNU),
			("ulRawButtons", wintypes.ULONG),
			("lLastX", wintypes.LONG),
			("lLastY", wintypes.LONG),
			("ulExtraInformation", wintypes.ULONG),
		]

	class RAWINPUT(ctypes.Structure):
		_fields_ = [("header", RAWINPUTHEADER), ("mouse", RAWMOUSE)]

	user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
	user32.DefWindowProcW.restype = LRESULT
	user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
	user32.RegisterClassW.restype = wintypes.ATOM
	user32.CreateWindowExW.argtypes = [
		wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
		ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
		wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
	]
	user32.CreateWindowExW.restype = wintypes.HWND
	user32.RegisterRawInputDevices.argtypes = [ctypes.POINTER(RAWINPUTDEVICE), wintypes.UINT, wintypes.UINT]
	user32.RegisterRawInputDevices.restype = wintypes.BOOL
	user32.GetRawInputData.argtypes = [wintypes.HANDLE, wintypes.UINT, wintypes.LPVOID, ctypes.POINTER(wintypes.UINT), wintypes.UINT]
	user32.GetRawInputData.restype = wintypes.UINT
	user32.MsgWaitForMultipleObjects.argtypes = [wintypes.DWORD, wintypes.LPVOID, wintypes.BOOL, wintypes.DWORD, wintypes.DWORD]
	user32.MsgWaitForMultipleObjects.restype = wintypes.DWORD
	user32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
	user32.PeekMessageW.restype = wintypes.BOOL
	user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
	user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
	user32.DispatchMessageW.restype = LRESULT
	kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
	kernel32.GetModuleHandleW.restype = wintypes.HMODULE

	hdr_size = ctypes.sizeof(RAWINPUTHEADER)
	min_size = ctypes.sizeof(RAWINPUT)

	def wndproc(hwnd, msg, wparam, lparam):
		if msg == WM_INPUT:
			size = wintypes.UINT(0)
			user32.GetRawInputData(lparam, RID_INPUT, None, ctypes.byref(size), hdr_size)
			if size.value:
				buf = ctypes.create_string_buffer(max(size.value, min_size))
				got = user32.GetRawInputData(lparam, RID_INPUT, buf, ctypes.byref(size), hdr_size)
				if got != 0xFFFFFFFF and got >= min_size:
					ri = ctypes.cast(buf, ctypes.POINTER(RAWINPUT)).contents
					if ri.header.dwType == RIM_TYPEMOUSE and ri.mouse.usButtonFlags & DOWN_MASK:
						try:
							on_down()
						except Exception:
							pass
		return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

	proc = WNDPROC(wndproc)
	hinst = kernel32.GetModuleHandleW(None)
	wc = WNDCLASSW()
	wc.lpfnWndProc = proc
	wc.hInstance = hinst
	wc.lpszClassName = "MyClickRawInput"
	user32.RegisterClassW(ctypes.byref(wc))
	hwnd = user32.CreateWindowExW(0, wc.lpszClassName, "my-click", 0, 0, 0, 0, 0, HWND_MESSAGE, None, hinst, None)
	if not hwnd:
		raise OSError("CreateWindowExW failed: " + str(ctypes.get_last_error()))

	rid = RAWINPUTDEVICE(0x01, 0x02, RIDEV_INPUTSINK, hwnd)
	if not user32.RegisterRawInputDevices(ctypes.byref(rid), 1, ctypes.sizeof(RAWINPUTDEVICE)):
		raise OSError("RegisterRawInputDevices failed: " + str(ctypes.get_last_error()))

	msg = wintypes.MSG()
	while True:
		# Short wait so Ctrl+C is handled.
		user32.MsgWaitForMultipleObjects(0, None, False, 250, QS_ALLINPUT)
		while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_REMOVE):
			user32.TranslateMessage(ctypes.byref(msg))
			user32.DispatchMessageW(ctypes.byref(msg))


def listen_pynput(on_down):
	from pynput import mouse

	def on_click(x, y, button, pressed):
		if pressed:
			on_down()

	with mouse.Listener(on_click=on_click) as listener:
		listener.join()


def main():
	ini = os.path.join(BASE, "config.ini")
	if not os.path.isfile(ini):
		print("config.ini not found: " + ini)
		return 1

	cfg = configparser.ConfigParser()
	with open(ini, encoding="utf-8") as f:
		cfg.read_string("[cfg]\n" + f.read())
	sound_path = cfg.get("cfg", "sound", fallback="")
	if not sound_path:
		print("missing 'sound=' line in config.ini")
		return 1
	try:
		volume = cfg.getint("cfg", "volume", fallback=100)
	except ValueError:
		print("invalid 'volume=' value in config.ini, expected 0-100")
		return 1
	volume = max(0, min(100, volume))
	if not os.path.isabs(sound_path):
		sound_path = os.path.join(BASE, sound_path)
	if not os.path.isfile(sound_path):
		print("sound file not found: " + sound_path)
		return 1

	pygame.mixer.pre_init(44100, -16, 2, 512)
	pygame.mixer.init()
	pygame.mixer.set_num_channels(16)
	sound = pygame.mixer.Sound(sound_path)
	sound.set_volume(volume / 100.0)

	print("Playing " + sound_path + " on every mouse click. Ctrl+C to stop.")
	try:
		if sys.platform == "win32":
			listen_windows(sound.play)
		else:
			listen_pynput(sound.play)
	except KeyboardInterrupt:
		pass
	return 0


if __name__ == "__main__":
	code = main()
	try:
		import winsound
		winsound.Beep(1000, 200)
	except Exception:
		pass
	sys.exit(code)
