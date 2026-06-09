#!/usr/bin/env python3
# seed.py - Version corrigée
import os
import csv
import json
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        port=os.getenv('DB_PORT', '5432'),
        dbname=os.getenv('DB_NAME', 'weather_madagascar'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', '')
    )

def load_regions(conn):
    """Charge les régions de Madagascar"""
    regions_path = 'airflow/static_data/regions_madagascar.csv'
    if not os.path.exists(regions_path):
        print(f"Fichier non trouvé: {regions_path}")
        return
    
    with open(regions_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        regions = [(row['id'], row['nom'], row['chef_lieu']) 
                   for row in reader]
    
    with conn.cursor() as cur:
        execute_values(cur, """
            INSERT INTO regions (id, nom, chef_lieu) 
            VALUES %s 
            ON CONFLICT (id) DO UPDATE 
            SET nom = EXCLUDED.nom, chef_lieu = EXCLUDED.chef_lieu
        """, regions)
    conn.commit()
    print(f"✓ {len(regions)} régions chargées")

def load_climate_types(conn):
    """Charge les types de climat"""
    climate_path = 'airflow/static_data/climate_types.txt'
    if not os.path.exists(climate_path):
        print(f"Fichier non trouvé: {climate_path}")
        return
    
    with open(climate_path, 'r', encoding='utf-8') as f:
        climates = [(i+1, line.strip()) 
                    for i, line in enumerate(f.readlines()) if line.strip()]
    
    with conn.cursor() as cur:
        execute_values(cur, """
            INSERT INTO climate_types (id, nom, description) 
            VALUES %s 
            ON CONFLICT (id) DO UPDATE 
            SET nom = EXCLUDED.nom
        """, [(c[0], c[1], f"Climat {c[1]}") for c in climates])
    conn.commit()
    print(f"✓ {len(climates)} types de climat chargés")

def load_weather_locations(conn):
    """Charge les stations météo"""
    locations_path = 'airflow/static_data/weather_locations.csv'
    if not os.path.exists(locations_path):
        print(f"Fichier non trouvé: {locations_path}")
        return
    
    with open(locations_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        locations = [(row['id'], row['nom'], row['latitude'], 
                      row['longitude'], row['region_id']) for row in reader]
    
    with conn.cursor() as cur:
        execute_values(cur, """
            INSERT INTO weather_locations (id, nom, latitude, longitude, region_id) 
            VALUES %s 
            ON CONFLICT (id) DO UPDATE 
            SET nom = EXCLUDED.nom, latitude = EXCLUDED.latitude, 
                longitude = EXCLUDED.longitude, region_id = EXCLUDED.region_id
        """, locations)
    conn.commit()
    print(f"✓ {len(locations)} stations météo chargées")

def load_alert_thresholds(conn):
    """Charge les seuils d'alerte"""
    thresholds_path = 'airflow/static_data/weather_thresholds.json'
    if not os.path.exists(thresholds_path):
        print(f"Fichier non trouvé: {thresholds_path}")
        return
    
    with open(thresholds_path, 'r', encoding='utf-8') as f:
        thresholds = json.load(f)
    
    with conn.cursor() as cur:
        for threshold in thresholds.get('thresholds', []):
            cur.execute("""
                INSERT INTO weather_thresholds 
                (variable, min_value, max_value, alert_level, message, region_id) 
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (variable, region_id) DO UPDATE 
                SET min_value = EXCLUDED.min_value, 
                    max_value = EXCLUDED.max_value,
                    alert_level = EXCLUDED.alert_level,
                    message = EXCLUDED.message
            """, (
                threshold['variable'],
                threshold.get('min_value'),
                threshold.get('max_value'),
                threshold.get('alert_level', 'warning'),
                threshold.get('message', ''),
                threshold.get('region_id')
            ))
    conn.commit()
    print(f"✓ {len(thresholds.get('thresholds', []))} seuils d'alerte chargés")

def main():
    print("🚀 Initialisation de la base de données météo Madagascar")
    
    try:
        conn = get_db_connection()
        print("✓ Connexion PostgreSQL établie")
        
        # Charger d'abord le schéma SQL
        schema_path = 'airflow/static_data/schema.sql'
        if os.path.exists(schema_path):
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            with conn.cursor() as cur:
                cur.execute(schema_sql)
            conn.commit()
            print("✓ Schéma SQL chargé")
        
        # Charger les données statiques
        load_regions(conn)
        load_climate_types(conn)
        load_weather_locations(conn)
        load_alert_thresholds(conn)
        
        print("\n✅ Seed terminé avec succès!")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return 1
    finally:
        if conn:
            conn.close()
    
    return 0

if __name__ == "__main__":
    exit(main())