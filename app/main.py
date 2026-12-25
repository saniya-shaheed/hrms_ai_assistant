from fastapi import FastAPI
from sqlalchemy import text
from app.api.v1 import audit_logs, auth, departments, employees, leave_balances, leave_entitlement_rules, leave_requests, leave_types, permissions, public_holidays, roles
from app.database import Base, engine
from sqlalchemy.orm import Session
from fastapi import Depends
from app.database import get_db
from app import models
from app.api.v1 import users
from app.api.v1.leave_approvals import pending_router, decision_router
from app.api.v1.hr_documents import document_types_router, document_requests_router
from app.api.v1 import timesheets
from app.api.v1 import conversations
from app.api.v1 import chat
from app.api.v1.hr_policies import hr_policies_router

Base.metadata.create_all(bind=engine)
app = FastAPI() 

@app.get("/health")
def home():

    return {
        "message": "AI HRMS API is running"
    }


@app.get("/db-check")
def database_check(db: Session = Depends(get_db)):

    try:

        result = db.execute(text("SELECT 1"))

        return {
            "status": "success",
            "message": "FastAPI connected to PostgreSQL successfully!",
            "database_test": result.scalar()
        }

    except Exception as e:

        return {
            "status": "failed",
            "message": str(e)
        }


app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(departments.router)
app.include_router(roles.router)
app.include_router(permissions.router)
app.include_router(users.router)
app.include_router(leave_types.router)
app.include_router(leave_entitlement_rules.router)
app.include_router(leave_balances.router)
app.include_router(leave_requests.router)
app.include_router(pending_router)
app.include_router(decision_router)
app.include_router(public_holidays.router)
app.include_router(document_types_router)
app.include_router(document_requests_router)
app.include_router(timesheets.router)
app.include_router(conversations.router)
app.include_router(chat.router)
app.include_router(hr_policies_router)
app.include_router(audit_logs.router)






