FROM python:3.12.16-slim-bookworm
RUN pip install --no-cache-dir numpy==2.0.2
COPY codex-linux /usr/local/bin/codex
COPY codex-code-mode-host /usr/local/bin/codex-code-mode-host
RUN chmod 755 /usr/local/bin/codex-code-mode-host /usr/local/bin/codex && mkdir -p /work /root/.codex
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
WORKDIR /work
CMD ["sleep", "infinity"]
