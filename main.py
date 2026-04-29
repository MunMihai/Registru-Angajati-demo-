from fastapi import FastAPI, HTTPException, Depends, status, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from typing import List
from datetime import datetime, timedelta
import sqlite3
from config import DATABASE, ADMIN_USERNAME, ADMIN_PASSWORD
from models import User, Employee, EmployeeCreate, FUNCTIONS, COUNTRY_CODES
from database import get_db
from auth import pwd_context, get_password_hash, authenticate_user, create_access_token, get_current_user, ACCESS_TOKEN_EXPIRE_MINUTES

def generate_cod_angajat(db: sqlite3.Connection):
    # Generare cod unic: CP04A + număr secvențial bazat pe MAX id
    row = db.execute("SELECT MAX(id) FROM employees").fetchone()[0]
    next_num = (row or 0) + 1
    return f"CP04A{str(next_num).zfill(4)}"

def calculate_age(birth_date_str: str) -> int:
    birth_date = datetime.strptime(birth_date_str, "%Y-%m-%d")
    today = datetime.today()
    age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
    return age

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    conn = sqlite3.connect(DATABASE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cod_angajat TEXT UNIQUE NOT NULL,
            idnp TEXT UNIQUE NOT NULL,
            nume TEXT NOT NULL,
            prenume TEXT NOT NULL,
            titlu_functie TEXT NOT NULL,
            sex TEXT NOT NULL,
            data_nasterii TEXT NOT NULL,
            varsta INTEGER,
            domiciliul TEXT,
            telefon TEXT,
            email TEXT,
            data_angajarii TEXT NOT NULL,
            observatii TEXT
        )
    """)
    # Create default admin user
    admin_exists = conn.execute("SELECT * FROM users WHERE username = ?", (ADMIN_USERNAME,)).fetchone()
    if not admin_exists:
        admin_hash = get_password_hash(ADMIN_PASSWORD)
        conn.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (ADMIN_USERNAME, admin_hash))
    conn.commit()
    conn.close()
    yield
    # Shutdown
    pass

app = FastAPI(title="Employee Registry", description="CRUD API for employee management with admin authentication", lifespan=lifespan)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    errors = exc.errors()
    print("=== 422 Validation Error ===")
    for e in errors:
        print(f"  Field: {e.get('loc')} | Error: {e.get('msg')} | Input: {e.get('input')}")
    messages = [f"{' -> '.join(str(l) for l in e['loc'])}: {e['msg']}" for e in errors]
    return JSONResponse(status_code=422, content={"detail": messages})

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5000",  # FastAPI server
        "http://127.0.0.1:5000",  # Alternative localhost
        "http://localhost:5500",  # VS Code Live Server (portul implicit)
        "http://127.0.0.1:5500",  # Varianta alternativa a aceluiasi server
        "null",                   # Fisier deschis direct din sistem de fisiere
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
app.mount("/static", StaticFiles(directory="static"), name="static")
@app.get("/")
def serve_frontend():
    return FileResponse("static/index.html")

@app.get("/health")
@app.head("/health")
def health_check():
    return {"status": "ok"}

@app.post("/token", response_model=dict)
def login(user: User, db: sqlite3.Connection = Depends(get_db)):
    db_user = authenticate_user(user.username, user.password, db)
    if not db_user:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": db_user["username"]}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/employees", response_model=List[Employee])
def read_employees(skip: int = 0, limit: int = 100, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    employees = db.execute("SELECT * FROM employees LIMIT ? OFFSET ?", (limit, skip)).fetchall()
    return [dict(emp) for emp in employees]

@app.post("/employees", response_model=Employee)
def create_employee(employee: EmployeeCreate, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    # Verifică dacă IDNP este deja utilizat
    existing = db.execute("SELECT id FROM employees WHERE idnp = ?", (employee.idnp,)).fetchone()
    if existing:
        raise HTTPException(status_code=400, detail="IDNP-ul este deja înregistrat")
    
    cod_angajat = generate_cod_angajat(db)
    varsta = calculate_age(employee.data_nasterii)
    cursor = db.execute(
        "INSERT INTO employees (cod_angajat, idnp, nume, prenume, titlu_functie, sex, data_nasterii, varsta, domiciliul, telefon, email, data_angajarii, observatii) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (cod_angajat, employee.idnp, employee.nume, employee.prenume, employee.titlu_functie, employee.sex, employee.data_nasterii, varsta, employee.domiciliul, employee.telefon, employee.email, employee.data_angajarii, employee.observatii)
    )
    db.commit()
    new_employee = db.execute("SELECT * FROM employees WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return dict(new_employee)

@app.get("/employees/{employee_id}", response_model=Employee)
def read_employee(employee_id: int, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    employee = db.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return dict(employee)

@app.put("/employees/{employee_id}", response_model=Employee)
def update_employee(employee_id: int, employee: EmployeeCreate, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    # Verifică dacă angajatul există
    existing_employee = db.execute("SELECT idnp FROM employees WHERE id = ?", (employee_id,)).fetchone()
    if not existing_employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Verifică dacă IDNP-ul nou este deja utilizat de alt angajat
    if employee.idnp != existing_employee["idnp"]:
        existing_idnp = db.execute("SELECT id FROM employees WHERE idnp = ?", (employee.idnp,)).fetchone()
        if existing_idnp:
            raise HTTPException(status_code=400, detail="IDNP-ul este deja înregistrat")
    
    varsta = calculate_age(employee.data_nasterii)
    db.execute(
        "UPDATE employees SET idnp = ?, nume = ?, prenume = ?, titlu_functie = ?, sex = ?, data_nasterii = ?, varsta = ?, domiciliul = ?, telefon = ?, email = ?, data_angajarii = ?, observatii = ? WHERE id = ?",
        (employee.idnp, employee.nume, employee.prenume, employee.titlu_functie, employee.sex, employee.data_nasterii, varsta, employee.domiciliul, employee.telefon, employee.email, employee.data_angajarii, employee.observatii, employee_id)
    )
    db.commit()
    updated_employee = db.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
    if updated_employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return dict(updated_employee)

@app.delete("/employees/{employee_id}")
def delete_employee(employee_id: int, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    existing = db.execute("SELECT id FROM employees WHERE id = ?", (employee_id,)).fetchone()
    if not existing:
        raise HTTPException(status_code=404, detail="Employee not found")
    db.execute("DELETE FROM employees WHERE id = ?", (employee_id,))
    db.commit()
    return {"message": "Employee deleted"}

@app.get("/config/functions")
def get_functions():
    return {"functions": FUNCTIONS}

@app.get("/config/country-codes")
def get_country_codes():
    return {"country_codes": COUNTRY_CODES}

if __name__ == "__main__":
    import uvicorn
    import os
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", 5000)))