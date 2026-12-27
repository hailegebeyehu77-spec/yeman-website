# Recording the product tours and taking the gallery screenshots

The Work section of the homepage, and the top of each case study, show a short,
silent recording of the system instead of a still screenshot. Each recording is
stored twice in `static/videos/portfolio/`: `<name>.mp4` (1728 px wide, H.264
level 4.1, which every phone decodes in hardware) and `<name>-hd.mp4` (3840 px
wide, chosen by `static/js/main.js` on large, sharp screens), with
`<name>-poster.webp` as its first frame. The gallery screenshots are
`static/images/portfolio/<image>-{960,1600,3200}.webp`. Both are named in
`website/portfolio.py`.

The recordings and screenshots are made from throwaway copies of the
applications filled with sample data, signed in as a demo owner. Never
record the live systems or real client records.

## The company shown

The throwaway copy of steam-erp keeps the client's logo and company name,
ADDIS IMPORT PLC, as the live system shows them (the owner's decision of
2026-12-27), but every customer, supplier, project and figure is sample data,
and every frame carries a "Demo data · sample figures" badge drawn by
`scripts/tour_overlays.js`. `rename_fictional.py` sets the company profile
(name from `DEMO_COMPANY_NAME`, blank tax numbers and contact details) and
renames any generated customer or supplier whose name could be read as a real
business. The old system shows no company name, so its copy only gets the
invented customer names and a "Demo data · fictional customers" badge.

For a demo that must not show the client at all, `steam-erp-demo-data/brand/`
holds a fictional logo, Demo Steam Works: copy its two templates over
`core/templates/core/_brand.html` and `_logo.html` in the throwaway export
(never in the real repository) and run `rename_fictional.py` with
`DEMO_COMPANY_NAME="Demo Steam Works PLC"`.

## Making a recording

1. Run the application on this computer with sample data and a demo owner
   account. steam-erp's `./run_local.sh` loads its demo data; the scripts in
   `steam-erp-demo-data/` and `steam-management-system-demo-data/` add a year
   of sample history on top (see their READMEs), and `rename_fictional.py`
   runs last, against that throwaway database only:

       DATABASE_URL=sqlite:///.../demo.sqlite3 python manage.py shell < scripts/tours/rename_fictional.py

   Then make the throwaway export load its page assets from disk, so a slow
   connection cannot stall the recording (see "If a recording looks wrong"):

       .venv/bin/python scripts/tours/localize_erp_assets.py /path/to/throwaway/steam-erp

2. Tools, once: `npm install playwright && npx playwright install chromium` in a
   scratch folder (set `NODE_PATH` to its `node_modules`; if the installed
   browser build does not match the package, point `CHROME_EXE` at a Chromium
   binary), and ffmpeg with libx264 (`brew install ffmpeg`, or
   `pip install imageio-ffmpeg`).
3. Put the demo password in a file only you can read, then record:

       TOUR_PASSWORD_FILE=~/tour-pw TOUR_BASE=http://127.0.0.1:8020 \
           node scripts/record_tour.js scripts/tours/steam-erp.json /tmp/tour-erp

   The tours capture three device pixels per CSS pixel (4320x2700 frames) in
   slow motion, so the screenshots keep up; the settings and the step types are
   described at the top of `scripts/record_tour.js`.
4. Encode both renditions and the poster:

       .venv/bin/python scripts/encode_tour.py /tmp/tour-erp static/videos/portfolio/steam-erp-tour.mp4

5. Watch the clips, run the tests, and commit the `.mp4` files and the poster.

Keep a clip between 30 and 50 seconds; start and end on the dashboard so the
loop is smooth. Expect a few megabytes for the standard file and around ten for
the 4K one, which only large, sharp screens download.

## Taking the gallery screenshots

    TOUR_PASSWORD_FILE=~/tour-pw node scripts/shoot_screens.js scripts/tours/steam-erp-screens.json /tmp/shots-erp
    cp /tmp/shots-erp/*.png static/images/portfolio-src/
    .venv/bin/python scripts/optimize_images.py

The page lists are `steam-erp-screens.json` and
`steam-management-system-screens.json`. The PNGs are taken at 4800x2760 and
converted to the three WebP widths; `static/images/portfolio-src/` is not
committed, the WebP files are.

## Cutting the interface tiles

The service cards on the homepage and the "Inside the system" grid on each
case study show close crops of the screens. `scripts/crop_tiles.py` cuts them
from the same 4800 px stills in `static/images/portfolio-src/` and writes
`static/images/portfolio/tiles/<name>-<width>.webp`, which are committed:

    .venv/bin/python scripts/crop_tiles.py

The crop boxes are the `TILES` table at the top of the script, in source
pixels. The script refuses a still narrower than 4800 px, so an old capture is
never upscaled. The "Business websites" card shows this site itself; take that
still from the running dev server before cutting:

    node scripts/shoot_site.js http://127.0.0.1:8010/ static/images/portfolio-src/site-home.png

## If a recording looks wrong

- Frames shifted down with a blank band above them, after the tour scrolled:
  the capture region is in document coordinates and must follow the page's
  scroll position. `record_tour.js` reads it before every frame; keep that if
  you change the capture.
- The recorder stops with "The page stopped rendering": the headless browser
  stalled three times for ten seconds in a row (seen once on a long table at
  4K). Run the recording again; nothing was written to the site.
- Blurry 4K output: check that `scale` is 3 in the tour file and that the
  frames in the capture folder are 4320x2700, not 1440x900.
- Pages half-styled (menus open, blue links, a serif fallback font), "capture
  stalled" messages and steps timing out: steam-erp's pages load Bootstrap,
  its icon font, the Inter and Noto Sans Ethiopic fonts, Turbo and Chart.js
  from the jsDelivr CDN, and on a slow or patchy connection the first load of
  each page waits on them. `localize_erp_assets.py` copies those files into
  the throwaway export and points its templates at them; run it once before
  recording. The export's own CSS and images were always local.
- The 4K file freezes part-way through on a Mac or iPhone (media error 3,
  VideoToolbox -12909) although ffmpeg decodes it: the stream exceeds H.264
  level 5.2. x264's animation tuning asks for ten reference frames, and
  without a pinned level it labels the file Level 6.0, which Apple's hardware
  decoder refuses. `encode_tour.py` pins level 5.2, reads the level back and,
  on a Mac, decodes the whole file through VideoToolbox before accepting it;
  a clip encoded any other way should go through the script again. The player
  also falls back to the standard file from the same moment if a browser
  rejects the 4K one, so visitors see a short drop in sharpness, not a freeze.
- To check the 4K path by hand on a narrow window or a slow connection, open
  the page with `?video=hd` added to the address.
