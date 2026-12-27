import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    token = input("Paste your eval token: ").strip()

    async with streamablehttp_client(
        "http://127.0.0.1:8000/mcp",
        headers={"Authorization": f"Bearer {token}"},
    ) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            print("\nChecking current cart...")
            cart = await session.call_tool("view_cart", arguments={})
            for item in cart.content:
                if item.type == "text":
                    print(item.text)

            print("\nTesting order preview...")
            preview = await session.call_tool(
                "preview_order",
                arguments={},
            )

            for item in preview.content:
                if item.type == "text":
                    print(item.text)


if __name__ == "__main__":
    asyncio.run(main())