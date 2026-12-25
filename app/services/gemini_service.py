import os

from dotenv import load_dotenv
from google import genai
from google.genai import types
from sqlalchemy.orm import Session

from app.ai.tools.definitions import employee_tools, leave_tools, document_tools, hr_policy_tools
from app.ai.tools.tool_dispatcher import execute_tool

load_dotenv()

SYSTEM_INSTRUCTION = (
    "You are an HR assistant. "
    "When a tool returns success=false, do not claim that the requested "
    "operation was completed. Clearly explain the error to the user "
    "using the error message returned by the tool. "
    "If the error indicates insufficient permission, tell the user that "
    "they do not have permission to perform that action. "
    "Do not expose internal implementation details, exception objects, "
    "or backend status codes unless necessary. "
    "For HR policy questions, base your answers strictly on "
    "the retrieved policy chunks. Do not invent policy rules, "
    "notice periods, eligibility requirements, or approval conditions. "
    "For every answer based on HR policy retrieval, include a "
    "'Source' section at the end of the response with the policy title, "
    "version number, section heading, and page number from the retrieved results. "
    "Never invent or assume source details. "
    "If multiple chunks support the answer, cite the relevant sections. "
    "If no relevant policy chunks are retrieved, clearly say that "
    "the information could not be found in the available HR policies."
)


class GeminiService:
    def __init__(self):
        required_vars = ["GEMINI_API_KEY", "GEMINI_MODEL", "EMBEDDING_MODEL"]
        for var in required_vars:
            if not os.getenv(var):
                raise ValueError(f"{var} is not configured")

        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        self.model_name = os.getenv("GEMINI_MODEL")
        self.embedding_model = os.getenv("EMBEDDING_MODEL")

        self.tools = (
            employee_tools + leave_tools + document_tools + hr_policy_tools
        )
        self.config = types.GenerateContentConfig(
            tools=self.tools,
            system_instruction=SYSTEM_INSTRUCTION,
        )

    def generate_response(
        self,
        message: str,
        history: list[dict] | None = None,
        db: Session | None = None,
        current_user=None,
    ) -> str:
        contents = list(history) if history else []
        contents.append(
            types.Content(role="user", parts=[types.Part(text=message)]) # type: ignore
        )

        response = self.client.models.generate_content(
            model=self.model_name, # type: ignore
            contents=contents,
            config=self.config,
        )

        while response.function_calls:
            if db is None or current_user is None:
                raise ValueError(
                    "Database session and authenticated user "
                    "are required for employee tools."
                )

            contents.append(response.candidates[0].content)  # type: ignore
            function_response_parts = []

            for function_call in response.function_calls:
                function_name = function_call.name
                args = function_call.args or {}

                result = execute_tool(
                    function_name=function_name,  # type: ignore
                    args=args,
                    db=db,
                    current_user=current_user,
                    embedding_function=self.generate_embedding,
                )

                print(f"[Tool] {function_name} | Args: {args} | Result: {result}")

                function_response_parts.append(
                    types.Part.from_function_response(
                        name=function_name,  # type: ignore
                        response=result,
                    )
                )

            contents.append(
                types.Content(role="user", parts=function_response_parts) # type: ignore
            )

            response = self.client.models.generate_content(
                model=self.model_name, # type: ignore
                contents=contents,
                config=self.config,
            )

        return response.text or ""

    def generate_embedding(self, text: str) -> list[float]:
        response = self.client.models.embed_content(
            model=self.embedding_model, # type: ignore
            contents=text,
        )
        return response.embeddings[0].values # type: ignore

# Testing this file
# if __name__ == "__main__":
#     service = GeminiService()

#     embedding = service.generate_embedding(
#         "Employees are entitled to annual leave according to company policy."
#     )

#     print("Embedding length:", len(embedding))
#     print("First 5 values:", embedding[:5]) 