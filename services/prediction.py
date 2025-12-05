import random

def predict_flood_risk(city_id: str, horizon_hours: int):
    """
    Fonction placeholder pour la prédiction de risque d'inondation.
    À remplacer par un appel au modèle ML réel.
    """
    # Simulation d'une probabilité
    risk_probability = random.uniform(0, 100)
    
    risk_level = "FAIBLE"
    if risk_probability > 70:
        risk_level = "ÉLEVÉ"
    elif risk_probability > 30:
        risk_level = "MODÉRÉ"
        
    return {
        "city_id": city_id,
        "horizon": horizon_hours,
        "probability": round(risk_probability, 2),
        "level": risk_level
    }
