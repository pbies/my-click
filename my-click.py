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
from pynput import mouse

if getattr(sys, "frozen", False):
	BASE = os.path.dirname(sys.executable)
else:
	BASE = os.path.dirname(os.path.abspath(__file__))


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

	pygame.mixer.init()
	sound = pygame.mixer.Sound(sound_path)
	sound.set_volume(volume / 100.0)

	def on_click(x, y, button, pressed):
		if pressed:
			sound.play()

	print("Playing " + sound_path + " on every mouse click. Ctrl+C to stop.")
	try:
		with mouse.Listener(on_click=on_click) as listener:
			listener.join()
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
