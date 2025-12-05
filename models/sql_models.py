from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from core.database import Base

class City(Base):
    __tablename__ = "cities"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    risk_level = Column(String)
    risk_score = Column(Integer)
    last_update = Column(DateTime, default=datetime.now)

class PredictionModel(Base):
    __tablename__ = "models"

    id = Column(String, primary_key=True, index=True)
    name = Column(String)
    type = Column(String)
    city_id = Column(String, ForeignKey("cities.id"))
    accuracy = Column(Float)
    status = Column(String)
    last_update = Column(DateTime, default=datetime.now)

class DataSource(Base):
    __tablename__ = "data_sources"

    id = Column(String, primary_key=True, index=True)
    name = Column(String)
    type = Column(String)
    status = Column(String)
    last_update = Column(DateTime, default=datetime.now)

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    condition = Column(String)
    channels = Column(String) # Stocké comme string séparé par des virgules
    status = Column(String)

class Scenario(Base):
    __tablename__ = "scenarios"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    description = Column(String)
    risk_type = Column(String)
    severity = Column(String)
    impact_score = Column(Integer)
    created_at = Column(DateTime, default=datetime.now)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    full_name = Column(String)
    role = Column(String)
    is_active = Column(Integer, default=1)
