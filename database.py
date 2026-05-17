from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from config import get_settings

settings = get_settings()

# Database configuration
DATABASE_URL = settings.DATABASE_URL
# For PostgreSQL, it would be something like: "postgresql://user:password@host:port/dbname"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Platform(Base):
    __tablename__ = "platforms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    base_url = Column(String)
    api_url = Column(String)

    products = relationship("Product", back_populates="platform")

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    marketplace_product_id = Column(String, unique=True, index=True)
    platform_id = Column(Integer, ForeignKey("platforms.id"))
    name = Column(String)
    category = Column(String)
    category_id = Column(Integer)
    city = Column(String)
    status = Column(String)
    brand = Column(String)
    posted_date = Column(DateTime, default=datetime.utcnow)
    url = Column(String)
    image_url = Column(String)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    platform = relationship("Platform", back_populates="products")
    price_history = relationship("PriceHistory", back_populates="product", cascade="all, delete-orphan")

class PriceHistory(Base):
    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    price = Column(Integer)
    price_label = Column(String)
    recorded_date = Column(DateTime, default=datetime.utcnow)

    product = relationship("Product", back_populates="price_history")

def init_db():
    Base.metadata.create_all(bind=engine)

if __name__ == "__main__":
    init_db()
    print("Database initialized and models created.")