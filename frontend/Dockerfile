FROM python:3.11-slim

WORKDIR /app

# Install only the dependencies required by the dashboard
COPY frontend/requirements.txt .
RUN pip install --timeout 120 --retries 10 --no-cache-dir -r requirements.txt

COPY frontend/ ./

ENV PYTHONUNBUFFERED=1

EXPOSE 8501

CMD ["streamlit", "run", "dashboard.py", "--server.port=8501", "--server.address=0.0.0.0"]
