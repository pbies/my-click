# my-click

	https://github.com/pbies/my-click

Mouse click sound.

Convert python script to .exe with Windows pyinstaller (you need Python 3 for Windows):
```
python3 -m pip install pyinstaller pygame
# or
python3 -m pip install pyinstaller pygame-ce
pyinstaller --noconfirm --onefile --noconsole my-click.py
```

config.ini file has options:
```
sound=click.mp3
volume=15
```

Put the config and sound files in proper folder.

It can run on Mac OS but opens console. You can figure it out how to run it in the background. On Mac OS also install pynput.

On Windows mouse clicks are read via Raw Input (no global mouse hook), so Bluetooth and wireless mice are not slowed down.
