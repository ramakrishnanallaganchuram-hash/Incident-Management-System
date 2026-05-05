from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class WorkItem(Base):
    __tablename__ = 'work_items'

    id = Column(Integer, primary_key=True)
    component_id = Column(String, nullable=False)
    status = Column(String, nullable=False, default='OPEN')  # OPEN, INVESTIGATING, RESOLVED, CLOSED
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    rca_id = Column(Integer, ForeignKey('rcas.id'), nullable=True)

    # rca = relationship("RCA", back_populates="work_item")

class RCA(Base):
    __tablename__ = 'rcas'

    id = Column(Integer, primary_key=True)
    work_item_id = Column(Integer, ForeignKey('work_items.id'), nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    root_cause_category = Column(String, nullable=False)
    fix_applied = Column(Text, nullable=False)
    prevention_steps = Column(Text, nullable=False)
    mttr = Column(Float, nullable=True)  # in seconds

    # work_item = relationship("WorkItem", back_populates="rca")