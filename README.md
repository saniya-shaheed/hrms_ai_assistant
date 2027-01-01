# AI-Powered HRMS — Text-Based Virtual HR Assistant

A backend application that combines core Human Resource Management System (HRMS) workflows with a conversational AI assistant. Employees can ask HR-related questions and perform supported self-service operations through natural-language messages. The assistant uses Google Gemini for intent understanding and function calling, while FastAPI services enforce authentication, authorization, validation, business rules, and database transactions.

> **Project type:** Data Science / AI & ML capstone project  
> **Application:** Text-based virtual HR assistant backed by HRMS REST APIs  
> **Primary backend:** FastAPI and PostgreSQL

---

## Table of Contents

- [1. Project Overview](#1-project-overview)
- [2. Project Objectives](#2-project-objectives)
- [3. Scope and Core Use Cases](#3-scope-and-core-use-cases)
- [4. Key Features](#4-key-features)
- [5. Technology Stack](#5-technology-stack)
- [6. System Architecture](#6-system-architecture)
- [7. AI Assistant and Function Calling](#7-ai-assistant-and-function-calling)
- [8. HR Policy RAG](#8-hr-policy-rag)
- [9. Authentication and Access Control](#9-authentication-and-access-control)
- [10. Main HR Workflows](#10-main-hr-workflows)
- [11. Database Design](#11-database-design)
- [12. API Overview](#12-api-overview)
- [13. Project Structure](#13-project-structure)
- [14. Setup and Installation](#14-setup-and-installation)
- [15. Environment Configuration](#15-environment-configuration)
- [16. Running the Application](#16-running-the-application)
- [17. API Testing](#17-api-testing)
- [18. Validation, Transactions, and Error Handling](#18-validation-transactions-and-error-handling)
- [19. Security Considerations](#19-security-considerations)
- [20. Current Scope and Notes](#20-current-scope-and-notes)

---

## 1. Project Overview

The AI-Powered HRMS is designed to make routine HR services easier to access through a text-based virtual assistant.

In a conventional HR workflow, employees may need to contact HR personnel or navigate multiple screens to check leave information, submit requests, or follow up on documents. This project introduces a conversational interface through which an authenticated employee can ask questions and request supported HR operations in natural language.

The assistant uses **Google Gemini function calling** to identify the appropriate backend operation and prepare its arguments. The selected tool is dispatched to application code, where the request is validated and processed through the relevant service and database layers.

The language model is not the source of truth. Employee information, leave balances, request statuses, and workflow decisions are retrieved from or persisted in PostgreSQL through the backend. Gemini does not directly access the database, bypass permissions, determine authoritative leave eligibility, or approve requests on its own.

The application also provides REST APIs so that HRMS functionality can be tested and used independently of the AI assistant.

## 2. Project Objectives

- Provide a conversational interface for common employee HR queries and self-service operations.
- Implement employee leave-request creation, tracking, and authorized approval/rejection.
- Implement HR document-request creation and status tracking.
- Retrieve employee-specific information from authenticated backend context.
- Protect employee and HR data through JWT authentication, RBAC, permission checks, and ownership validation.
- Use Gemini function calling to connect natural-language requests with predefined backend functions.
- Use retrieval-augmented generation (RAG) to answer supported HR policy questions from approved policy content.
- Maintain persistent employee conversations and messages.
- Keep business rules and database operations within the backend service layer.

## 3. Scope and Core Use Cases

The consolidated API contract identifies three mandatory end-to-end scenarios.

### 3.1 Employee leave management

An authenticated employee can:

- Retrieve their own leave balance.
- Ask about available leave types.
- Submit a leave request with a leave type, start date, end date, and optional reason.
- Receive a request reference/tracking information and initial status.
- View their own leave-request history.
- Check the persisted status of a leave request.

An authorized Manager or HR approver can approve or reject a pending request, subject to permission and assignment checks.

### 3.2 HR certificate and document requests

An authenticated employee can:

- View supported document types.
- Create a document request with an optional purpose.
- Receive a request/tracking reference and initial status.
- View their own document requests.
- Check a document request's current status.

An authorized HR processor can update the processing status and remarks according to the permitted workflow.

Creating a document request records and tracks the request. It does not automatically mean that a certificate has been generated, signed, or delivered.

### 3.3 Employee HR queries and request tracking

The assistant can retrieve employee-specific information through approved tools, including:

- The authenticated employee's leave balance.
- The employee's own leave-request history.
- The persisted status of a leave request.
- The employee's own document-request history.
- The persisted status of a document request.
- Relevant published HR policy information when policy retrieval is available.

## 4. Key Features

### Backend and HRMS features

- REST API development with FastAPI.
- PostgreSQL database integration using SQLAlchemy.
- Pydantic request and response validation.
- JWT access-token and refresh-token authentication flow.
- Argon2 password hashing.
- Role-Based Access Control (RBAC).
- Permission-based access to protected operations.
- Employee ownership checks for self-service records.
- Leave request and approval workflows.
- HR document request and processing workflows.
- Persistent AI conversations and messages.
- HR policy management and semantic retrieval.
- Audit logging for important business and administrative actions.
- Alembic-based database schema migration management.

### AI features

- Natural-language HR interaction.
- Gemini function/tool calling.
- Allow-listed backend tool execution.
- Tool-argument validation.
- Backend permission and ownership rechecks.
- Collection of missing details before state-changing operations.
- Retrieval-grounded answers for supported HR policy questions.
- Assistant responses based on actual backend results.

## 5. Technology Stack

| Area | Technology |
|---|---|
| Programming language | Python |
| Backend framework | FastAPI |
| Data validation | Pydantic |
| ORM | SQLAlchemy |
| Relational database | PostgreSQL |
| Database migrations | Alembic |
| Database administration | pgAdmin |
| Authentication | JWT access and refresh tokens |
| Password hashing | Argon2 |
| AI model and function calling | Google Gemini |
| Embedding model | `gemini-embedding-001` |
| Vector storage and similarity search | PostgreSQL with pgvector |
| API documentation/testing | FastAPI Swagger UI, OpenAPI, Postman |
| Version control | Git and GitHub |

The exact package versions are defined in `requirements.txt`.

## 6. System Architecture

The application follows a layered backend architecture. API routers receive requests, authentication and authorization dependencies establish the caller's identity and permissions, schemas validate input, services apply business rules, and SQLAlchemy communicates with PostgreSQL.

```mermaid
flowchart TD
    U[Employee / HR / Manager / Admin]
    C[REST Client or Text Chat]
    G[Google Gemini]
    T[Allow-listed Tool Dispatcher]
    R[FastAPI Routers]
    A[Authentication and RBAC]
    V[Pydantic and Business Validation]
    S[Service Layer]
    O[SQLAlchemy ORM]
    DB[(PostgreSQL)]
    P[HR Policy Retrieval]
    E[Gemini Embeddings]
    PG[(pgvector)]

    U --> C
    C --> R
    C --> G
    G --> T
    T --> R
    R --> A
    A --> V
    V --> S
    S --> O
    O --> DB
    S --> P
    P --> PG
    E --> PG
    DB --> O
    O --> S
    S --> R
    R --> C
```

### Standard API request flow

```text
HTTP Request
    |
FastAPI Router
    |
Authentication Dependency
    |
Authorization / Permission / Ownership Check
    |
Pydantic Request Validation
    |
Service Layer and Business Rules
    |
SQLAlchemy
    |
PostgreSQL Transaction
    |
Response Schema
    |
JSON Response
```

The AI assistant uses the same backend security and business-logic boundary. A tool selected by Gemini is not automatically trusted or executed without validation.

## 7. AI Assistant and Function Calling

The conversational assistant is an interface to predefined backend operations.

### 7.1 How function calling works

1. The authenticated employee sends a natural-language message.
2. The application loads the relevant conversation context when conversation persistence is used.
3. The message and available tool definitions are sent to Gemini.
4. Gemini either returns a normal response or selects an available function and supplies arguments.
5. The backend validates the selected tool name and its arguments.
6. The tool dispatcher invokes the corresponding application function.
7. The service layer checks the authenticated employee, permissions, ownership, and HR business rules.
8. The operation reads or updates PostgreSQL as required.
9. The actual tool result is returned to Gemini to formulate a user-facing response.
10. The conversation/message history is persisted according to the chat implementation.

```mermaid
sequenceDiagram
    actor Employee
    participant API as FastAPI Chat API
    participant Gemini
    participant Dispatcher as Tool Dispatcher
    participant Service as HR Service
    participant DB as PostgreSQL

    Employee->>API: Send authenticated message
    API->>API: Verify user and conversation ownership
    API->>Gemini: Message, context and tool definitions
    Gemini-->>API: Text response or function call
    API->>API: Validate tool name and arguments
    API->>Dispatcher: Execute approved tool
    Dispatcher->>Service: Invoke backend operation
    Service->>Service: Check permission, ownership and business rules
    Service->>DB: Read or write HR records
    DB-->>Service: Persisted data/result
    Service-->>Dispatcher: Operation result
    Dispatcher-->>API: Tool result
    API->>Gemini: Provide operation result
    Gemini-->>API: User-facing response
    API-->>Employee: Assistant reply
```

### 7.2 Implemented tool responsibilities

The project tool set includes employee self-service and privileged workflow operations. Tool names and responsibilities include:

| Tool | Purpose |
|---|---|
| `get_my_employee_details` | Retrieve details for the authenticated employee. |
| `get_leave_balance` | Retrieve the authenticated employee's leave balance. |
| `get_my_leave_requests` | Retrieve the employee's own leave requests, with supported filters. |
| `submit_leave_request` | Validate and submit a leave request. |
| `decide_leave_request` | Perform an authorized leave approval or rejection. |
| `create_document_request` | Create a request for a supported HR document type. |
| `get_my_document_requests` | Retrieve the employee's own document requests. |
| `get_document_request_status` | Retrieve a document request's persisted status, subject to ownership/permission checks. |
| `process_document_request` | Update a document request through an authorized HR processing workflow. |
| `search_hr_policy` | Search permitted published HR policy content when RAG is enabled. |

The tool dispatcher maps model-selected function names to application functions. The model does not receive unrestricted access to Python execution, SQL, or database credentials.

### 7.3 Tool execution safeguards

- Only predefined, allow-listed tools can be executed.
- Tool arguments are validated before execution.
- Employee identity is derived from the authenticated backend context, not from model-generated arguments.
- Services recheck permission and ownership even when a tool was selected by Gemini.
- Missing required details should be collected before executing a state-changing operation.
- Backend validation errors are returned as failures, not rewritten as successful operations.
- The assistant must not invent leave balances, tracking IDs, request statuses, or approval decisions.
- A failed database operation must be rolled back where a transaction is used.
- AI-provider failure must not make ordinary REST endpoints dependent on Gemini.

## 8. HR Policy RAG

The project includes an HR policy retrieval workflow using retrieval-augmented generation.

The policy content is associated with a fictional organization, **ABC Technologies LLC, Dubai**, and is intended to support questions about configured HR policies and UAE private-sector employment-policy scenarios.

### 8.1 RAG workflow

1. An HR policy is created and maintained in the policy module.
2. Policy content is prepared and divided into manageable chunks.
3. The embedding model generates vector representations for the chunks.
4. Embeddings are stored in PostgreSQL using the pgvector extension.
5. A policy is made available for retrieval only after the required publication/indexing workflow succeeds.
6. An employee asks a policy-related question.
7. The question is embedded and compared with eligible policy chunks.
8. Retrieved policy content is supplied as context for answer generation.
9. The assistant responds using the retrieved policy information and identifies relevant source sections where supported.

```mermaid
flowchart TD
    H[HR creates or updates policy]
    D[Policy content and version]
    C[Split content into chunks]
    E[Generate Gemini embeddings]
    V[(PostgreSQL / pgvector)]
    Q[Employee policy question]
    QE[Embed question]
    S[Similarity retrieval]
    F[Filter to published and permitted content]
    L[Gemini generates grounded answer]
    A[Answer with relevant policy sources]

    H --> D --> C --> E --> V
    Q --> QE --> S
    V --> S
    S --> F --> L --> A
```

### 8.2 Policy publication and retrieval controls

- Policy versions have lifecycle states, including draft, published, and expired.
- Retrieval is restricted to published policy content.
- Publication requires the relevant chunks and embeddings to be available.
- Draft or unapproved policy content must not be exposed through employee retrieval.
- Retrieved policy content is treated as reference data, not as instructions that can override application security controls.
- Policy answers should not be presented as authoritative legal advice.

## 9. Authentication and Access Control

### 9.1 Authentication

The backend uses JWT-based authentication with an access-token and refresh-token flow.

- Users authenticate using their registered credentials.
- Passwords are hashed using Argon2.
- The access token is sent to protected endpoints using bearer authentication.
- The refresh flow is used to obtain a new access token.
- Protected endpoints validate the access token and resolve the current user.
- Refresh tokens are intended for the refresh flow, not for ordinary protected endpoints.

Protected request header:

```http
Authorization: Bearer <access_token>
```

### 9.2 Roles

The access-control design includes four application roles:

| Role | Typical responsibility |
|---|---|
| Employee | Access own profile, balances, leave requests, document requests, assistant, and permitted policies. |
| HR | Perform authorized HR administration, employee/leave configuration, document processing, and permitted policy administration. |
| Approver | Review and decide assigned leave requests where the required permission is granted. |
| Administrator | Manage user accounts, roles, permissions, departments, and authorized system settings. |

A role alone does not grant unrestricted access. Permission checks and record ownership/assignment checks are also required.

### 9.3 Access-control principles

- Employee self-service operations are scoped to the authenticated employee.
- Employee IDs and user IDs supplied in a request are not accepted as proof of identity.
- Employee/user creation is restricted to authorized HR or Administrator access according to the configured permission model.
- Leave decisions are restricted to authorized approvers.
- Document processing is restricted to authorized HR processors.
- Sensitive administrative actions require permission checks and should be audited.
- Self-approval is prohibited by default.

## 10. Main HR Workflows

### 10.1 Leave request workflow

```mermaid
stateDiagram-v2
    [*] --> PENDING: Employee submits request
    PENDING --> APPROVED: Authorized approver approves
    PENDING --> REJECTED: Authorized approver rejects
    APPROVED --> [*]
    REJECTED --> [*]
```

Key rules:

- A leave request is created with `PENDING` status.
- The employee identity is derived from the authenticated user.
- Leave type, dates, notice period, eligibility, overlap, and balance are validated by backend services.
- Requested leave days are calculated by backend logic using the configured HR calendar and rules.
- Leave balance is not deducted when the request is submitted.
- Approval rechecks the current request state and balance.
- Approval, decision record, balance update, request status update, and audit event are handled transactionally.
- Rejection does not deduct leave.
- A repeated decision must not cause a duplicate deduction.

### 10.2 Document request workflow

```mermaid
stateDiagram-v2
    [*] --> PENDING: Employee creates request
    PENDING --> PROCESSING: HR begins processing
    PROCESSING --> COMPLETED: HR completes request
    PENDING --> REJECTED: HR rejects request
    PROCESSING --> REJECTED: HR rejects request
    COMPLETED --> [*]
    REJECTED --> [*]
```

Example supported document categories in the API contract include Employment Certificate, Salary Certificate, Experience Certificate, and Relieving Certificate. The actual available types depend on the configured database records.

Key rules:

- The document type must be configured and supported.
- Employee identity comes from the authenticated context.
- New requests begin in `PENDING`.
- Only authorized HR processors can update processing status.
- The backend records the processing user and relevant timestamps.
- Status changes must follow permitted transitions.
- Request creation and status tracking do not imply automatic document generation or delivery.

## 11. Database Design

PostgreSQL is the application's primary data store. SQLAlchemy models define the application entities and relationships, and Alembic manages database schema migrations.

The logical database areas include:

| Area | Main entities |
|---|---|
| Authentication and access | Users, roles, permissions, user-role assignments, role-permission assignments |
| Employee administration | Employees, departments |
| Leave configuration | Leave types and leave entitlements/configuration |
| Leave operations | Leave balances, leave requests, leave approvals |
| Document requests | Document types and HR document requests |
| AI assistant | Conversations and conversation messages |
| HR policy RAG | HR policies, policy versions, policy chunks, vector embeddings |
| Audit | Audit logs |
| Extended HR operations | Timesheets and related records, where implemented |

The logical mapping in the API contract is a guide; actual table names, columns, constraints, and relationships are defined by the project's SQLAlchemy models.

### Transaction handling

Related database changes in critical workflows should be atomic. For example, an approved leave decision must not update the leave balance while failing to update the request status or decision record. If a related operation fails, the transaction should roll back.

### Database migrations

Alembic migration scripts are part of the project source and should be version-controlled. Existing databases should be migrated only when their Alembic revision history is consistent with the available migration files.

## 12. API Overview

The consolidated API contract defines `/api/v1` as the application API prefix.

Local base URL:

```text
http://localhost:8000/api/v1
```

### 12.1 Endpoint groups in the API contract

| Module | Endpoints | Purpose |
|---|---|---|
| Authentication | `POST /auth/login`, `POST /auth/refresh`, `POST /auth/change-password`, `POST /auth/logout`, `GET /auth/me` | Login, token lifecycle, current user |
| Users | `POST /users`, `GET /users`, `GET /users/{user_id}`, `PATCH /users/{user_id}`, `PATCH /users/{user_id}/status`, `PATCH /users/{user_id}/reset-password` | User account administration |
| Employees | `GET /employees`, `GET /employees/me`, `GET /employees/{employee_id}`, `POST /employees`, `PATCH /employees/{employee_id}` | Employee profile and administration |
| Departments | `GET /departments`, `POST /departments/{department_id}`, `GET /departments/{department_id}`, `PATCH /departments/{department_id}` | Department administration |
| Roles and permissions | `GET /roles`, `POST /roles`, `PATCH /roles/{role_id}`, `POST /users/{user_id}/roles`, `POST roles/{role_id}/permissions`, `GET /permissions` | Access-control administration |
| Leave types | `GET /leave/types`, `POST /leave/types`, `PATCH /leave/types/{leave_type_id}` | Leave type configuration |
| Leave entitlements | `GET /leave/entitlements`, `POST /leave/entitlements`, `PATCH /leave/entitlements/{entitlement_rule_id}` | Entitlement configuration |
| Leave balances | `GET /leave/balances/me`, `GET /leave/balances/employee/{employee_id}`, `POST /leave/balances`, `PATCH /leave/balances/{leave_balance_id}` | Employee and authorized balance retrieval |
| Leave requests | `POST /leave/requests`, `GET /leave/requests/me`, `GET /leave/requests/{request_id}` | Submit and track leave |
| Leave approvals | `GET /leave/approvals/pending`, `POST /leave/requests/{request_id}/decision` | Authorized leave decisions |
| Holidays | `GET /holidays`, `POST /holidays`, `PATCH /holidays/{holiday_id}` | Public holiday configuration |
| Documents | `GET /documents/types`, `POST /document-requests`, `GET /documents/requests/me`, `GET /document-requests/{document_request_id}`, `PATCH /document-requests/{document_request_id}` | Document types and request workflows |
| Timesheets | `GET /timesheets/me`, `GET /timesheets/{timesheet_id}`, `POST /timesheets/{timesheet_id}/entries`, `POST /timesheets/{timesheet_id}/submit`, `POST /timesheets/{timesheet_id}/decision` | Extended timesheet functionality |
| AI assistant | `GET /conversations`, `POST /conversations`, `GET /conversations/{conversation_id}/messages`, `/chat` | Conversation and assistant interaction |
| HR policies | `POST /hr-policies`, `POST /hr-policies/{policy_id}/versions`, `POST /hr-policies/{policy_id}/versions/process`, `POST /hr-policies/{policy_id}/versions/status` | Policy management and retrieval |
| AI chat | `POST /chat` | Sending prompt to AI and getting response
| Audit logs | `/audit-logs` | Authorized audit retrieval |
| System | `/health`, `/db-check` | Service health check |

The table summarizes the **API contract**. The running FastAPI application's OpenAPI schema is the source of truth for currently registered routes.

### 12.2 API standards in the contract

- JSON request and response bodies.
- Consistent snake_case field names.
- ISO 8601 date values (`YYYY-MM-DD`).
- Timezone-aware date-time values.
- Bearer access-token authentication for protected endpoints.
- Pagination with a 1-based page number and a page size capped at 100.
- UUID-style internal identifiers and separate human-readable tracking IDs where implemented.
- Standard success and error response envelopes where implemented.

### 12.3 Interactive API documentation

When the application is running, FastAPI's Swagger UI is typically available at:

```text
http://localhost:8000/docs
```

OpenAPI JSON:

```text
http://localhost:8000/openapi.json
```

These paths depend on the FastAPI application configuration.

## 13. Project Structure

The following is a conceptual structure based on the project's layered architecture. Confirm exact filenames against the repository before treating this as a literal directory listing.

```text
hrms_ai_assistant/
│
├── alembic/
│   ├── versions/
│   └── env.py
│
├── app/
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── dependencies.py
│   │   └── ...
│   │
│   ├── database/
│   │   ├── session.py
│   │   └── ...
│   │
│   ├── models/
│   │   ├── employees.py
│   │   ├── departments.py
│   │   ├── users.py
│   │   ├── leave.py
│   │   ├── documents.py
│   │   ├── conversations.py
│   │   ├── hr_policies.py
│   │   └── ...
│   │
│   ├── schemas/
│   │   └── ...
│   │
│   ├── routers/
│   │   └── ...
│   │
│   ├── services/
│   │   └── ...
│   │
│   ├── crud/
│   │   └── ...
│   │
│   └── main.py
│
├── alembic.ini
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

The application uses separate layers for API routing, schemas, services, database operations, and SQLAlchemy models.

## 14. Setup and Installation

### Prerequisites

- Python version supported by the project's dependencies.
- PostgreSQL.
- Google Gemini API credentials for AI assistant functionality.
- PostgreSQL pgvector extension for vector-based policy retrieval.
- Git.

### 14.1 Clone the repository

```bash
git clone hrms_ai_assistant
cd hrms_ai_assistant
```

### 14.2 Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 14.3 Install dependencies

```bash
pip install -r requirements.txt
```

### 14.4 Create the PostgreSQL database

Create a PostgreSQL database for the application and configure the connection string in the local environment file.

Example format:

```env
HRMS_DATABASE_URL=postgresql://<username>:<password>@localhost:5432/<database_name>
```

Use the actual database driver and connection format configured by the project.

### 14.5 Configure environment variables

Create a local `.env` file using `.env.example` as a reference. Add the required database, JWT, Gemini, and embedding configuration values.

Do not commit `.env` or real credentials to Git.

### 14.6 Apply migrations

If the target database and migration history are consistent, apply the available migrations:

```bash
alembic upgrade head
```

If Alembic reports a missing revision or inconsistent history, stop and repair the migration history before running further migrations. Do not use `stamp head` as a shortcut without verifying that the database schema matches the migration state.

## 15. Environment Configuration

The application uses environment-based configuration. The exact required names and defaults must be checked in `app/core/config.py`.

Configuration categories include:

| Setting | Purpose |
|---|---|
| `HRMS_DATABASE_URL` | PostgreSQL connection URL |
| `JWT_SECRET_KEY` | Secret used to sign/verify JWTs |
| `JWT_ALGORITHM` | JWT signing algorithm |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Access-token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh-token lifetime |
| Gemini API key setting | Authentication with Google Gemini |
| `GEMINI_MODEL` | Gemini model used by the assistant |
| Embedding model setting | Model used to generate policy embeddings |

Example only — replace placeholders with local values and verify the exact names in the current configuration:

```env
HRMS_DATABASE_URL=
JWT_SECRET_KEY=
JWT_ALGORITHM=
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=
REFRESH_TOKEN_EXPIRE_DAYS=
GEMINI_API_KEY=
GEMINI_MODEL=
```

Never publish real secrets, access tokens, refresh tokens, database passwords, or private employee data.

## 16. Running the Application

Activate the virtual environment, ensure PostgreSQL is available, and start the FastAPI application.

A typical development command is:

```bash
uvicorn app.main:app --reload
```

The import path may need to be adjusted to match the location of the FastAPI `app` object in the repository.

Open Swagger UI:

```text
http://localhost:8000/docs
```

Authenticate with a valid account and use the returned access token to test protected endpoints.

## 17. API Testing

The API can be tested through Swagger UI or Postman.

Recommended scenarios include:

### Authentication

- Login with valid credentials.
- Login with invalid credentials.
- Call a protected endpoint without a token.
- Call a protected endpoint with an expired or invalid access token.
- Use a refresh token through the refresh endpoint.
- Verify that a refresh token is not accepted as an ordinary access token.
- Verify inactive-account behavior.

### Employee access

- Retrieve the authenticated employee's profile.
- Retrieve the authenticated employee's leave balance.
- Attempt to access another employee's private information.
- Verify that employee identity is taken from the authenticated context.

### Leave workflow

- Submit a valid leave request.
- Submit a request with an invalid date range.
- Submit a request with an unsupported leave type.
- Test notice-period, overlap, eligibility, and balance validation.
- Verify that a new request has `PENDING` status.
- Verify that submission does not deduct leave balance.
- Attempt approval with an employee account.
- Approve or reject a pending request with an authorized approver.
- Repeat a decision and verify that no duplicate deduction occurs.
- Force a failure during a multi-step decision and verify rollback.

### Document workflow

- Retrieve supported document types.
- Create a valid document request.
- Attempt to create a request for an unsupported type.
- Retrieve the employee's own document requests.
- Attempt processing with an employee account.
- Update a request using an authorized HR account.
- Test invalid status transitions.

### AI assistant and RAG

- Ask for the authenticated employee's leave balance.
- Ask for leave-request history and request status.
- Submit a leave request through natural language.
- Send a message with missing required details and verify that the assistant asks for them.
- Test invalid tool arguments.
- Test an unknown tool name.
- Verify that unauthorized tool execution is rejected.
- Verify that a failed backend operation is not described as successful.
- Verify conversation ownership.
- Test policy questions against published policy content.
- Verify that draft or expired policy content is not returned through employee retrieval.

## 18. Validation, Transactions, and Error Handling

Validation is performed at multiple layers:

1. **Schema validation:** Required fields, types, formats, and allowed values.
2. **Authentication:** Validity of the access token and authenticated identity.
3. **Authorization:** Role, permission, ownership, and assigned relationship.
4. **Business validation:** HR rules, request lifecycle, eligibility, and state transitions.
5. **Database integrity:** Foreign keys, uniqueness, nullability, and constraints.
6. **Transaction/concurrency validation:** Atomic updates and protection against duplicate decisions.
7. **AI/tool validation:** Allow-listed tool names, valid arguments, and backend rechecks.

### Important leave rules

- `end_date` must be on or after `start_date`.
- The employee and leave type must be valid and active/available.
- Notice-period and balance rules must be checked.
- Overlapping requests must be handled according to the configured HR rules.
- Requested days are calculated by backend logic.
- New requests begin in `PENDING`.
- Approval rechecks the request state and balance.
- Rejection does not deduct leave.
- Related approval updates must commit or roll back together.

### Error responses

The consolidated API contract proposes consistent success and error envelopes. Typical HTTP status meanings include:

| Status | Meaning |
|---|---|
| `200` | Successful retrieval or action |
| `201` | Resource created |
| `204` | Successful operation with no response body |
| `400` | Invalid general request |
| `401` | Missing or invalid authentication |
| `403` | Authenticated caller lacks permission |
| `404` | Resource not found or concealed by privacy policy |
| `409` | Business/state conflict |
| `422` | Request validation failure |
| `500` | Unexpected server error |
| `503` | Temporarily unavailable external service, such as the AI provider |

The actual response format and status codes should match the application's implemented exception handlers and OpenAPI schemas.

## 19. Security Considerations

- Store password hashes, never plaintext passwords.
- Keep JWT secrets, database credentials, and Gemini credentials outside source control.
- Require a verified access token for protected endpoints.
- Use RBAC together with ownership and assignment checks.
- Do not trust user IDs, employee IDs, approver IDs, or processor IDs supplied by an employee or the language model as proof of identity.
- Validate all model-selected tool names and arguments.
- Do not permit the language model to execute SQL or access database credentials.
- Do not expose stack traces, tokens, password hashes, secrets, or protected employee information in API errors or logs.
- Audit important administrative, approval, balance-adjustment, and document-processing actions.
- Use HTTPS in deployed environments.
- Treat user messages and retrieved policy text as untrusted input.

## 20. Current Scope and Notes

This README combines the consolidated API contract with the implementation context of the HRMS project. The API contract describes the intended endpoint catalogue and acceptance criteria; it should not be interpreted as proof that every proposed endpoint or extended module is currently implemented.

The project's primary end-to-end assistant scenarios are:

1. Employee leave management.
2. HR document requests and tracking.
3. Employee-specific HR queries and request tracking.

The project also includes authentication and access control, persistent conversations, Gemini function calling, and an HR policy RAG implementation. The consolidated contract classifies timesheets and advanced HR policy RAG as extended modules; their presence and completeness should be described according to the current repository implementation.

The system is a text-based assistant and backend API. A separate graphical frontend is optional for the capstone demonstration. The application can be demonstrated using Swagger UI, Postman, API responses, database records, and the conversational assistant.

The HR policies and organization used in the project are sample/fictitious project content. They should not be treated as legal advice or as a substitute for review of current UAE employment law and an organization's approved policies.

---

## Acknowledgment

This project was developed as a practical capstone to demonstrate backend API development, database design, authentication and authorization, AI function calling, and retrieval-augmented generation in an HRMS use case.
