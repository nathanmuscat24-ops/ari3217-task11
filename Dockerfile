FROM python:3.12-bookworm
WORKDIR /app
COPY service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/delivery_promise/service.py delivery_promise/
COPY service/model/delivery_model.txt service/model/model_config.json model/
USER 65534:65534
EXPOSE 8080
CMD ["python", "-m", "delivery_promise.service", "model"]
