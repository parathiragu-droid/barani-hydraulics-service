from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.routers import auth, chatbot, engineers, admin, complaints

# Create database tables
Base.metadata.create_all(bind=engine)

# Auto-seed database if empty
try:
    from seed import seed_data
    seed_data(reset=False)
except Exception as e:
    print(f"Auto-seeding check skipped/failed: {e}")

app = FastAPI(title="Barani Hydraulics Service API")

# Configure CORS for frontend access (supporting all local development ports and loopback origins)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",
        "http://localhost:5176",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://127.0.0.1:5175",
        "http://127.0.0.1:5176",
        "http://127.0.0.1:3000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



import os
from fastapi.staticfiles import StaticFiles

# Ensure uploads directory exists
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(chatbot.router, prefix="/api/chatbot", tags=["chatbot"])
app.include_router(complaints.router, prefix="/api/complaints", tags=["complaints"])
app.include_router(engineers.router, prefix="/api/engineers", tags=["engineers"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])

@app.get("/")
def read_root():
    return {"message": "Barani Hydraulics Service API is running"}
