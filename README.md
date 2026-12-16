# WITS 2026 Conference Program

Mobile-friendly, searchable conference program for December 16–18, 2026 at Nova SBE, Lisbon.

The site includes 28 sessions, 113 papers and dissertation proposals, 4 demos, and 22 other activity entries. Visitors can search authors and discussants, filter sessions, save personal selections in their browser, and export them to a calendar.

## Hosting

This is a static website: no package installation or build step is required. For the `wits-2026-program.github.io` repository, enable GitHub Pages from the `main` branch and `/ (root)` folder. The `.nojekyll` file disables Jekyll processing.

## Updating

- `index.html`: page structure and conference links
- `styles.css`: responsive layout and styling
- `app.js`: search, filtering, bookmarks, presenter instructions, and calendar export
- `WITS-2026-Tentative-Program.pdf`: downloadable program v3 (the URL is kept stable for existing links)
- `program.json`: the single source for conference data, loaded directly by the website
- `shuttle.html`: readable morning, dinner and return bus timetables, including all stops and departure times
- `shuttle.css` and `shuttle.js`: mobile layout and hotel/area search for the shuttle page
- `WISE-WITS-2026-Shuttle-Bus-Timetable.pdf`: original shuttle timetable PDF, updated 9 December 2026

Edit `program.json` to update activity titles, paper details, times, or rooms. Commit the change to `main`, wait for the GitHub Pages deployment to finish, and refresh the website. The page fetches this file on each load with browser caching disabled; there is no second data file to maintain.

An event can include `locationUrl` to make its location label a link to a venue or map.

The homepage links to the shuttle timetable and its PDF. Shuttle information is separate from the conference program: update the visible routes in `shuttle.html` and replace the shuttle PDF when a revised timetable is supplied. Keep the hotel/area keywords in each route's `data-search` attribute in sync. The complete timetable is readable without JavaScript; JavaScript only adds route search.

For keynote and panel events, `subtitle` holds the talk title or panel theme. The `participants` array lists each participant’s `name` and `title` (position or affiliation). A panel can also include `chair` and `chairAffiliation`. These details appear on the event card, in search results, and in calendar exports. The WITS Panel is a separate bookmarkable event. When importing the timetable, it inherits the time and room of Doctoral Student Corner.

The extractor in `scripts/extract_program.py` updates `program.json` from the timetable with `python scripts/extract_program.py /path/to/program.docx` (requires lxml). It reads session dates, times, rooms, papers and presenter markings from the document; `--base` and `--output` can be used for a separate review copy. It keeps existing paper IDs and the separately supplied keynote/panel details. `retiredPaperIds` prevents old bookmarks from being reassigned to different papers. Review the generated data before publishing: source-backed details, including discussants, are replaced by the new document.

The web timetable was imported from the v2.2 DOCX and updated with the 16 December changes and separate talk and panel details. The download is the original `WITS_2026_Program_Discussants_v3.pdf` supplied on 16 December 2026. Replace the PDF bytes at the existing path and update the download filename and cache version in `index.html` and `app.js` when publishing another PDF.

For a local preview, run `python3 -m http.server 8000` in this folder and open `http://localhost:8000/`. The program is loaded over HTTP.

All times use Europe/Lisbon. Individual presentation times are not inferred; calendar exports use session blocks. Presenter markings and unassigned discussants are preserved from the supplied program.

## Assets

The WITS wordmark and Lisbon image come from https://witsconf.org/. Conference and venue links point to the official WITS website.
