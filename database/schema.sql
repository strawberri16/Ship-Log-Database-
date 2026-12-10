CREATE DATABASE IF NOT EXISTS ship_logs;
USE ship_logs;

CREATE TABLE IF NOT EXISTS ships (
    ship_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    captain_1553 VARCHAR(100),
    tonnage INT,
    status VARCHAR(50) DEFAULT 'Unlocated'

);

CREATE TABLE IF NOT EXISTS archival_sources(
    source_id INT AUTO_INCREMENT PRIMARY KEY,
    source_archive VARCHAR(100) NOT NULL,
    title VARCHAR(255) NOT NULL,
    author VARCHAR(150),
    publication_year INT,
    archive_url TEXT,
    record_type ENUM('shipboard_log','eyewitness_letter','search_expedition_log', 'state_paper') NOT NULL,
    reliability_score TINYINT DEFAULT 3 -- this is basically a marking of how trustworthy the source is 1 means hearsay to 5 where the source was a verified direct shipboard log (ill put better comments stop judging me)
);
CREATE TABLE IF NOT EXISTS voyage_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    ship_id INT NOT NULL,
    source_id INT NOT NULL,
    entry_date DATE,
    date_precision ENUM('exact', 'month', 'approximate') DEFAULT 'exact',
    compass_bearing VARCHAR(50),
    wind_direction VARCHAR(50),
    observed_latitude DECIMAL(9, 6),
    estimated_longitude DECIMAL(9, 6),
    landmark_sighting VARCHAR(255),
    raw_transcript TEXT,
    FOREIGN KEY (ship_id) REFERENCES ships(ship_id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES archival_sources(source_id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS witness_testimonies (
    testimony_id INT AUTO_INCREMENT PRIMARY KEY,
    ship_id INT NOT NULL,
    source_id INT NOT NULL,
    witness_name VARCHAR(150),
    claimed_date VARCHAR(100),
    claimed_location VARCHAR(255),
    testimony_lat DECIMAL(9, 6),
    testimony_lon DECIMAL(9, 6),
    search_radius_meters INT DEFAULT 20000,
    sinking_mechanism ENUM('split_on_rock', 'vanished_open_sea', 'lost_in_fjord', 'unknown') NOT NULL,
    corroboration_notes TEXT,
    FOREIGN KEY (ship_id) REFERENCES ships(ship_id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES archival_sources(source_id) ON DELETE CASCADE
);

-- ==========================================
-- SEED DATA: Ships & Archival Sources
-- ==========================================

INSERT INTO ships (name, captain_1553, tonnage, status) VALUES
('Bona Esperanza', 'Sir Hugh Willoughby', 120, 'Unlocated (Lost 1556)'),
('Bona Confidentia', 'Cornelius Durforth', 90, 'Unlocated (Lost 1556)');

INSERT INTO archival_sources (source_archive, title, author, publication_year, archive_url, record_type, reliability_score) VALUES
('Internet Archive', 'Principal Navigations: Sir Hugh Willoughby''s 1553 Voyage Log', 'Richard Hakluyt (ed.)', 1589, 'https://archive.org/details/principalnavigat12hakl', 'shipboard_log', 5),
('Internet Archive', 'Principal Navigations: Muscovy Company Return & Loss Reports (1556)', 'Richard Hakluyt / Henry Lane', 1589, 'https://archive.org/details/principalnavigat12hakl', 'eyewitness_letter', 4),
('Internet Archive', 'Principal Navigations: Voyage of Stephen Borough in the Searchthrift (1557)', 'Stephen Borough', 1589, 'https://archive.org/details/principalnavigat12hakl', 'search_expedition_log', 5);

-- ==========================================
-- SEED DATA: 1556–1557 Witness Testimonies
-- ==========================================

SHOW TABLES;
SELECT * FROM ships;
SELECT * FROM archival_sources;
SELECT * FROM witness_testimonies;
EXIT;

