import asyncio
from server import start_server
from conversation_manager import run_conversation

async def main():
    """Gathers and runs the MCP server and the conversation manager concurrently."""
    print("--- Starting Competitive Programming Assistant ---")
    
    # Run the server in the background and the conversation manager in the foreground
    server_task = asyncio.create_task(start_server())
    
    # Give the server a moment to start up before the client tries to connect
    await asyncio.sleep(2) 
    
    await run_conversation()
    
    # Cleanly shut down the server when the conversation ends
    server_task.cancel()
    try:
        await server_task
    except asyncio.CancelledError:
        print("Server has been shut down.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nApplication shutting down.")