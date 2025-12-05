from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.database import engine, Base, SessionLocal
from models import sql_models
from datetime import datetime

# Création des tables
Base.metadata.create_all(bind=engine)

# Initialisation des données de test si la base est vide
def init_db():
    db = SessionLocal()
    if db.query(sql_models.City).count() == 0:
        cities = [
            sql_models.City(id="casablanca", name="Casablanca", risk_level="ÉLEVÉ", risk_score=85, last_update=datetime.now()),
            sql_models.City(id="marrakech", name="Marrakech", risk_level="MODÉRÉ", risk_score=45, last_update=datetime.now()),
            sql_models.City(id="fes", name="Fès", risk_level="FAIBLE", risk_score=15, last_update=datetime.now()),
            sql_models.City(id="agadir", name="Agadir", risk_level="FAIBLE", risk_score=10, last_update=datetime.now()),
        ]
        db.add_all(cities)
        
        models = [
            sql_models.PredictionModel(id="m1", name="Inondation Casa Nord", type="Inondation", city_id="casablanca", accuracy=94.5, status="production", last_update=datetime.now()),
            sql_models.PredictionModel(id="m2", name="Chaleur Marrakech", type="Vague de chaleur", city_id="marrakech", accuracy=88.2, status="production", last_update=datetime.now()),
        ]
        db.add_all(models)

        scenarios = [
            sql_models.Scenario(name="Crue Oued Bouskoura", description="Débordement suite à pluies centennales", risk_type="Inondation", severity="Critique", impact_score=95),
            sql_models.Scenario(name="Canicule Juillet 2025", description="Température > 45°C pendant 5 jours", risk_type="Vague de chaleur", severity="Élevé", impact_score=80),
        ]
        db.add_all(scenarios)

        users = [
            sql_models.User(email="admin@catds.ma", full_name="Administrateur Système", role="admin"),
            sql_models.User(email="analyste@catds.ma", full_name="Karim Bennani", role="analyst"),
        ]
        db.add_all(users)

        db.commit()
    db.close()

init_db()

app = FastAPI(
    title="CatDS API",
    description="API pour la plateforme de résilience urbaine CatDS",
    version="0.1.0",
)

# Configuration CORS
origins = [
    "http://localhost:3000",  # Frontend Next.js
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Bienvenue sur l'API CatDS"}

@app.get("/health")
def health_check():
    return {"status": "ok"}

# Import des routes
from api import endpoints
app.include_router(endpoints.router, prefix="/api")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
