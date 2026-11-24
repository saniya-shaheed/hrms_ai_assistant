import os

from dotenv import load_dotenv
from google import genai
from google.genai import types
from sqlalchemy.orm import Session

from app.ai.tools.definitions import employee_tools, leave_tools, document_tools
from app.ai.tool_dispatcher import execute_tool

load_dotenv()


class GeminiService:

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        model_name = os.getenv("GEMINI_MODEL")

        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured")

        if not model_name:
            raise ValueError("GEMINI_MODEL is not configured")

        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name

        self.tools = employee_tools + leave_tools + document_tools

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
                    current_user=current_user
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
                    )
                )
            )

            print("Final Gemini response:", final_response)
            print("Final response text:", final_response.text)
            print("Final response candidates:", final_response.candidates)

            return final_response.text or ""

        return response.text or ""