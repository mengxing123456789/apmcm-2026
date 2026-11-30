# Reproducible checker/LaTeX environment for APMCM 2026 Problem A.
# Build from the repository root:
#   docker build -f packages/apmcm-repro/Dockerfile -t ghcr.io/<user>/apmcm-repro:2026 .
#
# The image deliberately omits torch/CUDA: GPU training runs on the host (see
# solutions/A/REPRODUCIBILITY.md). It provides Python data stack + XeLaTeX, so
# `check_reproduction.py`, `-Stage 12_tables` (with data/cache) and the paper
# compile work inside the container.
FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        texlive-xetex texlive-lang-chinese texlive-fonts-recommended \
        texlive-latex-extra texlive-latex-recommended latexmk make git ca-certificates \
        fontconfig fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

# The official class asks for Times New Roman; fontspec looks up the real family
# name, so the metric-compatible alias alone is not enough. Install the Microsoft
# core fonts from Debian contrib (non-free) to compile the paper verbatim.
RUN echo "deb http://deb.debian.org/debian trixie contrib" > /etc/apt/sources.list.d/contrib.list \
    && apt-get update \
    && echo "ttf-mscorefonts-installer msttcorefonts/accepted-mscorefonts-eula select true" | debconf-set-selections \
    && apt-get install -y --no-install-recommends ttf-mscorefonts-installer \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /work
COPY solutions/A/requirements-docker.txt /work/requirements.txt
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -r /work/requirements.txt

# The repository is mounted at run time; the image only provides the toolchain.
CMD ["/bin/bash"]
