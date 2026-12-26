from sqlalchemy.orm import Session
from app.models.leave_balances import LeaveBalances
from app.models.leave_transactions import LeaveTransactions
from app.schema.leave_balances_trasactions import LeaveBalancesCreate

def create_leave_balance_record(db: Session, balance_data: LeaveBalancesCreate, entitlement_days: int):
    balance = LeaveBalances(
        employee_id = balance_data.employee_id,
        leave_type_code = balance_data.leave_type_code,
        entitlement_days = entitlement_days,
        used_days = balance_data.used_days,
        balance_year = balance_data.balance_year
    )
        
    try:
        db.add(balance)
        db.commit()
        db.refresh(balance)
        return balance
        
    except Exception:
        db.rollback()
        raise

def get_balances_by_employee(
    db: Session,
    employee_id: int,
    balance_year: int | None = None
):
    query = db.query(LeaveBalances).filter(
        LeaveBalances.employee_id == employee_id
    )

    if balance_year is not None:
        query = query.filter(
            LeaveBalances.balance_year == balance_year
        )

    return (
        query
        .order_by(
            LeaveBalances.balance_year.desc(),
            LeaveBalances.leave_type_code
        )
        .all()
    )


def get_balance_by_id(
    db: Session,
    balance_id: int
):
    return (
        db.query(LeaveBalances)
        .filter(
            LeaveBalances.leave_balance_id == balance_id
        )
        .first()
    )


def adjust_leave_balance(
    db: Session,
    balance: LeaveBalances,
    transaction_type: str,
    days_delta: int,
    reason: str,
    actor_user_id: int,
    leave_request_id: int | None = None
):
    new_entitlement = balance.entitlement_days + days_delta

    # Do not allow entitlement to fall below days already used
    if new_entitlement < balance.used_days: # type: ignore
        raise ValueError(
            "Adjustment cannot reduce entitlement below used leave days"
        )

    if new_entitlement < 0: # type: ignore
        raise ValueError(
            "Entitlement cannot become negative"
        )

    # Create a corresponding transaction record
    transaction = LeaveTransactions(
        employee_id=balance.employee_id,
        leave_balance_id=balance.leave_balance_id,
        leave_request_id=leave_request_id,
        transaction_type=transaction_type,
        days_delta=days_delta,
        notes=reason,
        actor_user_id=actor_user_id
    )

    if transaction_type == "MANUAL_ADJUSTMENT":
        balance.used_days = balance.used_days + days_delta

    try:
        db.add(transaction)

        # Both changes are committed together
        db.commit()

        db.refresh(balance)
        db.refresh(transaction)

        return balance, transaction

    except Exception:
        db.rollback()
        raise