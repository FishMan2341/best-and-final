# How the site is made

`site/index.html` is the short page and `site/details/index.html` the full one. Both are plain HTML and CSS with one small script each.
`build.py` fills three templates from `web/*.json`; the templates hold no typed figures. The words for the four front-page rounds are in `front.json`.

```
python sitegen/build.py                                  both pages and sitegen/media.html
python sitegen/photos.py <folder of scans>               the two photos in site/img (needs Pillow)
node sitegen/render_media.mjs <launch folder> stills     the picture and site/share.png
node sitegen/render_media.mjs <launch folder> video      the silent video (needs ffmpeg)
node sitegen/play.mjs <screenshot folder> front          the short page; add widths to run some sizes only: front 390,1440
node sitegen/play.mjs <screenshot folder> keys           the full page; also: mouse, fit, plain
pytest tests/test_site.py
```

The Node scripts need Node 22 or later and Chrome (set `CHROME` to its path if it is elsewhere). They start their own Chrome and close it.

- The 20 drawn claims are played in a shuffled order with a fixed seed, except the opening one, which we chose (`FIRST` in `build.py`).
- Four of the 39 claims are marked `not_featured` in the data. They are left out of the game and listed in the table at the foot of the page.
- Photos: Russell Lee, 1939, a horse sale in Eldorado, Texas. Library of Congress, no known restrictions. Links are in `photos.py`.
- Fonts: Bodoni Moda and Instrument Sans, both under the SIL Open Font License, cut down to the characters used.
