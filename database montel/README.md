# Database Montel - Exploration

Ce dossier contient les scripts pour comprendre et explorer la base de données PostgreSQL contenant les données du marché de l'électricité et du gaz.

## 📋 Contenu

- **explore_database.py**: Script principal d'exploration de la base de données
- **requirements.txt**: Dépendances Python nécessaires

## 🔧 Installation

1. Installer les dépendances:
```bash
pip install -r requirements.txt
```

## 🚀 Utilisation

Exécuter le script d'exploration:
```bash
python explore_database.py
```

## 📊 Ce que le script analyse

Le script `explore_database.py` fournit une analyse complète de la base de données:

1. **Liste des tables** - Toutes les tables présentes dans la base de données
2. **Structure des tables** - Colonnes, types de données, contraintes
3. **Nombre de lignes** - Pour chaque table
4. **Clés primaires** - Identifiants uniques
5. **Clés étrangères** - Relations entre les tables
6. **Échantillons de données** - Premières lignes de chaque table

## 🔐 Connexion

Le script se connecte à:
- Host: metro.proxy.rlwy.net
- Port: 54971
- Database: railway
- User: postgres

Les identifiants sont inclus dans le script (à sécuriser pour la production).

## ⚠️ Note de sécurité

Pour un environnement de production, il est recommandé de:
- Utiliser des variables d'environnement pour les identifiants
- Ne pas commiter les identifiants dans le code source
- Utiliser un fichier `.env` (voir exemple ci-dessous)

### Exemple .env (optionnel)
```env
DB_HOST=metro.proxy.rlwy.net
DB_PORT=54971
DB_NAME=railway
DB_USER=postgres
DB_PASSWORD=VdTblDajAFbQWRLokayLqQXvbpUahpFN
```
