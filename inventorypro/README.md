# InventoryPro

## გაშვება
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # fill in DB_* and SECRET_KEY
alembic revision --autogenerate -m "init"
alembic upgrade head
python run.py        # uses SERVER_PORT from .env
```
Swagger: http://localhost:8000/docs

## პირველი Admin
რეგისტრაცია ქმნის `staff`-ს. პირველი admin-ის დასაყენებლად ერთხელ SQL-ით:
```sql
UPDATE users SET role='admin' WHERE email='you@example.com';
```
