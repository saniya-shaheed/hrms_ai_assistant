from google.genai import types


employee_tools = [
    types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="get_my_employee_details",
                description=(
                    "Retrieve the authenticated employee's own "
                    "employee details, such as employee code, name, "
                    "email, department, job title and hire date. "
                    "This function does not retrieve other employees' details."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={},
                )
            )
        ]
    )
]

leave_tools = [
    types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="get_leave_balance",
                description=(
                    "Retrieve the authenticated employee's own leave balances. "
                    "The employee can optionally request balances for a specific year. "
                    "This function does not retrieve another employee's leave balance."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "balance_year": types.Schema(
                            type=types.Type.INTEGER,
                            description=(
                                "The leave balance year to retrieve. "
                                "If omitted, balances for all available years are returned."
                            )
                        )
                    }
                )
            ),

            types.FunctionDeclaration(
                name="get_my_leave_requests",
                description=(
                    "Retrieve the authenticated employee's own leave requests. "
                    "This function returns the employee's submitted leave requests "
                    "including leave type, dates, requested days, reason and status. "
                    "This function does not retrieve another employee's leave requests."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={}
                )
            ),
            types.FunctionDeclaration(
                name="submit_leave_request",
                description=(
                    "Submit a new leave request for the authenticated employee. "
                    "The employee must provide the leave type, start date, and end date. "
                    "A reason is optional. The backend validates the leave type, "
                    "working days, notice period, maximum consecutive days, overlapping "
                    "requests, leave balance, and approval rules. "
                    "This function can only submit a leave request for the authenticated employee."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "leave_type_code": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "The leave type code, for example ANNUAL, SICK, "
                                "CASUAL, or UNPAID."
                            )
                        ),
                        "start_date": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "The first day of leave in YYYY-MM-DD format."
                            )
                        ),
                        "end_date": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "The last day of leave in YYYY-MM-DD format."
                            )
                        ),
                        "reason": types.Schema(
                            type=types.Type.STRING,
                            description="Optional reason for the leave request."
                        )
                    },
                    required=[
                        "leave_type_code",
                        "start_date",
                        "end_date"
                    ]
                )
            ),
            types.FunctionDeclaration(
                name="decide_leave_request",
                description=(
                    "Approve or reject a pending leave request. "
                    "This function can only be used by an authenticated user who has "
                    "permission to decide leave requests. "
                    "The backend independently checks the user's authorization, "
                    "whether the request is pending, whether the user is allowed to "
                    "decide the request, and whether the approval can be processed. "
                    "The decision must be either Approved or Rejected. "
                    "Remarks are optional."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "request_id": types.Schema(
                            type=types.Type.INTEGER,
                            description=(
                                "The ID of the leave request that should be approved "
                                "or rejected."
                            )
                        ),
                        "decision": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "The decision for the leave request. "
                                "Must be either Approved or Rejected."
                            )
                        ),
                        "remarks": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "Optional remarks or comments explaining the decision."
                            )
                        )
                    },
                    required=[
                        "request_id",
                        "decision"
                    ]
                )
            )
        ]
    )
]

document_tools = [
    types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="create_document_request",
                description=(
                    "Create a new HR document request for the authenticated employee. "
                    "The employee must provide a supported document type. "
                    "Purpose is optional. The backend validates the document type, "
                    "associates the request with the authenticated employee, creates "
                    "the request, and generates a tracking ID."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "document_type_code": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "The code of HR document being requested, such as "
                                "EMPLOYMENT_CERTIFICATE for Employment Certificate, SALARY_CERTIFICATE for Salary Certificate, "
                                "EXPERIENCE_CERTIFICATE for Experience Certificate, or NO_OBJECTION_CERTIFICATE for Relieving Certificate."
                            )
                        ),
                        "purpose": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "Optional reason or purpose for requesting the document."
                            )
                        )
                    }
                )
            ),
            types.FunctionDeclaration(
                name="get_my_document_requests",
                description=(
                    "Retrieve document requests belonging only to the authenticated employee. "
                    "Use this when the employee asks about their HR document requests."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "status": types.Schema(
                            type="STRING",
                            description=(
                                "Optional status filter such as Pending, Processing, "
                                "Completed, or Rejected."
                            )
                        ),
                        "page": types.Schema(
                            type="INTEGER",
                            description="Optional page number. Starts from 1."
                        ),
                        "limit": types.Schema(
                            type="INTEGER",
                            description="Optional number of requests to return per page."
                        )
                    }
                )
            ),
            types.FunctionDeclaration(
                name="get_document_request_status",
                description=(
                    "Check the status and details of an HR document request belonging "
                    "to the authenticated employee. HR users with document processing "
                    "permission may also access authorized requests."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "document_request_id": types.Schema(
                            type="INTEGER",
                            description="The document request ID."
                        )
                    },
                    required=["document_request_id"]
                )
            ),
            types.FunctionDeclaration(
                name="process_document_request",
                description=(
                    "Process an HR document request. This tool is restricted to "
                    "authorized users with document processing permission. "
                    "The request can be moved between allowed statuses. "
                    "Pending requests can be moved to Processing or Rejected. "
                    "Processing requests can be moved to Processing, Completed, or Rejected. "
                    "Completed and Rejected requests cannot be processed further."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "request_id": types.Schema(
                            type="INTEGER",
                            description="The document request ID to process."
                        ),
                        "status": types.Schema(
                            type="STRING",
                            description=(
                                "New status for the document request. "
                                "Allowed values are Processing, Completed, or Rejected."
                            )
                        ),
                        "remarks": types.Schema(
                            type="STRING",
                            description=(
                                "Optional remarks about the processing action."
                            )
                        ),
                        "document_reference": types.Schema(
                            type="STRING",
                            description=(
                                "Optional reference to the generated or issued document."
                            )
                        )
                    },
                    required=["request_id", "status"]
                )
            )
        ]
    )
]    

hr_policy_tools = [
    types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="search_hr_policy",
                description=(
                    "Search approved or published HR policies using semantic "
                    "similarity. Use this tool when the user asks about HR "
                    "policies, rules, eligibility, leave, attendance, overtime, "
                    "timesheets, documents, or other policy-related questions."
                ),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={
                        "query": types.Schema(
                            type="STRING",
                            description=(
                                "The user's policy-related question or search query."
                            )
                        ),
                        "policy_category": types.Schema(
                            type="STRING",
                            description=(
                                "Optional HR policy category to narrow the search."
                            )
                        )
                    },
                    required=["query"]
                )
            )
        ]
    )
]
        
    