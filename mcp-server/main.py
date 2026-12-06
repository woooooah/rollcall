"""Entry point: `.venv/bin/python mcp-server/main.py` starts the RollCall MCP server over stdio.

A script (instead of an installed package) is used on purpose: Python adds the script's folder to
sys.path, so the server starts from any working directory without an editable install.
"""

from rollcall_mcp.server import main

if __name__ == "__main__":
    main()
