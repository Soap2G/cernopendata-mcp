FROM python:3.12-slim

WORKDIR /app

# Install the package (include XRootD extra for cod_list_directory)
COPY pyproject.toml README.md LICENSE ./
COPY src/ src/

RUN pip install --no-cache-dir ".[xrootd]"

EXPOSE 8000

# Run the MCP server over streamable HTTP
CMD ["cernopendata-mcp", "serve", "--transport", "streamable-http", "--port", "8000"]
