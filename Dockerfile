FROM python:3.12-slim
WORKDIR /opt/notebookdoctor
COPY pyproject.toml LICENSE README.md ./
COPY nbdoc nbdoc
RUN pip install --no-cache-dir .
WORKDIR /work
ENTRYPOINT ["nbdoc"]
