FROM python:3.12-slim
WORKDIR /desk
COPY portfolio.py local-projects.json desk_server.py ./
COPY projects/53-service-desk/ ./projects/53-service-desk/
USER 65532:65532
ENTRYPOINT ["python","-B","portfolio.py","53"]
