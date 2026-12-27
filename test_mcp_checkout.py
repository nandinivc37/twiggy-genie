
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

            import json

            preview_data = json.loads(preview.content[0].text)
            confirmation_id = preview_data["confirmation_id"]

            print("\nTesting order placement...")

            placed = await session.call_tool(
                "place_order",
                arguments={
                    "confirmation_id": confirmation_id,
                    "extra_confirmation": False,
                },
            )

            for item in placed.content:
                if item.type == "text":
                    print(item.text)

            print("\nChecking cart after placement...")

            cart_after = await session.call_tool(
                "view_cart",
                arguments={},
            )

            for item in cart_after.content:
                if item.type == "text":
                    print(item.text)
            


if __name__ == "__main__":
    asyncio.run(main())
