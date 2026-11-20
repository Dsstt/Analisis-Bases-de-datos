FROM mcr.microsoft.com/devcontainers/python:1-3.12-bookworm

# La imagen trae el repositorio apt de Yarn con una llave GPG vencida, y eso hace
# fallar `apt-get update` al instalar Docker-in-Docker. El proyecto no usa Yarn.
RUN grep -rl yarnpkg /etc/apt/sources.list.d/ | xargs -r rm -f