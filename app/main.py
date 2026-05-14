import argparse
import os
import sys
from pathlib import Path
import json
from openai import OpenAI
import subprocess

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    
    def Read(file_path: str):
        with open(file_path, 'r') as file:
            content = file.read()
            return content
        
    def Write(file_path: str, content: str):
        with open(file_path, 'w') as file:
            file.write(content)
            
    def Bash(command: str):
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        return result
            
    def get_tool_call_arguments(payload_string: str):
        return json.loads(payload_string)
        
        
    
    tools = [{
        "type": "function",
        "function": {
            "name": "Read",
            "description": "Read the contents of a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path to the file to read"
                    }
                },
                "required": ["file_path"]
            },
        
        }
        
    },
        {"type": "function",
        "function": {
            "name": "Write",
            "description": "Write content to a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path to the file to write",
                    },
                    "content": {
                        "type": "string",
                        "description": "The content to be written to the file"
                    }
                },
                "required": ["file_path", "content"]
            }
        },
        },
        {
            "type": "function",
            "function": {
                "name": "Bash",
                "description": "Execute shell commands",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "The command to execute"
                        }
                    },
                    "required": ["command"]
                }
            }
        }
        ]
    
    messages = [{"role": "user", "content": args.p}]
    
    while True:
    

        chat = client.chat.completions.create( # get the response
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools=tools
        )
        

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")
        
        messages.append(chat.choices[0].message) # basically this always gives you the message you just generated
        

        tool_calls = chat.choices[0].message.tool_calls # this is an array of objects of tool calls
        
        
        if tool_calls and len(tool_calls) > 0:
            for tool_call in tool_calls:
                arguments = get_tool_call_arguments(tool_call.function.arguments)
                if tool_call.function.name == "Read":
                    file_path_parameter = arguments["file_path"]
                    content = Read(file_path_parameter)
                    tool_call_payload = {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": content
                    }
                    messages.append(tool_call_payload)
                if tool_call.function.name == "Write":
                    file_path_parameter = arguments["file_path"]
                    content = arguments["content"]
                    Write(file_path_parameter, content)
                    tool_call_payload = {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": "created file"
                    }
                    messages.append(tool_call_payload)
                    
                if tool_call.function.name == "Bash":
                    command = arguments["command"]
                    bash_result = Bash(command)
                    tool_call_payload = {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": bash_result.stdout
                    }
                    messages.append(tool_call_payload)
                    
                    
                    
        else: # if there are no tool calls then we just print the responses and exit the loop
            print(chat.choices[0].message.content)
            break
        
    
        
        

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

        


if __name__ == "__main__":
    main()
