import os
import folium
import mysql.connector
import pandas as pd


def fetch_datasets():
    conn = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        user="root",
        password="root",
        database="ship_logs",
    )
    logs_df = pd.read_sql(
        """
        SELECT entry_date, compass_bearing, wind_direction,
               observed_latitude, estimated_longitude,
               landmark_sighting, raw_transcript
        FROM voyage_logs
        WHERE observed_latitude IS NOT NULL
          AND estimated_longitude IS NOT NULL
        ORDER BY entry_date ASC
        """,
        conn,
    )
    witness_df = pd.read_sql(
        """
        SELECT w.testimony_id, s.name AS ship_name, w.witness_name,
               w.claimed_date, w.claimed_location, w.testimony_lat,
               w.testimony_lon, w.search_radius_meters,
               w.sinking_mechanism, w.corroboration_notes
        FROM witness_testimonies w
        JOIN ships s ON w.ship_id = s.ship_id
        """,
        conn,
    )
    conn.close()

    # replace pandas nan values with python none so tooltips format cleanly
    logs_df = logs_df.where(pd.notnull(logs_df), None)
    witness_df = witness_df.where(pd.notnull(witness_df), None)
    return logs_df, witness_df


def build_comparison_map():
    logs_df, witness_df = fetch_datasets()
    print(f"Loaded {len(logs_df)} plottable 1553 log waypoints and {len(witness_df)} witness claims.")

    # initialize map without osm default tiles so github codespaces urls are not blocked
    m = folium.Map(location=[65.5, 16.0], zoom_start=4, tiles=None)

    # base layer 1 (default): esri world topo map for crisp coastlines and fjords
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri",
        name="Coastal & Fjord Map (Esri Topo)",
        max_native_zoom=17,
        overlay=False,
        control=True,
    ).add_to(m)

    # base layer 2: esri ocean basemap for seafloor bathymetry and depth contours
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Ocean/World_Ocean_Base/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri &mdash; GEBCO, NOAA, CHS",
        name="Seafloor Bathymetry (Esri Ocean)",
        max_native_zoom=10,
        overlay=False,
        control=True,
    ).add_to(m)

    # base layer 3: satellite imagery to inspect outer reefs and skerries
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri",
        name="Satellite Imagery (Esri)",
        max_native_zoom=17,
        overlay=False,
        control=True,
    ).add_to(m)

    # overlay: openseamap nautical seamarks and shoal hazards
    folium.TileLayer(
        tiles="https://tiles.openseamap.org/seamark/{z}/{x}/{y}.png",
        attr="OpenSeaMap",
        name="OpenSeaMap Nautical Hazards",
        overlay=True,
        control=True,
    ).add_to(m)

    # layer 1: 1553 outward shipboard log (willoughby)
    log_layer = folium.FeatureGroup(name="1553 Outward Logbook (Willoughby)")
    route_coords = []

    for _, row in logs_df.iterrows():
        coord = [float(row["observed_latitude"]), float(row["estimated_longitude"])]
        route_coords.append(coord)
        title = row["landmark_sighting"] or "Offshore Dead-Reckoning Fix"
        popup_html = (
            f"<b>Date:</b> {row['entry_date']}<br>"
            f"<b>Location:</b> {title}<br>"
            f"<b>Bearing:</b> {row['compass_bearing'] or 'N/A'}<br>"
            f"<b>Wind:</b> {row['wind_direction'] or 'N/A'}<br>"
            f"<b>Log Excerpt:</b> {str(row['raw_transcript'] or '')[:220]}..."
        )
        folium.Marker(
            location=coord,
            tooltip=f"{row['entry_date']} — {title}",
            popup=folium.Popup(popup_html, max_width=300),
            icon=folium.Icon(color="blue", icon="compass", prefix="fa"),
        ).add_to(log_layer)

    if len(route_coords) >= 2:
        folium.PolyLine(
            route_coords,
            color="#0275d8",
            weight=3,
            opacity=0.85,
            tooltip="1553 Outward Voyage Track",
        ).add_to(log_layer)
    log_layer.add_to(m)

    # layer 2: 1556-1557 contradictory witness testimonies
    color_map = {
        "split_on_rock": "#d9534f",     # red: coastal reef breakup
        "vanished_open_sea": "#f0ad4e", # amber: outer fjord disappearance
        "lost_in_fjord": "#9b59b6",     # purple: inner trondheim fjord
        "unknown": "#5bc0de",           # cyan: borough northern search
    }
    witness_layer = folium.FeatureGroup(name="1556–1557 Witness Testimony Zones")

    for _, w in witness_df.iterrows():
        coord = [float(w["testimony_lat"]), float(w["testimony_lon"])]
        zone_color = color_map.get(w["sinking_mechanism"], "#d9534f")
        popup_html = (
            f"<b>Ship:</b> {w['ship_name']}<br>"
            f"<b>Source:</b> {w['witness_name']} ({w['claimed_date']})<br>"
            f"<b>Claimed Area:</b> {w['claimed_location']}<br>"
            f"<b>Mechanism:</b> {w['sinking_mechanism']}<br>"
            f"<b>Notes:</b> {w['corroboration_notes']}"
        )
        folium.Circle(
            location=coord,
            radius=int(w["search_radius_meters"]),
            color=zone_color,
            fill=True,
            fill_opacity=0.28,
            tooltip=f"{w['ship_name']}: {w['claimed_location']} ({w['sinking_mechanism']})",
            popup=folium.Popup(popup_html, max_width=320),
        ).add_to(witness_layer)

    witness_layer.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)

    os.makedirs("output", exist_ok=True)
    out_path = "output/bona_esperanza_comparison.html"
    m.save(out_path)
    print(f"Saved interactive comparison map to {out_path}")


if __name__ == "__main__":
    build_comparison_map()