# 1553–1557 Arctic Expedition Ship Log & Wreck Correlation Database

This project is investigating the disappearance of the Tudor expedition ships, the *Bona Esperanza* and *Bona Confidentia*, off the Norwegian coast in 1556–1557. This is done using computational history and geospatial data modelling.

Shipboard navigation records were extracted from Richard Hakluyt's *Principal Navigations* and cross-referenced with conflicting 16th century witness testimonies and modern nautical overlays. The project narrows high probability search areas for the two shipwrecks.

---

## current progress & interactive map preview

![Interactive Map Preview](assets/Screenshot%202026-12-10%20205525.png)

### Progress Made So Far

* **Setting up the Database (`database/schema.sql`):**
  * Switched the project focus from the *Flor de la Mar* to the 1553–1557 English Muscovy Company Arctic expedition, running a MySQL 8.4 database (`ship_logs`) inside Docker.
  * Created four normalized tables (`ships`, `archival_sources`, `voyage_logs`, and `witness_testimonies`) so verified daily ship logs stay separate from conflicting secondhand wreck reports.
  * Added vessel details for the *Bona Esperanza* from Sir Hugh Willoughby and *Bona Confidentia* from Cornelius Durforth, along with four 1556–1557 witness testimony zones around Trondheim Fjord, *Drontheim* and Vardø, *Wardhouse*.

* **Scraping Hakluyt's Records (`scrapers/hakluyt_scraper.py`):**
  * Wrote a python scraper to pull volume 2 of Richard Hakluyt’s *Principal Navigations* directly from the Internet Archive.
  * Added text cleanup rules to handle 16th-century printing quirks—such as broken line wraps, split numbers, old spellings since english was different back then, and continuation dates extracting 24 dated entries into `voyage_logs`.

* **Mapping the Routes & Hazards (`mapping/plot_comparison.py`):**
  * Built a mapping script using Python, Pandas, and Folium (`output/bona_esperanza_comparison.html`) that queries MySQL and plots the 1553 outward voyage route alongside color coded 1556–1557 witness search zones.
  * Layered switchable Esri basemaps with OpenSeaMap nautical shoal and reef overlays to compare different wreck theories (`split_on_rock`, `vanished_open_sea`, and `lost_in_fjord`) around the entrance to Trondheim Fjord.

---

## the Ships & Historical Background

| Vessel | Tonnage | 1553 Captain | What Happened |
| :--- | :--- | :--- | :--- |
| ***Bona Esperanza*** | 120 tons | Sir Hugh Willoughby | Trapped in Arctic ice at the Varzina (*Arzina*) River during winter 1553–1554; recovered in 1554 and lost on the return trip to England in late 1556. |
| ***Bona Confidentia*** | 90 tons | Cornelius Durforth | Separated during a storm off northern Norway in August 1553; later reported wrecked near the entrance to Trondheim Fjord in late 1556. |

### conflicting 1556–1557 Witness Accounts

* **Outer Reef Breakup (`split_on_rock` — Red Zone):** Local Norwegian witnesses reported seeing the *Bona Confidentia* split apart on an outer rock near Trondheim during a severe gale, with all hands lost.
* **Open-Sea Disappearance (`vanished_open_sea` — Amber Zone):** Survivor and merchant reports stating the *Bona Esperanza* vanished outside the approaches to Trondheim Fjord while the *Bona Confidentia* tried to enter shelter.
* **Inner Fjord Loss (`lost_in_fjord` — Purple Zone):** Conflicting harbor testimony claiming the *Bona Confidentia* made it past the outer skerries into inner Trondheim Fjord before disappearing.
* **Northern Drift Theory (`unknown` — Cyan Zone):** Stephen Borough’s summer 1557 *Searchthrift* expedition log, which searched harbors from Kholmogory to Vardø on the theory that storms had driven the ships back north.

---

## how Coordinates Were Reconstructed

Because marine chronometers did not exist in 1553, Tudor navigators recorded dates, compass courses, distances in leagues, named landmarks, and noon-sun latitudes—without any longitude measurements:

* **Dates & Transcripts:** Taken straight from Sir Hugh Willoughby’s surviving journal in Hakluyt’s *Principal Navigations*.
* **Latitudes:** Pulled directly from degree sightings recorded in the logbook where available (e.g., `66°N` off Nordland, `72°N` at Willoughby's Land), and supplemented with landmark latitudes where omitted.
* **Longitudes:** Reconstructed by matching Tudor place names (*Ratcliffe*, *Orfordnesse*, *Røst*, *Senja*, *Varzina*) to modern coastal coordinates, paired with dead-reckoned coastal sector estimates for open-water stretches.

---

## repo structure

```text
├── assets/
│   └── Screenshot 2026-12-10 205525.png  # Preview screenshot of the Folium comparison map
├── database/
│   └── schema.sql                        # MySQL 8.4 DDL and initial 1553–1557 seed data
├── mapping/
│   └── plot_comparison.py                # Folium + OpenSeaMap + Esri multi-layer generator
├── output/
│   └── bona_esperanza_comparison.html    # Interactive HTML comparison map
└── scrapers/
    └── hakluyt_scraper.py                # Internet Archive OCR parser for Hakluyt Vol. 2
```

---

## quickstart

### 1. initialize the mysql database
Make sure the MySQL Docker container (`ship-log-schema-check`) is running and load the schema:
```bash
docker exec -i ship-log-schema-check mysql -uroot -proot < database/schema.sql
```

### 2. install all pythin ependencies
```bash
.venv/bin/python -m pip install requests mysql-connector-python folium pandas
```

### 3. scrape Hakluyt & generate the Map
Pass the container's internal IP to both scripts and start a local preview server:
```bash
export MYSQL_HOST=$(docker inspect -f '{{range.NetworkSettings.Networks}}{{.IPAddress}}{{end}}' ship-log-schema-check)

.venv/bin/python scrapers/hakluyt_scraper.py
.venv/bin/python mapping/plot_comparison.py
python3 -m http.server 8000 --directory output
```
Open `http://localhost:8000/bona_esperanza_comparison.html` in your browser to inspect the routes and witness search zones.

---

## next steps when i feel more motivated

- [ ] Parse additional primary testimonies from Hakluyt (Henry Lane’s 1556 Muscovy Company report and Stephen Borough’s 1557 *Searchthrift* coastal waypoints).
- [ ] Add dead-reckoning vector interpolation using logged compass bearings and leagues sailed between named landmarks.
- [ ] Export GeoJSON layers for Trondheim Fjord reef bathymetry and candidate wreck search polygons.
