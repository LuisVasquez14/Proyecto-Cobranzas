from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
from app.db.database import Base, engine
from app.models.company import Company
from app.models.customer import Customer
from app.models.debt import Debt
from app.models.payment import Payment
from app.models.reminder import Reminder
from app.models.user import User
from app.routes import auth, company, customers, dashboard, debts, payments, reminders, catalogs, debt_concept, payment_methods, locations


Base.metadata.create_all(bind=engine)

app = FastAPI(title="Cobranzas SaaS")

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

@app.get("/login-page")
def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={}
    )


@app.get("/dashboard-page")
def dashboard_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={}
    )


@app.get("/customers-page")
def customers_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="customers.html",
        context={}
    )


@app.get("/debts-page")
def debts_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="debts.html",
        context={}
    )

@app.get("/payments-page")
def payments_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="payments.html",
        context={}
    )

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



@app.get("/")
def root():
    return {"message": "API de cobranzas funcionando 🚀"}