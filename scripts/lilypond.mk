MUSIC := python "$(THEME)/scripts/render-music.py"

.PHONY: build serve rebuild-svg rebuild-audio rebuild clean

build:
	$(MUSIC)
	hugo

serve:
	$(MUSIC) --serve

rebuild-svg:
	$(MUSIC) --rebuild svg

rebuild-audio:
	$(MUSIC) --rebuild audio

rebuild:
	$(MUSIC) --rebuild all

clean:
	$(MUSIC) --clean
