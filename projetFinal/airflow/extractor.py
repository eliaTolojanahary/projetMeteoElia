#!/usr/bin/env python3
# extractor.py - Version améliorée
import os
import json
import requests
import psycopg2
from datetime import datetime, timedelta
from dotenv import load_dotenv
import logging

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WeatherExtractor:
    def __init__(self):
        self.api_key = os.getenv('OPENWEATHER_API_KEY')
        self.base_url = os.getenv('OPENWEATHER_BASE_URL', 'https://api.openweathermap.org/data/2.5')
        self.db_conn = None
        
    def connect_db(self):
        """Établit la connexion PostgreSQL"""
        self.db_conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            port=os.getenv('DB_PORT', '5432'),
            dbname=os.getenv('DB_NAME', 'weather_madagascar'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD', '')
        )
        return self.db_conn
    
    def get_locations(self):
        """Récupère les stations météo depuis la BDD"""
        with self.db_conn.cursor() as cur:
            cur.execute("""
                SELECT id, nom, latitude, longitude, api_source, api_id 
                FROM weather_locations
            """)
            return cur.fetchall()
    
    def fetch_current_weather(self, lat, lon):
        """Récupère la météo actuelle depuis l'API"""
        url = f"{self.base_url}/weather"
        params = {
            'lat': lat,
            'lon': lon,
            'appid': self.api_key,
            'units': 'metric',
            'lang': 'fr'
        }
        
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur API: {e}")
            return None
    
    def save_weather_data(self, location_id, data):
        """Sauvegarde les données météo en BDD"""
        if not data:
            return None
        
        try:
            with self.db_conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO weather_measurements 
                    (location_id, measurement_time, temperature_c, humidity_percent, 
                     pressure_hpa, wind_speed_ms, wind_direction_deg, 
                     cloud_cover_percent, visibility_m, weather_condition, data_source)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (location_id, measurement_time) DO UPDATE
                    SET temperature_c = EXCLUDED.temperature_c,
                        humidity_percent = EXCLUDED.humidity_percent
                """, (
                    location_id,
                    datetime.fromtimestamp(data.get('dt', 0)),
                    data.get('main', {}).get('temp'),
                    data.get('main', {}).get('humidity'),
                    data.get('main', {}).get('pressure'),
                    data.get('wind', {}).get('speed'),
                    data.get('wind', {}).get('deg'),
                    data.get('clouds', {}).get('all'),
                    data.get('visibility'),
                    data.get('weather', [{}])[0].get('description'),
                    'openweathermap'
                ))
                self.db_conn.commit()
                logger.info(f"Données sauvegardées pour location {location_id}")
                return True
        except Exception as e:
            logger.error(f"Erreur sauvegarde: {e}")
            self.db_conn.rollback()
            return False
    
    def run_extraction(self):
        """Exécute l'extraction complète"""
        logger.info("Début de l'extraction des données météo")
        
        try:
            self.connect_db()
            locations = self.get_locations()
            logger.info(f"{len(locations)} stations à traiter")
            
            success_count = 0
            for location in locations:
                loc_id, name, lat, lon, api_source, api_id = location
                logger.info(f"Traitement de {name} ({lat}, {lon})")
                
                weather_data = self.fetch_current_weather(lat, lon)
                if weather_data:
                    if self.save_weather_data(loc_id, weather_data):
                        success_count += 1
            
            logger.info(f"Extraction terminée: {success_count}/{len(locations)} succès")
            
            # Log dans la table ETL
            with self.db_conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO etl_logs (process_name, status, records_processed, completed_at)
                    VALUES (%s, %s, %s, %s)
                """, ('extractor', 'success' if success_count > 0 else 'partial', 
                      success_count, datetime.now()))
                self.db_conn.commit()
            
        except Exception as e:
            logger.error(f"Erreur critique: {e}")
            with self.db_conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO etl_logs (process_name, status, error_message, completed_at)
                    VALUES (%s, %s, %s, %s)
                """, ('extractor', 'failed', str(e), datetime.now()))
                self.db_conn.commit()
        finally:
            if self.db_conn:
                self.db_conn.close()

if __name__ == "__main__":
    extractor = WeatherExtractor()
    extractor.run_extraction()