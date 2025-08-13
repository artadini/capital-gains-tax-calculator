FROM python:3.13-slim

WORKDIR /capital-gains

COPY . /capital-gains

RUN pip install --no-cache-dir -r requirements.txt

ENV PYTHONPATH=/capital-gains

CMD ["bash"]
