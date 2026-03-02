"""
Script d'exploration de la base de données PostgreSQL pour les données du marché de l'électricité et du gaz.

Ce script se connecte à la base de données et fournit:
- Liste de toutes les tables
- Structure de chaque table (colonnes, types de données)
- Nombre de lignes par table
- Exemples de données
- Relations entre les tables (clés étrangères)

Les résultats sont affichés dans le terminal ET sauvegardés dans database_analysis.txt
"""

import psycopg2
from psycopg2 import sql
import pandas as pd
from datetime import datetime
import json
import sys

# Configuration de la connexion
DB_CONFIG = {
    'host': 'metro.proxy.rlwy.net',
    'port': 54971,
    'database': 'railway',
    'user': 'postgres',
    'password': 'VdTblDajAFbQWRLokayLqQXvbpUahpFN'
}

class OutputLogger:
    """Classe pour écrire à la fois sur stdout et dans un fichier."""
    def __init__(self, filename):
        self.terminal = sys.stdout
        self.log = open(filename, "w", encoding='utf-8')
    
    def write(self, message):
        self.terminal.write(message)
        self.log.write(message)
    
    def flush(self):
        self.terminal.flush()
        self.log.flush()
    
    def close(self):
        self.log.close()

def connect_db():
    """Établit une connexion à la base de données PostgreSQL."""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✓ Connexion à la base de données établie avec succès!")
        return conn
    except Exception as e:
        print(f"✗ Erreur de connexion: {e}")
        return None

def get_all_tables(conn):
    """Récupère la liste de toutes les tables dans la base de données."""
    query = """
    SELECT table_schema, table_name
    FROM information_schema.tables
    WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
    ORDER BY table_schema, table_name;
    """
    df = pd.read_sql(query, conn)
    return df

def get_table_structure(conn, schema, table_name):
    """Récupère la structure d'une table (colonnes, types, contraintes)."""
    query = """
    SELECT 
        column_name,
        data_type,
        character_maximum_length,
        is_nullable,
        column_default
    FROM information_schema.columns
    WHERE table_schema = %s AND table_name = %s
    ORDER BY ordinal_position;
    """
    df = pd.read_sql(query, conn, params=(schema, table_name))
    return df

def get_table_row_count(conn, schema, table_name):
    """Compte le nombre de lignes dans une table."""
    try:
        query = sql.SQL("SELECT COUNT(*) FROM {}.{}").format(
            sql.Identifier(schema),
            sql.Identifier(table_name)
        )
        cursor = conn.cursor()
        cursor.execute(query)
        count = cursor.fetchone()[0]
        cursor.close()
        return count
    except Exception as e:
        return f"Erreur: {e}"

def get_sample_data(conn, schema, table_name, limit=5):
    """Récupère un échantillon de données d'une table."""
    try:
        query = sql.SQL("SELECT * FROM {}.{} LIMIT {}").format(
            sql.Identifier(schema),
            sql.Identifier(table_name),
            sql.Literal(limit)
        )
        df = pd.read_sql(query, conn)
        return df
    except Exception as e:
        return f"Erreur: {e}"

def get_foreign_keys(conn, schema, table_name):
    """Récupère les clés étrangères d'une table."""
    query = """
    SELECT
        kcu.column_name,
        ccu.table_schema AS foreign_table_schema,
        ccu.table_name AS foreign_table_name,
        ccu.column_name AS foreign_column_name
    FROM information_schema.table_constraints AS tc
    JOIN information_schema.key_column_usage AS kcu
        ON tc.constraint_name = kcu.constraint_name
        AND tc.table_schema = kcu.table_schema
    JOIN information_schema.constraint_column_usage AS ccu
        ON ccu.constraint_name = tc.constraint_name
        AND ccu.table_schema = tc.table_schema
    WHERE tc.constraint_type = 'FOREIGN KEY'
        AND tc.table_schema = %s
        AND tc.table_name = %s;
    """
    df = pd.read_sql(query, conn, params=(schema, table_name))
    return df

def get_primary_keys(conn, schema, table_name):
    """Récupère les clés primaires d'une table."""
    query = """
    SELECT kcu.column_name
    FROM information_schema.table_constraints tc
    JOIN information_schema.key_column_usage kcu
        ON tc.constraint_name = kcu.constraint_name
        AND tc.table_schema = kcu.table_schema
    WHERE tc.constraint_type = 'PRIMARY KEY'
        AND tc.table_schema = %s
        AND tc.table_name = %s;
    """
    df = pd.read_sql(query, conn, params=(schema, table_name))
    return df

def explore_database():
    """Fonction principale pour explorer la base de données."""
    # Rediriger la sortie vers un fichier ET le terminal
    output_logger = OutputLogger('database_analysis.txt')
    sys.stdout = output_logger
    
    try:
        conn = connect_db()
        if not conn:
            return
        
        print("\n" + "="*80)
        print("EXPLORATION DE LA BASE DE DONNÉES - MARCHÉ ÉLECTRICITÉ & GAZ")
        print("="*80)
        
        # Récupérer toutes les tables
        tables_df = get_all_tables(conn)
        print(f"\n📊 Nombre total de tables: {len(tables_df)}")
        print("\nListe des tables:")
        print(tables_df.to_string(index=False))
        
        # Explorer chaque table
        print("\n" + "="*80)
        print("DÉTAILS DES TABLES")
        print("="*80)
        
        for idx, row in tables_df.iterrows():
            schema = row['table_schema']
            table_name = row['table_name']
            
            print(f"\n{'─'*80}")
            print(f"📋 Table: {schema}.{table_name}")
            print(f"{'─'*80}")
            
            # Nombre de lignes
            row_count = get_table_row_count(conn, schema, table_name)
            print(f"\n  Nombre de lignes: {row_count:,}" if isinstance(row_count, int) else f"\n  {row_count}")
            
            # Clés primaires
            pk_df = get_primary_keys(conn, schema, table_name)
            if not pk_df.empty:
                print(f"\n  🔑 Clés primaires: {', '.join(pk_df['column_name'].tolist())}")
            
            # Structure de la table
            structure_df = get_table_structure(conn, schema, table_name)
            print(f"\n  📐 Structure ({len(structure_df)} colonnes):")
            for _, col in structure_df.iterrows():
                nullable = "NULL" if col['is_nullable'] == 'YES' else "NOT NULL"
                col_type = col['data_type']
                if col['character_maximum_length']:
                    col_type += f"({col['character_maximum_length']})"
                default = f" DEFAULT {col['column_default']}" if col['column_default'] else ""
                print(f"    • {col['column_name']:<30} {col_type:<20} {nullable}{default}")
            
            # Clés étrangères
            fk_df = get_foreign_keys(conn, schema, table_name)
            if not fk_df.empty:
                print(f"\n  🔗 Clés étrangères:")
                for _, fk in fk_df.iterrows():
                    print(f"    • {fk['column_name']} → {fk['foreign_table_schema']}.{fk['foreign_table_name']}.{fk['foreign_column_name']}")
            
            # Échantillon de données
            sample_df = get_sample_data(conn, schema, table_name, limit=3)
            if isinstance(sample_df, pd.DataFrame) and not sample_df.empty:
                print(f"\n  📝 Échantillon de données (3 premières lignes):")
                # Limiter l'affichage pour éviter les lignes trop longues
                with pd.option_context('display.max_columns', 10, 'display.width', 120, 'display.max_colwidth', 30):
                    print("  " + "\n  ".join(sample_df.to_string(index=False).split('\n')))
            elif isinstance(sample_df, pd.DataFrame):
                print(f"\n  ℹ️  Table vide")
        
        # Fermer la connexion
        conn.close()
        print("\n" + "="*80)
        print(f"✓ Exploration terminée - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80)
        print(f"\n📄 Résultats sauvegardés dans: database_analysis.txt")
        
    finally:
        # Restaurer stdout et fermer le fichier
        sys.stdout = output_logger.terminal
        output_logger.close()
        print("\n✓ Analyse terminée! Résultats sauvegardés dans database_analysis.txt")

if __name__ == "__main__":
    explore_database()
