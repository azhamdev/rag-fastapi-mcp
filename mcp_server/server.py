import asyncio
from mcp.server.models import InitializationOptions  # ty:ignore[unresolved-import]
import mcp.types as types  # ty:ignore[unresolved-import]
from mcp.server import NotificationOptions, Server  # ty:ignore[unresolved-import]
from mcp.server.stdio import stdio_server  # ty:ignore[unresolved-import]

# Import logika dari file sebelah
from tools import fetch_all_docs, query_rag_engine

server = Server("techade-rag-mcp")

# --- RESOURCES ---
@server.list_resources()
async def handle_list_resources() -> list[types.Resource]:
    """Mengekspos daftar dokumen sebagai resource statis."""
    return [
        types.Resource(
            uri="rag://documents/list",
            name="Knowledge Base Catalog",
            description="Daftar file yang tersimpan di RAG engine.",
            mimeType="application/json",
        )
    ]

@server.read_resource()
async def handle_read_resource(uri: str) -> str:
    if uri == "rag://documents/list":
        docs = await fetch_all_docs()
        import json
        return json.dumps(docs, indent=2)
    raise ValueError(f"Resource not found: {uri}")

# --- TOOLS ---
@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """Mendaftarkan tool pencarian agar bisa dipanggil oleh AI."""
    return [
        types.Tool(
            name="search_documents",
            description="Gunakan ini untuk mencari informasi spesifik dari dokumen yang diunggah.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Pertanyaan atau topik pencarian"}
                },
                "required": ["query"],
            },
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict | None) -> list[types.TextContent]:
    if name == "search_documents":
        query = arguments.get("query")  # ty:ignore[unresolved-attribute]
        if not query:
            raise ValueError("Missing query argument")
        
        # Eksekusi pencarian ke FastAPI
        context = await query_rag_engine(query)
        return [types.TextContent(type="text", text=context)]
    
    raise ValueError(f"Unknown tool: {name}")

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="techade-rag-mcp",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main())