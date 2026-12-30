FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY salesintel ./salesintel
COPY static ./static
COPY sql ./sql
RUN useradd --create-home appuser && mkdir data && chown appuser:appuser data
USER appuser
EXPOSE 8000
CMD ["uvicorn", "salesintel.main:app", "--host", "0.0.0.0", "--port", "8000"]
