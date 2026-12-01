FROM python:3.14-slim

WORKDIR /service

COPY email_service/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p ./app
COPY email_service/consumer.py ./
COPY app/__init__.py ./app/__init__.py
COPY app/kafka_topics.py ./app/kafka_topics.py

CMD ["python", "consumer.py"]
