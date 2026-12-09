MUSIC := python "$(THEME)/scripts/render-music.py"

.PHONY: build serve clean

build:
	$(MUSIC)
	hugo

serve:
	$(MUSIC) --serve

clean:
	$(MUSIC) --clean
