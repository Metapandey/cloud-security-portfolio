FROM python:3.15.3-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a
WORKDIR /desk
COPY portfolio.py local-projects.json desk_server.py ./
COPY projects/53-service-desk/ ./projects/53-service-desk/
USER 65532:65532
ENTRYPOINT ["python","-B","portfolio.py","53"]
