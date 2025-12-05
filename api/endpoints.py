from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from core.database import get_db
from models import sql_models
import ml_engine # Import du moteur ML

router = APIRouter()

# --- Data Models (Pydantic) ---

class DataSource(BaseModel):
    id: str
    name: str
    type: str
    status: str
    last_update: datetime
    class Config:
        from_attributes = True

class City(BaseModel):
    id: str
    name: str
    risk_level: str
    risk_score: int
    last_update: datetime
    class Config:
        from_attributes = True

class Model(BaseModel):
    id: str
    name: str
    type: str
    city_id: str
    accuracy: float
    status: str
    last_update: datetime
    class Config:
        from_attributes = True

class Scenario(BaseModel):
    id: int
    name: str
    description: str
    risk_type: str
    severity: str
    impact_score: int
    created_at: datetime
    class Config:
        from_attributes = True

class User(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: int
    class Config:
        from_attributes = True

# --- Endpoints ---

@router.get("/dashboard")
async def get_dashboard_data(db: Session = Depends(get_db)):
    active_alerts = 3 # Mock pour l'instant
    monitored_cities = db.query(sql_models.City).count()
    models_prod = db.query(sql_models.PredictionModel).filter(sql_models.PredictionModel.status == "production").count()
    
    return {
        "kpis": {
            "active_alerts": active_alerts,
            "monitored_cities": monitored_cities,
            "models_in_production": models_prod
        },
        "timeline": [
            {"day": "Lundi", "risk": 10},
            {"day": "Mardi", "risk": 45},
            {"day": "Mercredi", "risk": 20},
            {"day": "Jeudi", "risk": 80},
            {"day": "Vendredi", "risk": 30},
            {"day": "Samedi", "risk": 15},
            {"day": "Dimanche", "risk": 5}
        ]
    }

@router.get("/cities", response_model=List[City])
async def get_cities(db: Session = Depends(get_db)):
    return db.query(sql_models.City).all()

@router.get("/cities/{city_id}", response_model=City)
async def get_city_detail(city_id: str, db: Session = Depends(get_db)):
    city = db.query(sql_models.City).filter(sql_models.City.id == city_id).first()
    if not city:
        raise HTTPException(status_code=404, detail="Ville non trouvée")
    return city

@router.get("/models", response_model=List[Model])
async def get_models(db: Session = Depends(get_db)):
    return db.query(sql_models.PredictionModel).all()

class ModelCreate(BaseModel):
    name: str
    risk_type: str
    city: str
    horizon: int

@router.post("/models")
async def create_model(model: ModelCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    import uuid
    new_id = f"m-{uuid.uuid4().hex[:6]}"
    
    # Création de l'entrée en BDD
    db_model = sql_models.PredictionModel(
        id=new_id,
        name=model.name,
        type=model.risk_type,
        city_id=model.city.lower(),
        accuracy=0.0, # Sera mis à jour après entraînement
        status="training",
        last_update=datetime.now()
    )
    db.add(db_model)
    db.commit()
    db.refresh(db_model)
    
    # Lancement de l'entraînement en arrière-plan
    background_tasks.add_task(train_model_task, new_id, model.risk_type, db)
    
    return db_model

def train_model_task(model_id: str, risk_type: str, db: Session):
    """Tâche d'arrière-plan pour entraîner le modèle sans bloquer l'API"""
    # Simulation d'un délai pour voir le statut "training"
    import time
    time.sleep(2) 
    
    # Appel au moteur ML
    accuracy = ml_engine.train_and_save_model(model_id, risk_type)
    
    # Mise à jour en base de données
    # Note: Il faut une nouvelle session car celle passée peut être fermée
    from core.database import SessionLocal
    db_session = SessionLocal()
    try:
        model = db_session.query(sql_models.PredictionModel).filter(sql_models.PredictionModel.id == model_id).first()
        if model:
            model.accuracy = round(accuracy * 100, 2)
            model.status = "production"
            model.last_update = datetime.now()
            db_session.commit()
    finally:
        db_session.close()

@router.post("/predict/{city_id}")
async def predict_risk(city_id: str, weather: dict, db: Session = Depends(get_db)):
    # Trouver un modèle actif pour cette ville
    model = db.query(sql_models.PredictionModel).filter(
        sql_models.PredictionModel.city_id == city_id,
        sql_models.PredictionModel.status == "production"
    ).first()
    
    if not model:
        # Fallback si pas de modèle : simulation basique
        return {"risk_score": 50, "source": "simulation_basique"}
        
    # Prédiction avec le moteur ML
    score = ml_engine.predict_risk(model.id, weather)
    return {"risk_score": score, "source": f"model_{model.name}"}

@router.get("/data-sources", response_model=List[DataSource])
async def get_data_sources(db: Session = Depends(get_db)):
    return db.query(sql_models.DataSource).all()

@router.post("/data-sources/upload")
async def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    import uuid
    new_id = f"d-{uuid.uuid4().hex[:6]}"
    new_source = sql_models.DataSource(
        id=new_id,
        name=file.filename,
        type="CSV" if file.filename.endswith('.csv') else "FILE",
        status="active",
        last_update=datetime.now()
    )
    db.add(new_source)
    db.commit()
    db.refresh(new_source)
    return {"filename": file.filename, "status": "success", "source": new_source}

@router.get("/scenarios", response_model=List[Scenario])
async def get_scenarios(db: Session = Depends(get_db)):
    return db.query(sql_models.Scenario).all()

@router.get("/users", response_model=List[User])
async def get_users(db: Session = Depends(get_db)):
    return db.query(sql_models.User).all()
