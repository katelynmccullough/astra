FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY data/ ./data/
COPY web/ ./web/
RUN useradd --create-home --uid 10001 astra
USER astra
EXPOSE 8080
CMD ["python", "app.py", "--no-browser"]
