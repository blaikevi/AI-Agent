import os
import argparse
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

from prompts import system_prompt
from call_function import available_functions, call_function
from config import MAX_ITERS

def main():
    #print ("Hello from bootdev-ai-agent!")

    parser = argparse.ArgumentParser(description="Chatbot")
    parser.add_argument("user_prompt", type=str, help="User prompt")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    args = parser.parse_args()

    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    messages = [types.Content(role="user", parts=[types.Part(text=args.user_prompt)])]


    if api_key == None:
        raise RuntimeError("No GEMINI_API_KEY found")
    client = genai.Client(api_key=api_key)

    for _ in range(MAX_ITERS):
        content = client.models.generate_content(
        model='gemini-2.5-flash',
        contents = messages,
        config=types.GenerateContentConfig(
            tools=[available_functions], system_instruction=system_prompt, temperature=0)
        )

        if content.candidates:
            for candidate in content.candidates:
                if candidate.content:
                    messages.append(candidate.content)

        if content.usage_metadata is None:
            raise RuntimeError("API request failed")
        elif args.verbose is True:
            print (f"User prompt: {args.user_prompt}")
            print (f"Prompt tokens: {content.usage_metadata.prompt_token_count}")
            print (f"Response tokens: {content.usage_metadata.candidates_token_count}")
        if not content.function_calls:
            print (content.text)
            return

        function_responses = []
        for function_call in content.function_calls:
            result = call_function(function_call, args.verbose)
            if (
                not result.parts
                or not result.parts[0].function_response
                or not result.parts[0].function_response.response
            ):
                raise RuntimeError(f"Empty function response for {function_call.name}")
            if args.verbose:
                print(f"-> {result.parts[0].function_response.response}")
            function_responses.append(result.parts[0])

        messages.append(types.Content(role="user", parts=function_responses))

    print (f"Maximum iterations ({MAX_ITERS}) reached")
    sys.exit(1)


if __name__ == "__main__":
    main()
