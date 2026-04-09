# ── Cambios a aplicar en main.py ────────────────────────────────────────────
#
# 1. Agregar el import del modelo Currency (para que Base.metadata lo incluya):
#
#    from app.models.currency import Currency
#
# 2. Agregar el import del router:
#
#    from app.routes import ..., currencies
#
# 3. Registrar el router (junto a los demás app.include_router):
#
#    app.include_router(currencies.router)
#
# 4. Agregar la ruta de la página HTML:
#
#    @app.get("/currencies-page")
#    def currencies_page(request: Request):
#        return templates.TemplateResponse(
#            request=request,
#            name="currencies.html",
#            context={}
#        )
#
# ── Resultado final de main.py (referencia completa) ─────────────────────────

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.db.database import Base, engine
from app.models.company import Company
from app.models.currency import Currency          # ← NUEVO
from app.models.customer import Customer
from app.models.debt import Debt
from app.models.payment import Payment
from app.models.reminder import Reminder
from app.models.user import User
from app.routes import (
    auth, catalogs, company, currencies,           # ← currencies NUEVO
    customers, dashboard, debt_concept,
    debts, locations, payment_methods,
    payments, reminders, exchange_rates, sunat_lookup,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Cobranzas SaaS")

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")


@app.get("/login-page")
def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html", context={})


@app.get("/dashboard-page")
def dashboard_page(request: Request):
    return templates.TemplateResponse(request=request, name="dashboard.html", context={})


@app.get("/customers-page")
def customers_page(request: Request):
    return templates.TemplateResponse(request=request, name="customers.html", context={})


@app.get("/debts-page")
def debts_page(request: Request):
    return templates.TemplateResponse(request=request, name="debts.html", context={})


@app.get("/payments-page")
def payments_page(request: Request):
    return templates.TemplateResponse(request=request, name="payments.html", context={})


@app.get("/currencies-page")                      # ← NUEVO
def currencies_page(request: Request):
    return templates.TemplateResponse(request=request, name="currencies.html", context={})

@app.get("/exchange-rates-page")
def exchange_rates_page(request: Request):
    return templates.TemplateResponse(request=request, name="exchange_rates.html", context={})


app.include_router(company.router)
app.include_router(auth.router)
app.include_router(customers.router)
app.include_router(debts.router)
app.include_router(payments.router)
app.include_router(dashboard.router)
app.include_router(reminders.router)
app.include_router(catalogs.router)
app.include_router(debt_concept.router)
app.include_router(payment_methods.router)
app.include_router(locations.router)
app.include_router(currencies.router)             # ← NUEVO
app.include_router(exchange_rates.router)
app.include_router(sunat_lookup.router)


@app.get("/")
def root():
    return {"message": "API de cobranzas funcionando 🚀"}