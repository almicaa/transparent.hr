FROM mcr.microsoft.com/playwright/python:v1.60.0-jammy

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY scraper ./scraper
COPY shared ./shared
COPY run_all_scrapers.py .

ENV PYTHONPATH=/app

# HZZ and StudentPosao block cloud servers: they run from a machine in Croatia
# instead (infra/local-scraper/).
CMD ["python", "run_all_scrapers.py", "--sources", "posao,mojposao"]
