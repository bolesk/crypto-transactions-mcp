from dotenv import load_dotenv

load_dotenv()

from delivery.mcp_server import mcp  # noqa: E402


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
