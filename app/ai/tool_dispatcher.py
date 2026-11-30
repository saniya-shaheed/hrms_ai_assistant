from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.services.employee_service import get_my_employee_details
from app.services.hr_document_service import create_document_request_from_ai, get_my_document_requests_tool, get_document_request_status_tool, process_document_request_from_ai
from app.services.hr_policies_service import search_hr_policy_tool
from app.services.leave_approval_service import decide_leave_request_from_ai
from app.services.leave_service import get_my_leave_balance
from app.services.leave_request_service import (
    get_my_leave_requests,
    submit_leave_request_from_ai
)


def execute_tool(
    function_name: str,
    args: dict,
    db: Session,
    current_user,
    embedding_function=None
):

    try:

        if function_name == "get_my_employee_details":

            result = get_my_employee_details(
                db=db,
                current_user=current_user
            )

        elif function_name == "get_leave_balance":

            balance_year = args.get("balance_year")

            result = get_my_leave_balance(
                db=db,
                current_user=current_user,
                balance_year=balance_year
            )

        elif function_name == "get_my_leave_requests":

            result = get_my_leave_requests(
                db=db,
                current_user=current_user
            )

        elif function_name == "submit_leave_request":

            result = submit_leave_request_from_ai(
                db=db,
                current_user=current_user,
                leave_type_code=args.get("leave_type_code"),
                start_date=args.get("start_date"),
                end_date=args.get("end_date"),
                reason=args.get("reason")
            )

        elif function_name == "decide_leave_request":
            result = decide_leave_request_from_ai(
                db=db,
                current_user=current_user,
                request_id=args.get("request_id"),
                decision=args.get("decision"),
                remarks=args.get("remarks")
            )

        elif function_name == "create_document_request":
            result = create_document_request_from_ai(
                db=db,
                current_user=current_user,
                document_type_code=args.get("document_type_code"),
                purpose=args.get("purpose")
            )
            print(f"Result from tool dispatcher:{result}")

        elif function_name == "get_my_document_requests":
            result = get_my_document_requests_tool(
                db=db,
                current_user=current_user,
                status=args.get("status"),
                page=args.get("page"),
                limit=args.get("limit")
            )

        elif function_name == "get_document_request_status":
            result = get_document_request_status_tool(
                document_request_id=args.get("document_request_id"),
                current_user=current_user,
                db=db
            )

        elif function_name == "process_document_request":
            result = process_document_request_from_ai(
                db=db,
                current_user=current_user,
                request_id=args.get("request_id"),
                new_status=args.get("status"),
                remarks=args.get("remarks"),
                document_reference=args.get("document_reference")
            )

            print("Result from tool dispatcher:", result)

        elif function_name == "search_hr_policy":
            result = search_hr_policy_tool(
                query=args.get("query"),
                policy_category=args.get("policy_category"),
                current_user=current_user,
                db=db,
                embedding_function=embedding_function
            )

                    

        else:
            raise ValueError(
                f"Unknown function requested by Gemini: {function_name}"
            )

        if isinstance(result, dict):
            return result

        return {"result": result}

    except HTTPException as e:

        return {
            "success": False,
            "status_code": e.status_code,
            "error": e.detail
        }