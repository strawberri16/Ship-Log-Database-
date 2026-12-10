import datetime
import os
import re
import mysql.connector
import requests

HAKLUYT_VOL2_URL = (
    "https://archive.org/download/principalnavigat02hakl/"
    "principalnavigat02hakl_djvu.txt"
)

MONTH_MAP = {
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11,
    "december": 12, "january": 1,
}

ORDINAL_MAP = {
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
    "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10,
    "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14,
    "fifteenth": 15, "sixteenth": 16, "seventeenth": 17, "eighteenth": 18,
    "nineteenth": 19, "twentieth": 20, "twenty-first": 21,
    "twenty-second": 22, "twenty-third": 23, "twenty-fourth": 24,
    "twenty-fifth": 25, "twenty-sixth": 26, "twenty-seventh": 27,
    "twenty-eighth": 28, "twenty-ninth": 29, "thirtieth": 30,
    "thirty-first": 31,
}

# gazetteer matching tudor place names in hakluyt to coastal coordinates
LANDMARK_COORDS = [
    ("detford", ("Deptford (Thames Departure)", 51.482000, 0.005000)),
    ("deptford", ("Deptford (Thames Departure)", 51.482000, 0.005000)),
    ("woolwich", ("Woolwich", 51.493000, 0.065000)),
    ("yermouth", ("Great Yarmouth", 52.608000, 1.730000)),
    ("yarmouth", ("Great Yarmouth", 52.608000, 1.730000)),
    ("orwell", ("Orwell / Harwich Haven", 51.965000, 1.320000)),
    ("orford", ("Orford Ness", 52.084000, 1.576000)),
    ("rost", ("Rost / Lofoten Islands", 67.517000, 12.117000)),
    ("lofoot", ("Lofoten Islands", 68.150000, 13.750000)),
    ("seynam", ("Senja Island", 69.333000, 17.500000)),
    ("senja", ("Senja Island", 69.333000, 17.500000)),
    ("wardhouse", ("Vardo (Wardhouse)", 70.370000, 31.110000)),
    ("72 degrees", ("Willoughby's Land (Novaya Zemlya)", 72.000000, 51.500000)),
    ("arzina", ("Mouth of Varzina (Arzina) River", 68.383000, 38.417000)),
    ("haven", ("Mouth of Varzina (Arzina) River", 68.383000, 38.417000)),
]


def fetch_journal() -> str:
    print(f"Downloading full text from {HAKLUYT_VOL2_URL} ...")
    resp = requests.get(HAKLUYT_VOL2_URL, timeout=60)
    resp.raise_for_status()

    # de-hyphenate line wraps, collapse newlines, and fix split ocr digits
    clean_text = re.sub(r"-\s*\n\s*", "", resp.text)
    clean_text = re.sub(r"\s+", " ", clean_text)
    clean_text = re.sub(r"(?<=\d)\s+(?=\d)", "", clean_text)

    start = re.search(r"departed from Ratcliffe", clean_text, re.IGNORECASE)
    if not start:
        raise RuntimeError("Could not locate Willoughby's journal body in text.")

    section = clean_text[max(0, start.start() - 300) : start.start() + 24000]
    end = re.search(
        r"The names of the ships|booke of the great and mighty Emperor|Richard Chanceler",
        section,
        re.IGNORECASE,
    )
    return section[: end.start()] if end else section


def parse_day(token: str):
    clean = token.lower().replace(".", "").strip()
    return int(clean) if clean.isdigit() else ORDINAL_MAP.get(clean)


def match_landmark(snippet: str):
    # only check the opening 320 chars so retrospective distance notes don't override current position
    lower = snippet[:320].lower()
    for key, (label, lat, lon) in LANDMARK_COORDS:
        if key in lower:
            return label, lat, lon
    return None, None, None


def parse_entries(journal_text: str):
    # matches both "The 14. of August" and continuation entries like "The 14. day"
    date_rx = re.compile(
        r"\bThe\s+(\d{1,2}\s*\.?|[a-z]+(?:-[a-z]+)?)\s+"
        r"(?:(?:day\s+)?of\s+(May|June|July|August|September|October|November|December|January)"
        r"|day(?=\s*(?:,|\.|about|at|we|wee|the|being|in|for)))",
    )
    matches = list(date_rx.finditer(journal_text))
    records = []
    active_month = 5  # voyage begins in may 1553

    for i, m in enumerate(matches):
        day_num = parse_day(m.group(1))
        if not day_num:
            continue

        if m.group(2):
            active_month = MONTH_MAP[m.group(2).lower()]

        year = 1554 if active_month == 1 else 1553
        try:
            entry_date = datetime.date(year, active_month, day_num).isoformat()
        except ValueError:
            continue

        end = matches[i + 1].start() if i + 1 < len(matches) else len(journal_text)
        body = journal_text[m.end() : end].strip()

        bearing_m = re.search(
            r"\b((?:North|South|East|West)"
            r"(?:\s+(?:by|and)\s+(?:North|South|East|West)"
            r"|\s*(?:north|south)?(?:east|west))?)\b",
            body,
        )
        wind_m = re.search(
            r"wind[e]?\s+(?:at\s+|being\s+)?((?:North|South|East|West)[a-z\s-]{0,18})",
            body,
            re.IGNORECASE,
        )
        lat_m = re.search(
            r"(\d{2})\s*degrees?(?:\s*(?:and)?\s*(\d{1,2})\s*minutes?)?",
            body,
            re.IGNORECASE,
        )

        obs_lat = None
        if lat_m:
            deg = int(lat_m.group(1))
            mins = int(lat_m.group(2)) if lat_m.group(2) else 0
            if 50 <= deg <= 76:
                obs_lat = round(deg + mins / 60.0, 6)

        landmark, gaz_lat, est_lon = match_landmark(body)
        if obs_lat is None and gaz_lat is not None:
            obs_lat = gaz_lat

        # fill approximate offshore longitude when latitude is observed off norway without a named port
        if obs_lat is not None and est_lon is None:
            if 65.0 <= obs_lat <= 68.5:
                est_lon = 10.500000  # norwegian sea off nordland / lofoten
            elif 68.5 < obs_lat <= 71.5:
                est_lon = 24.000000  # finnmark / north cape approach

        records.append({
            "ship_id": 1,
            "source_id": 1,
            "entry_date": entry_date,
            "date_precision": "exact",
            "compass_bearing": bearing_m.group(0)[:50] if bearing_m else None,
            "wind_direction": wind_m.group(1).strip(" ,.;")[:50] if wind_m else None,
            "observed_latitude": obs_lat,
            "estimated_longitude": est_lon,
            "landmark_sighting": landmark,
            "raw_transcript": body[:1000],
        })
    return records


def save_records(records):
    conn = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        user="root",
        password="root",
        database="ship_logs",
    )
    cur = conn.cursor()
    cur.execute("DELETE FROM voyage_logs WHERE source_id = 1")

    sql = """
        INSERT INTO voyage_logs (
            ship_id, source_id, entry_date, date_precision,
            compass_bearing, wind_direction, observed_latitude,
            estimated_longitude, landmark_sighting, raw_transcript
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    for r in records:
        cur.execute(sql, (
            r["ship_id"], r["source_id"], r["entry_date"], r["date_precision"],
            r["compass_bearing"], r["wind_direction"], r["observed_latitude"],
            r["estimated_longitude"], r["landmark_sighting"], r["raw_transcript"],
        ))
    conn.commit()
    print(f"Inserted {len(records)} rows into voyage_logs.")
    cur.close()
    conn.close()


if __name__ == "__main__":
    rows = parse_entries(fetch_journal())
    print(f"Parsed {len(rows)} dated entries.")
    if rows:
        save_records(rows)