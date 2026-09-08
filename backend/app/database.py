from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

load_dotenv()

# For local development without MS SQL Server installed, we use SQLite to ensure the project runs.
# The user can switch to MS SQL Server by providing the correct connection string in .env
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./barani_hydraulics.db")

# Example MS SQL Server Express string using pyodbc:
# DATABASE_URL = "mssql+pyodbc://@localhost\\SQLEXPRESS/BaraniHydraulicsDB?driver=SQL+Server&Trusted_Connection=yes"

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def init_db():
    Base.metadata.create_all(bind=engine)
    # Ensure new columns exist on complaints and customers tables for existing databases
    with engine.connect() as conn:
        from sqlalchemy import text
        try:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN rejection_reason TEXT"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN rejected_engineer_ids VARCHAR(255)"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN reschedule_reason VARCHAR(255)"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE customers ADD COLUMN area VARCHAR(100)"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE customers ADD COLUMN pincode VARCHAR(20)"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN image_reference VARCHAR(500)"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN ai_detected_problem VARCHAR(255)"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN ai_detected_department VARCHAR(100)"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN ai_severity VARCHAR(50)"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN ai_confidence VARCHAR(50)"))
            conn.commit()
        except Exception:
            pass
        try:
            conn.execute(text("ALTER TABLE complaints ADD COLUMN ai_analysis_summary TEXT"))
            conn.commit()
        except Exception:
            pass

# Run database initialization
init_db()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
