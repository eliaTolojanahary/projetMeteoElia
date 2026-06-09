-- schema.sql - Schéma complet de la base de données
-- Activation des extensions
CREATE EXTENSION IF NOT EXISTS postgis;

-- Table: climate_types
CREATE TABLE IF NOT EXISTS climate_types (
    id SERIAL PRIMARY KEY,
    nom VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table: regions
CREATE TABLE IF NOT EXISTS regions (
    id SERIAL PRIMARY KEY,
    nom VARCHAR(100) NOT NULL UNIQUE,
    chef_lieu VARCHAR(100),
    superficie_km2 DECIMAL(10,2),
    population INTEGER,
    climate_type_id INTEGER REFERENCES climate_types(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table: weather_locations
CREATE TABLE IF NOT EXISTS weather_locations (
    id SERIAL PRIMARY KEY,
    nom VARCHAR(100) NOT NULL,
    latitude DECIMAL(10,8) NOT NULL,
    longitude DECIMAL(11,8) NOT NULL,
    region_id INTEGER REFERENCES regions(id),
    altitude_m DECIMAL(8,2),
    api_source VARCHAR(50),
    api_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(nom, region_id)
);

-- Table: weather_measurements
CREATE TABLE IF NOT EXISTS weather_measurements (
    id SERIAL PRIMARY KEY,
    location_id INTEGER REFERENCES weather_locations(id),
    measurement_time TIMESTAMP NOT NULL,
    temperature_c DECIMAL(5,2),
    humidity_percent DECIMAL(5,2),
    pressure_hpa DECIMAL(7,2),
    wind_speed_ms DECIMAL(5,2),
    wind_direction_deg INTEGER,
    precipitation_mm DECIMAL(6,2),
    cloud_cover_percent DECIMAL(5,2),
    visibility_m INTEGER,
    weather_condition VARCHAR(100),
    data_source VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(location_id, measurement_time)
);

-- Table: daily_aggregates
CREATE TABLE IF NOT EXISTS daily_aggregates (
    id SERIAL PRIMARY KEY,
    location_id INTEGER REFERENCES weather_locations(id),
    date DATE NOT NULL,
    avg_temp_c DECIMAL(5,2),
    min_temp_c DECIMAL(5,2),
    max_temp_c DECIMAL(5,2),
    total_precipitation_mm DECIMAL(8,2),
    avg_humidity_percent DECIMAL(5,2),
    avg_wind_speed_ms DECIMAL(5,2),
    data_completeness_pct DECIMAL(5,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(location_id, date)
);

-- Table: weather_thresholds
CREATE TABLE IF NOT EXISTS weather_thresholds (
    id SERIAL PRIMARY KEY,
    variable VARCHAR(50) NOT NULL,
    min_value DECIMAL(10,2),
    max_value DECIMAL(10,2),
    alert_level VARCHAR(20) DEFAULT 'warning',
    message TEXT,
    region_id INTEGER REFERENCES regions(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(variable, region_id)
);

-- Table: alerts
CREATE TABLE IF NOT EXISTS alerts (
    id SERIAL PRIMARY KEY,
    location_id INTEGER REFERENCES weather_locations(id),
    threshold_id INTEGER REFERENCES weather_thresholds(id),
    alert_time TIMESTAMP NOT NULL,
    actual_value DECIMAL(10,2),
    alert_level VARCHAR(20),
    message TEXT,
    acknowledged BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Table: etl_logs
CREATE TABLE IF NOT EXISTS etl_logs (
    id SERIAL PRIMARY KEY,
    process_name VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL,
    records_processed INTEGER,
    error_message TEXT,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    details JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Création des index pour les performances
CREATE INDEX idx_weather_measurements_location_time 
    ON weather_measurements(location_id, measurement_time);
CREATE INDEX idx_weather_measurements_time 
    ON weather_measurements(measurement_time);
CREATE INDEX idx_daily_aggregates_date 
    ON daily_aggregates(date);
CREATE INDEX idx_alerts_time 
    ON alerts(alert_time);
CREATE INDEX idx_etl_logs_status 
    ON etl_logs(status);