from pydantic import BaseModel, field_validator, EmailStr
from typing import Optional
from datetime import date

FUNCTIONS = [
    "Director",
    "Director adjunct",
    "Contabil-șef",
    "Medic-șef / Șef secție medicală",
    "Șef serviciu social",
    "Șef gospodărie",
    "Șef depozit",
    "Șef serviciu",
    "Medic (diverse specializări)",
    "Medic psihiatru",
    "Medic terapeut",
    "Medic neurolog",
    "Medic cardiolog",
    "Asistent medical",
    "Asistent medical superior",
    "Felcer",
    "Kinetoterapeut",
    "Fizioterapeut",
    "Dietetician",
    "Asistent social",
    "Psiholog",
    "Lucrător social",
    "Instructor ergoterapie",
    "Pedagog social",
    "Contabil",
    "Economist",
    "Jurist",
    "Specialist resurse umane",
    "Specialist SSM",
    "Inginer",
    "Inginer IT",
    "Bucătar",
    "Bucătar-șef",
    "Îngrijitor",
    "Infirmier",
    "Spălătoreasă",
    "Paznic",
    "Șofer",
    "Muncitor auxiliar",
]

COUNTRY_CODES = {
    "MD": "+373",  # Moldova
    "RO": "+40",   # Romania
    "UA": "+380",  # Ukraine
    "RU": "+7",    # Russia
}

class User(BaseModel):
    username: str
    password: str

class EmployeeBase(BaseModel):
    cod_angajat: str
    idnp: str
    nume: str
    prenume: str
    titlu_functie: str
    sex: str
    data_nasterii: str
    varsta: int
    domiciliul: Optional[str] = None
    telefon: str
    email: Optional[EmailStr] = None
    data_angajarii: str
    observatii: Optional[str] = None

    @field_validator('idnp')
    @classmethod
    def validate_idnp(cls, v: str) -> str:
        if not v or len(v) != 13 or not v.isdigit():
            raise ValueError('IDNP-ul trebuie să conțină exact 13 cifre')
        if v[0] == '2' or v[:2] == '09':
            return v
        raise ValueError('IDNP-ul introdus nu are un format valid')

    @field_validator('titlu_functie')
    @classmethod
    def validate_titlu_functie(cls, v: str) -> str:
        if v not in FUNCTIONS:
            raise ValueError('Funcția selectată nu se regăsește în lista aprobată')
        return v

    @field_validator('sex')
    @classmethod
    def validate_sex(cls, v: str) -> str:
        if v not in ['M', 'F']:
            raise ValueError('Valoarea câmpului Sex este invalidă')
        return v

    @field_validator('telefon')
    @classmethod
    def validate_telefon(cls, v: str) -> str:
        if not v:
            raise ValueError('Numărul de telefon este obligatoriu')
        parts = v.split('-')
        if len(parts) != 2:
            raise ValueError('Formatul numărului de telefon este invalid')
        country_code, phone_number = parts
        if country_code not in COUNTRY_CODES:
            raise ValueError(f'Codul de țară selectat nu este acceptat')
        if not phone_number.isdigit():
            raise ValueError('Numărul de telefon poate conține doar cifre')
        return v

class EmployeeCreate(EmployeeBase):
    cod_angajat: str = ''
    varsta: int = 0

    @field_validator('data_nasterii')
    @classmethod
    def validate_data_nasterii(cls, v: str) -> str:
        try:
            birth_date = date.fromisoformat(v)
        except ValueError:
            raise ValueError('Data nașterii introdusă nu este validă')
        today = date.today()
        if birth_date > today:
            raise ValueError('Data nașterii nu poate fi o dată viitoare')
        min_birth = today.replace(year=today.year - 16)
        if birth_date > min_birth:
            raise ValueError('Angajatul trebuie să aibă minimum 16 ani')
        return v

class Employee(EmployeeBase):
    id: int
