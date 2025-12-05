import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, mean_squared_error
import joblib
import os
from datetime import datetime, timedelta

# Chemin de sauvegarde des modèles
MODEL_DIR = "saved_models"
DATA_DIR = "data"

def load_data(risk_type, n_samples=1000):
    """
    Tente de charger des données réelles (CSV) depuis le dossier /data.
    Si aucun fichier n'est trouvé ou si les colonnes ne correspondent pas,
    génère des données synthétiques.
    """
    # Chercher un fichier CSV dans le dossier data
    csv_file = None
    if os.path.exists(DATA_DIR):
        for file in os.listdir(DATA_DIR):
            if file.endswith(".csv"):
                csv_file = os.path.join(DATA_DIR, file)
                break
    
    if csv_file:
        print(f"Fichier de données trouvé : {csv_file}")
        try:
            df = pd.read_csv(csv_file)
            print("Colonnes disponibles :", df.columns.tolist())
            
            # Adaptation basique pour le dataset Kaggle "Morocco Rainfall"
            # On cherche des colonnes qui ressemblent à de la pluie
            rain_col = next((col for col in df.columns if 'rain' in col.lower() or 'pluie' in col.lower() or 'precipitation' in col.lower()), None)
            
            if rain_col:
                print(f"Utilisation de la colonne '{rain_col}' pour les précipitations.")
                # On garde les vraies données de pluie
                real_precip = df[rain_col].fillna(0).values
                
                # Si on a plus de données réelles que n_samples, on échantillonne
                if len(real_precip) > n_samples:
                    real_precip = np.random.choice(real_precip, n_samples)
                else:
                    # Sinon on répète ou on complète
                    real_precip = np.resize(real_precip, n_samples)
                
                # On génère le reste des variables (car le dataset Kaggle n'a probablement que la pluie)
                # pour garder le modèle multi-variable fonctionnel
                df_hybrid = generate_mock_data(risk_type, n_samples)
                df_hybrid['precipitation'] = real_precip
                
                # Recalcul du risque avec la vraie pluie
                if risk_type == "Inondation":
                    df_hybrid['risk_score'] = (
                        (df_hybrid['precipitation'] * 0.8) +  # Poids accru pour la vraie pluie
                        (df_hybrid['soil_moisture'] * 0.2)
                    )
                    # Normalisation
                    df_hybrid['risk_score'] = (df_hybrid['risk_score'] - df_hybrid['risk_score'].min()) / (df_hybrid['risk_score'].max() - df_hybrid['risk_score'].min()) * 100
                    df_hybrid['target'] = (df_hybrid['risk_score'] > 70).astype(int)
                
                return df_hybrid
            else:
                print("Pas de colonne 'pluie' identifiée. Utilisation des données synthétiques.")
        except Exception as e:
            print(f"Erreur lors de la lecture du CSV : {e}")

    print("Aucune donnée réelle exploitable. Génération de données synthétiques.")
    return generate_mock_data(risk_type, n_samples)

def generate_mock_data(risk_type, n_samples=1000):
    """
    Génère des données synthétiques réalistes pour l'entraînement
    """
    np.random.seed(42)
    dates = [datetime.now() - timedelta(days=x) for x in range(n_samples)]
    
    data = {
        'temperature': np.random.normal(25, 5, n_samples),
        'humidity': np.random.normal(60, 15, n_samples),
        'precipitation': np.random.exponential(2, n_samples), # Pluie en mm
        'wind_speed': np.random.normal(15, 10, n_samples),
        'soil_moisture': np.random.normal(30, 10, n_samples)
    }
    
    df = pd.DataFrame(data)
    
    # Création de la cible (Target) en fonction du type de risque
    if risk_type == "Inondation":
        # Logique : Forte pluie + sol saturé = Inondation
        df['risk_score'] = (
            (df['precipitation'] * 0.6) + 
            (df['soil_moisture'] * 0.3) + 
            (df['humidity'] * 0.1)
        )
        # Normalisation 0-100
        df['risk_score'] = (df['risk_score'] - df['risk_score'].min()) / (df['risk_score'].max() - df['risk_score'].min()) * 100
        df['target'] = (df['risk_score'] > 75).astype(int) # 1 si risque élevé
        
    elif risk_type == "Vague de chaleur":
        # Logique : Température élevée + vent faible
        df['risk_score'] = df['temperature'] * 2 + (100 - df['humidity']) * 0.5
        df['risk_score'] = (df['risk_score'] - df['risk_score'].min()) / (df['risk_score'].max() - df['risk_score'].min()) * 100
        df['target'] = (df['temperature'] > 35).astype(int)
        
    else:
        # Défaut
        df['target'] = np.random.randint(0, 2, n_samples)
        
    return df

def train_and_save_model(model_id, risk_type):
    """
    Entraîne un modèle ML et le sauvegarde
    """
    print(f"Training model {model_id} for {risk_type}...")
    
    # 1. Chargement des données (Réelles ou Mock)
    df = load_data(risk_type)
    
    X = df[['temperature', 'humidity', 'precipitation', 'wind_speed', 'soil_moisture']]
    y = df['target']
    
    # 2. Split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # 3. Entraînement (Random Forest est robuste et polyvalent)
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    
    # 4. Évaluation
    predictions = model.predict(X_test)
    accuracy = accuracy_score(y_test, predictions)
    
    # 5. Sauvegarde
    if not os.path.exists(MODEL_DIR):
        os.makedirs(MODEL_DIR)
        
    model_path = os.path.join(MODEL_DIR, f"{model_id}.joblib")
    joblib.dump(model, model_path)
    
    print(f"Model saved to {model_path} with accuracy {accuracy:.2f}")
    return accuracy

def predict_risk(model_id, weather_data):
    """
    Fait une prédiction avec un modèle sauvegardé
    weather_data: dict {'temperature': 30, ...}
    """
    model_path = os.path.join(MODEL_DIR, f"{model_id}.joblib")
    
    if not os.path.exists(model_path):
        return None
        
    model = joblib.load(model_path)
    
    # Préparation des features (ordre important)
    features = [[
        weather_data.get('temperature', 25),
        weather_data.get('humidity', 50),
        weather_data.get('precipitation', 0),
        weather_data.get('wind_speed', 10),
        weather_data.get('soil_moisture', 30)
    ]]
    
    probability = model.predict_proba(features)[0][1] # Proba de la classe 1 (Risque)
    return probability * 100 # Retourne un score sur 100
