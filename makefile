build: dist/starsector-css-gui.exe

dist/starsector-css-gui.exe: src/starsector_css_gui/*.py packaging_entry.py
	@uv run pyinstaller --noconfirm --clean --onefile --windowed --name starsector-css-gui --collect-all flet --collect-all flet_desktop --paths src packaging_entry.py

.PHONY: build
