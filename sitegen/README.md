# How the site is made

`site/` is plain HTML, CSS and one script. `build.py` fills two templates from `web/*.json`; the templates hold no typed figures.

```
python sitegen/build.py                                  site/index.html and sitegen/media.html
node sitegen/render_media.mjs <launch folder> stills     the picture and site/share.png
node sitegen/render_media.mjs <launch folder> video      the silent video (needs ffmpeg)
node sitegen/play.mjs <screenshot folder> keys           also: mouse, fit, plain
pytest tests/test_site.py
```

The Node scripts need Node 22 or later and Chrome (set `CHROME` to its path if it is elsewhere). They start their own Chrome and close it.

- The 20 drawn claims are played in a shuffled order with a fixed seed, except the opening one, which we chose (`FIRST` in `build.py`).
- Four of the 39 claims are marked `not_featured` in the data. They are left out of the game and listed in the table at the foot of the page.
- Fonts: Bodoni Moda and Instrument Sans, both under the SIL Open Font License, cut down to the characters used.
