import os

from dotenv import load_dotenv
from google import genai
from google.genai import types
from sqlalchemy.orm import Session

from app.ai.tools.definitions import employee_tools, leave_tools, document_tools, hr_policy_tools
from app.ai.tools.tool_dispatcher import execute_tool

load_dotenv()


class GeminiService:

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        model_name = os.getenv("GEMINI_MODEL")

        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured")

        if not model_name:
            raise ValueError("GEMINI_MODEL is not configured")

        self.embedding_model = os.getenv("EMBEDDING_MODEL")

        if not self.embedding_model:
            raise ValueError(
                "EMBEDDING_MODEL is not configured"
            )

        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name

        self.tools = employee_tools + leave_tools + document_tools + hr_policy_tools

    def generate_response(
        self,
        message: str,
        history: list[dict] | None = None,
        db: Session | None = None,
        current_user=None
    ) -> str:

        contents = []

        if history:
            contents.extend(history)

        contents.append(
            types.Content(
                role="user",
                parts=[
                    types.Part(text=message)
                ]
            )
        )

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                tools=self.tools,
                system_instruction=(
                    "You are an HR assistant. "
                    "When a tool returns success=false, do not claim that the requested "
                    "operation was completed. Clearly explain the error to the user "
                    "using the error message returned by the tool. "
                    "If the error indicates insufficient permission, tell the user that "
                    "they do not have permission to perform that action. "
                    "Do not expose internal implementation details, exception objects, "
                    "or backend status codes unless necessary."
                    "For HR policy questions, base your answers strictly on "
                    "the retrieved policy chunks. Do not invent policy rules, "
                    "notice periods, eligibility requirements, or approval conditions. "
                    "If the retrieved information does not answer the question, "
                    "clearly state that the policy information is unavailable. "
                    "When possible, mention the policy title, version, section, "
                    "and page number supporting the answer. "
                )
            )
        )

        # Check whether Gemini requested one or more function calls
        if response.function_calls:

            if db is None or current_user is None:
                raise ValueError(
                    "Database session and authenticated user "
                    "are required for employee tools."
                )

            # Add Gemini's function-call message
            contents.append(
                response.candidates[0].content
            )

            function_response_parts = []

            for function_call in response.function_calls:

                function_name = function_call.name
                args = function_call.args or {}

                # Execute backend tool
                result = execute_tool(
                    function_name=function_name,
                    args=args,
                    db=db,
                    current_user=current_user,
                    embedding_function=self.generate_embedding
                )

                print("Function name:", function_name)
                print("Arguments:", args)
                print("Tool result:", result)

                # Add function result
                function_response_parts.append(
                    types.Part.from_function_response(
                        name=function_name,
                        response=result
                    )
                )

            # Add tool results
            contents.append(
                types.Content(
                    role="user",
                    parts=function_response_parts
                )
            )

            # Ask Gemini to generate the final natural-language answer
            final_response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    tools=self.tools,
                    system_instruction=(
                        "You are an HR assistant. "
                        "When a tool returns success=false, do not claim that the requested "
                        "operation was completed. Clearly explain the error to the user "
                        "using the error message returned by the tool. "
                        "If the error indicates insufficient permission, tell the user that "
                        "they do not have permission to perform that action. "
                        "Do not expose internal implementation details, exception objects, "
                        "or backend status codes unless necessary."
                        "For every answer based on HR policy retrieval, include a "
                        "'Source' section at the end of the response. "
                        "Include the policy title, version number, section heading, "
                        "and page number from the retrieved results. "
                        "Never invent or assume source details. "
                        "If multiple chunks support the answer, cite the relevant sections. "
                        "If no relevant policy chunks are retrieved, clearly say that "
                        "the information could not be found in the available HR policies."
                    )
                )
            )

            print("Final Gemini response:", final_response)
            print("Final response text:", final_response.text)
            print("Final response candidates:", final_response.candidates)

            return final_response.text or ""

        return response.text or ""

    def generate_embedding(
        self,
        text: str
    ) -> list[float]:

        response = self.client.models.embed_content(
            model=self.embedding_model,
            contents=text
        )

        return response.embeddings[0].values

if __name__ == "__main__":
    service = GeminiService()

    embedding = service.generate_embedding(
        "Employees are entitled to annual leave according to company policy."
    )

    print("Embedding length:", len(embedding))
    print("First 5 values:", embedding[:5]) 