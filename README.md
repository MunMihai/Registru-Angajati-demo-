# Registru Angajați

Aplicație web pentru gestiunea registrului de angajați, construită cu FastAPI, SQLite și Tailwind CSS.

## Structura proiectului

```
├── main.py              # Aplicația FastAPI și endpoint-urile API
├── config.py            # Configurații (bază de date, JWT, admin)
├── models.py            # Modele Pydantic cu validări
├── database.py          # Conexiunea la baza de date
├── auth.py              # Autentificare JWT și hashing parole
├── static/
│   └── index.html       # Interfața web (Tailwind CSS)
├── .env                 # Variabile de mediu (exclus din Git)
├── .env.example         # Template variabile de mediu
└── requirements.txt     # Dependențe Python
```

## Funcționalități

### Interfață
- Autentificare admin cu JWT
- Dashboard cu statistici: total angajați, vârstă medie, staj mediu, distribuție gen
- Tabel cu coloane: Nume, Prenume, Vârstă, Gen, Staj, Funcție, Telefon
- Căutare după Nume, Prenume, Funcție, Telefon (filtrare „conține")
- Sortare după Nume, Prenume, Vârstă, Staj
- Adăugare, editare, vizualizare și ștergere angajați


### Validări
- **IDNP**: exact 13 cifre, începe cu `2` sau `09`, unic în bază
- **Vârstă minimă**: angajatul trebuie să aibă minimum 16 ani
- **Data nașterii**: nu poate fi o dată viitoare
- **Data angajării**: angajatul trebuie să fi avut minimum 16 ani la data angajării
- **Telefon**: cod de țară (MD/RO/UA/RU) + număr numeric
- **Email**: format valid (opțional)
- **Titlul funcției**: selectat din nomenclator predefinit

### Câmpuri angajat
| Câmp              | Obs.                              |
|-------------------|-----------------------------------|
| Cod angajat       | Generat automat (ex: `CP04A0001`) |
| IDNP              | 13 cifre, unic                    |
| Nume, Prenume     | —                                 |
| Titlul funcției   | Dropdown nomenclator              |
| Sex               | M / F                             |
| Data nașterii     | Vârsta calculată automat          |
| Domiciliul        | Opțional                          |
| Telefon           | Cod țară + număr                  | 
| Email             | Opțional, validat                 |
| Data angajării    | Stajul calculat automat           |
| Observații        | Opțional                          |

## Instalare și rulare

1. Instalează dependențele:
   ```bash
   pip install -r requirements.txt
   ```

2. Configurează variabilele de mediu — copiază template-ul și editează:
   ```bash
   cp .env.example .env
   ```

3. Pornește aplicația:
   ```bash
   python main.py
   ```

4. Accesează interfața la [http://localhost:5000/static/index.html]

## Configurare `.env`

```env
SECRET_KEY=<cheie-secreta-lunga-pentru-jwt>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
DATABASE_URL=sqlite:///./employees.db
ADMIN_USERNAME=<utilizator-admin>
ADMIN_PASSWORD=<parola-admin>
```
## Credențiale de testare

Pentru testarea aplicației, poate fi utilizat următorul cont:

| Câmp | Valoare |
|---|---|
| Utilizator | `admin` |
| Parolă | `admin123` |

> Credențialele admin sunt create automat la primul start dacă utilizatorul nu există în bază.
> Aplicația nu pornește dacă `SECRET_KEY`, `ADMIN_USERNAME` sau `ADMIN_PASSWORD` lipsesc din `.env`.

## API Endpoints

Toate endpoint-urile `/employees` necesită header `Authorization: Bearer <token>`.

| Metodă | Endpoint | Descriere |
|---|---|---|
| `POST` | `/token` | Autentificare, returnează JWT |
| `GET` | `/employees` | Listă angajați |
| `POST` | `/employees` | Creare angajat |
| `GET` | `/employees/{id}` | Detalii angajat |
| `PUT` | `/employees/{id}` | Actualizare angajat |
| `DELETE` | `/employees/{id}` | Ștergere angajat |
| `GET` | `/config/functions` | Nomenclator funcții |
| `GET` | `/config/country-codes` | Coduri de țară telefon |
