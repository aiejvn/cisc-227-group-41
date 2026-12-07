FROM python:3.12-slim
WORKDIR /cisc-227-group-41

COPY . .
RUN pip install -r requirements.txt

EXPOSE 5000
CMD ["python", "equipment-rental-management/run.py"]