# Recording the product tours

The Work section of the homepage, and the top of each case study, show a short,
silent recording of the system instead of a still screenshot. Each recording is
`static/videos/portfolio/<name>.mp4` with `<name>-poster.webp` as its first
frame, named in `website/portfolio.py` (`Screen(..., video="<name>")`).

The recordings are made from a local copy of the application filled with
fictional sample data, signed in as a demo owner. Never record the live system
or real client records.

## Making a recording

1. Run the application on this computer with sample data and a demo owner
   account. steam-erp's `./run_local.sh` loads its demo data; the clips on the
   site add a year of fictional history on top with the scripts in
   `steam-erp-demo-data/` and `steam-management-system-demo-data/` (see their
   READMEs). The figures in the clips come from that data, so re-run the
   scripts before re-recording.
2. Tools, once: `npm install playwright && npx playwright install chromium` in a
   scratch folder (set `NODE_PATH` to its `node_modules`), and ffmpeg with
   libx264 (`brew install ffmpeg`, or `pip install imageio-ffmpeg`).
3. Put the demo password in a file only you can read, then record:

       TOUR_PASSWORD_FILE=~/tour-pw TOUR_BASE=http://127.0.0.1:8000 \
           node scripts/record_tour.js scripts/tours/steam-erp.json /tmp/tour-erp

4. Encode the frames (1280 px wide, H.264, with the poster):

       python3 scripts/encode_tour.py /tmp/tour-erp static/videos/portfolio/steam-erp-tour.mp4

5. Watch the clip, run the tests, and commit the `.mp4` and `-poster.webp`.

Keep a clip between 30 and 50 seconds and under about 2.5 MB; start and end on
the dashboard so the loop is smooth. The tour file lists the clicks, hovers,
scrolls and pauses; the step types are described at the top of
`scripts/record_tour.js`.
