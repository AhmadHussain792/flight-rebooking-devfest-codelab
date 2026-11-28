# The airline MCP server, as deployed to Cloud Run for the stage demo. Same code as the attendees run.
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir mcp==2.3.0
COPY server ./server
ENV HOST=0.0.0.0 PORT=8080 PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python", "-m", "server.main"]
