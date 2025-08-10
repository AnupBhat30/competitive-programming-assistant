# In file: conversation_manager.py
import asyncio
import aiohttp
import google.generativeai as genai
import config
from gemini_tool_definitions import mcp_tool_definitions

class McpClient:
    def __init__(self, server_url, token):
        self.server_url = server_url
        self.token = token
        self.session = None
    
    async def call_tool(self, tool_name, tool_args):
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}"
        }
        
        call_url = f"{self.server_url.rstrip('/')}/tools/call"
        payload = {"name": tool_name, "arguments": tool_args}
        
        async with self.session.post(call_url, headers=headers, json=payload) as resp:
            if resp.status != 200:
                return f"Error: HTTP {resp.status}"
            data = await resp.json()
            # Return the content or result
            return data.get("content") or data.get("result", {}).get("content", [])
    
    async def close(self):
        if self.session:
            await self.session.close()

async def run_conversation():
    """Manages the full conversation flow from user prompt to tool execution."""
    # Configure Gemini API
    genai.configure(api_key=config.GEMINI_API_KEY)
    
    # 1. Initialize Gemini Model with our tools
    model = genai.GenerativeModel(
        model_name="gemini-1.5-flash",
        tools=mcp_tool_definitions
    )
    # MODIFICATION: Changed to a simpler chat model, as automatic calling is handled manually.
    chat = model.start_chat()
    mcp_client = McpClient(server_url=config.SERVER_URL, token=config.TOKEN)

    print("🤖 Hello! I am your Competitive Programming Assistant. Ask me anything.")
    print("   (Type 'exit' or 'quit' to end the conversation)")

    try:
        while True:
            prompt = input("You: ")
            if prompt.lower() in ['exit', 'quit']:
                break

            print("🧠 Gemini is thinking...")
            response = chat.send_message(prompt)

            # --- START OF THE FIX ---
            # We need a robust way to check for and extract function calls.
            try:
                # This is the safe way to access function calls. It won't crash if they don't exist.
                function_calls = response.candidates[0].content.parts[0].function_calls
            except (IndexError, AttributeError):
                # If there are no parts, or no function_calls, set it to None.
                function_calls = None
            # --- END OF THE FIX ---

            # Now, we check if we actually got any function calls.
            if function_calls:
                api_responses = []
                for call in function_calls:
                    tool_name = call.name
                    tool_args = {key: value for key, value in call.args.items()}
                    print(f"📞 Calling tool: {tool_name} with args: {tool_args}")

                    tool_result = await mcp_client.call_tool(tool_name, tool_args)
                    print(f"✅ Tool returned a result.")

                    # Prepare the result for sending back to Gemini
                    api_responses.append({
                        "executable_part": genai.Part(function_response=genai.protos.FunctionResponse(
                            name=tool_name,
                            response=tool_result,
                        ))
                    })

                print("🧠 Gemini is formulating the final answer...")
                # We need to construct a valid message to send back with the tool responses
                response_parts = [r["executable_part"] for r in api_responses]
                response = chat.send_message(response_parts)

            # This part handles printing the final text response, whether from a tool call or directly.
            if response.parts:
                print("🤖 Assistant:", response.text)

    except (ConnectionAbortedError, aiohttp.ClientConnectorError):
        print("\n❌ Conversation ended due to a connection issue with the MCP server.")
    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}")
    finally:
        await mcp_client.close()
        print("\n🤖 Goodbye!")