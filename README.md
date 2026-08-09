# my-click

	https://github.com/pbies/my-click

Mouse click sound.

Convert python script to .exe with Windows pyinstaller (you need Python 3 for Windows):
```
python3 -m pip install pyinstaller pygame pynput
pyinstaller --noconfirm --onefile --noconsole my-click.py
```

config.ini file has options:
```
sound=click.mp3
volume=15
```

Put the config and sound files in proper folder.
