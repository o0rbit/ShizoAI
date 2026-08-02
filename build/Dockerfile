# FILESTRUCTURE: addons/agent/shizoai-react/build/Dockerfile.optimised
# ============================================================
#  .o0RB SHIZOAI-REACT  —  OPTIMISED MULTI-STAGE BUILD v2.10
#  Two containers from SAME image: shizoai (webui+fastapi) + shizoapi (mcp-sse)
#  No Streamlit. No upstream Crewai-Studio clone.
# ============================================================
# Stage 0 — UI build: node:22-bookworm-slim builds Next.js React app (server mode)
# Stage 1 — Builder:  python:3.12-slim-bookworm installs Python deps
# Stage 2 — Runtime:  python:3.12-slim-bookworm + nodejs + artefacts from 0+1
# ============================================================
# Original (v1.00):   ~14.8 GB (single-stage python + Streamlit + CrewAI clones)
# v2.00 (Streamlit out, single container, port 8080): ~3.5 GB
# v2.10 (2 ports: webui 3000 + fastapi 8080 in shizoai; mcp-sse 8080 in shizoapi)
#   + nodejs slim: ~3.6 GB
# ============================================================

# ────────────────────────────────────────────────────────────
#  STAGE 0 — UI BUILD (React / Next.js, server mode)
#  Builds the React UI in standalone mode → /opt/staging/webui-standalone
#  Stage 2 copies the .next/standalone bundle + .next/static files.
# ────────────────────────────────────────────────────────────
# Image-tag overrides (build-time ARGs)
ARG IMAGE_TAG_UI_BUILD=22-bookworm-slim
ARG IMAGE_TAG_BUILDER=3.12-slim-bookworm
ARG IMAGE_TAG_RUNTIME=3.12-slim-bookworm

FROM node:${IMAGE_TAG_UI_BUILD} AS ui-build

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    NPM_CONFIG_FUND=false \
    NPM_CONFIG_AUDIT=false

# Phase 18 (2026-07-06): Force bash as the shell — node:22-bookworm-slim base
# image sometimes ships without /bin/sh (BuildKit cache + merged-usr issue).
# /bin/bash is always present in bookworm. Pin explicitly to avoid "stat
# /bin/sh: no such file or directory" at RUN container init.
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# Phase 21 (2026-07-08): Build-time env for Authentik OIDC issuer.
# LoginScreen.tsx reads process.env.NEXT_PUBLIC_OIDC_ISSUER to decide whether
# to render the "Continue with Authentik (OIDC)" button. If we build without
# this ARG, the bundle compiles with empty string → button never appears
# even though /api/auth/oidc/start works perfectly at runtime.
ARG NEXT_PUBLIC_OIDC_ISSUER=https://dev-authentik.o0rb.it/application/o/shizoai/
ENV NEXT_PUBLIC_OIDC_ISSUER=$NEXT_PUBLIC_OIDC_ISSUER

ARG CACHEBUST=1

WORKDIR /opt/staging/webui

# 1) Package manifests first — layer cache survives src-only edits
COPY build/webui/package.json build/webui/package-lock.json* build/webui/next.config.js build/webui/tsconfig.json ./

# 2) Dependencies (Next 14.2.3 + React 18.3.1 + lucide-react + types)
# NOTE: @types/* lives in devDependencies (Next.js convention), but next build
# still type-checks the TS source. If we ran `npm install --omit=dev`, the build
# would error on "Cannot find type definition file for 'react'". So we install
# EVERYTHING (including devDeps), then strip TypeScript itself post-build to
# keep the runtime image small. Net effect: type-check passes, runtime footprint
# stays tight.
RUN npm install --no-audit --no-fund --loglevel=error \
    && npm cache clean --force \
    && rm -rf /root/.npm /tmp/* /var/tmp/*

# 3) Source + build (server mode → produces .next/standalone/ + .next/static/)
COPY build/webui/src ./src
COPY build/webui/public ./public
COPY build/webui/next-env.d.ts* ./
RUN npm run build \
    && rm -rf .next/cache /root/.npm /tmp/* /var/tmp/*

# 4) Stage .next/standalone + .next/static for Stage 2 to COPY
#    .next/standalone contains the slim Node server (server.js + minimal node_modules)
#    .next/static contains the static chunks (CSS, JS, images) referenced by rewrites
RUN mkdir -p /opt/staging/webui-standalone/.next \
    && cp -r .next/standalone/. /opt/staging/webui-standalone/ \
    && cp -r .next/static /opt/staging/webui-standalone/.next/static \
    && cp -r public /opt/staging/webui-standalone/public 2>/dev/null || true

# ────────────────────────────────────────────────────────────
#  STAGE 1 — BUILDER (Python)
#  Installs Python deps + awesome-resources (CrewAI tools/examples).
#  No more upstream Crewai-Studio clone (we don't need its Streamlit code).
# ────────────────────────────────────────────────────────────
FROM python:${IMAGE_TAG_BUILDER} AS builder

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1

# Phase 22 (2026-07-11): Same merged-usr / BuildKit-cache issue as ui-build.
# Some python:3.12-slim-bookworm cached layers ship without /bin/sh.
# Pin shell to /bin/bash explicitly so subsequent RUN steps can start.
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# 1) Build-Toolchain + git (NOT in runtime image)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        gcc \
        git \
        libpq-dev \
        libffi-dev \
        libxml2-dev \
        libxslt1-dev \
        libjpeg62-turbo-dev \
        libpng-dev \
        libwebp-dev \
        zlib1g-dev \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* /var/cache/apt /var/log/apt /var/log/dpkg.log /tmp/* /var/tmp/*

# 2) venv (1:1 copied into runtime stage)
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# 3) Pip baseline
RUN pip install --upgrade "pip" "wheel" "setuptools"

# 4) requirements.txt from build-overlay — change invalidates cache
COPY build/requirements.txt /tmp/requirements.txt

# 4b) CPU-only torch/torchvision BEFORE the big install (Phase 15/16)
# PyPI's torch wheel is ~900MB (CUDA-enabled). The CPU-only build from
# PyTorch's own index is ~200MB. shizoai-react delegates to remote LLMs
# (Ollama/anthropic/openai) and never runs local inference, so the GPU
# stack is dead weight. Pre-installing the CPU wheel satisfies every
# transitive dep (crewai[tools], chromadb, docling, lancedb, transformers)
# without forcing pip to re-download the CUDA wheel.
#
# Phase 17: Use --index-url directly (no COPY from build/wheels/).
# The build context-based COPY caused BuildKit "not found" errors on
# factory's selective build system (likely different context handling).
# Falling back to a direct index-url with aggressive retries is more
# robust than the build-context approach.
RUN pip install --no-cache-dir \
        --index-url https://download.pytorch.org/whl/cpu \
        --extra-index-url https://pypi.org/simple \
        --retries 15 --timeout 180 \
        "torch==2.9.1+cpu" "torchvision==0.24.1+cpu" || \
    (echo "⚠️  Torch CPU wheel download failed even with 15 retries." && \
     echo "    Network issue — try again later or pre-fetch manually:" && \
     echo "      curl -O https://download.pytorch.org/whl/cpu/torch-2.9.1%2Bcpu-cp312-cp312-manylinux_2_28_x86_64.whl" && \
     exit 1)
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# 5) Direct installs (FastAPI + CrewAI + monitoring stack)
#    NOTE: streamlit-* removed entirely (Phase 2 — Streamlit out).
#    opencv-python → opencv-python-headless swap (saves ~80MB Qt5/GUI deps).
RUN pip install \
        fastapi uvicorn[standard] sse-starlette psycopg2-binary sqlalchemy \
        "crewai[tools]" "crewai-tools[mcp]" mcp \
        pandas apscheduler bcrypt PyJWT cryptography httpx \
    && pip install opencv-python-headless==4.12.0.88 \
    && pip uninstall -y opencv-python 2>/dev/null || true

# 6) Awesome-resources (optional reference repos — business logic only, no Streamlit)
#    These repos are reference/template material, not runtime-critical app code.
#    Do NOT let a flaky GitHub/RPC/HTTP2 clone break the whole addon build.
#    Use HTTP/1.1 + lowSpeed retry, try each repo 3x, and leave an empty marker
#    directory if the network is still broken. The app must boot without them.
RUN mkdir -p /opt/staging/awesome-resources
RUN set -eux; \
    cd /opt/staging/awesome-resources; \
    git config --global http.version HTTP/1.1; \
    git config --global http.lowSpeedLimit 1000; \
    git config --global http.lowSpeedTime 180; \
    clone_optional() { \
      name="$1"; url="$2"; \
      for attempt in 1 2 3; do \
        echo "[awesome-resources] clone ${name} attempt ${attempt}/3"; \
        rm -rf "${name}.tmp" "${name}"; \
        if git clone --depth 1 --single-branch --filter=blob:none "$url" "${name}.tmp"; then \
          rm -rf "${name}.tmp/.git"; \
          mv "${name}.tmp" "${name}"; \
          return 0; \
        fi; \
        sleep $((attempt * 5)); \
      done; \
      echo "[awesome-resources] WARNING: optional clone failed: ${url}"; \
      mkdir -p "${name}"; \
      printf 'optional clone failed during image build; safe to rebuild when network recovers\nsource=%s\n' "$url" > "${name}/CLONE_FAILED.txt"; \
      return 0; \
    }; \
    clone_optional crewAI-examples https://github.com/crewAIInc/crewAI-examples.git; \
    clone_optional crewAI-tools https://github.com/crewAIInc/crewAI-tools.git; \
    clone_optional marketplace-crew-template https://github.com/crewAIInc/marketplace-crew-template.git; \
    clone_optional Awesome-AI-Agents-HUB-for-CrewAI https://github.com/OneDuckyBoy/Awesome-AI-Agents-HUB-for-CrewAI.git

# 7) Our FastAPI overlay (NO build/app/, NO build/shared/ — Streamlit-free)
COPY build/api/ /opt/staging/api/

# ============================================================
#  CLEANUP-PIPELINE (same as v1.00)
# ============================================================
RUN cat > /usr/local/bin/cleanup.sh <<'CLEANUP_EOF'
#!/bin/sh
# =====================================================
#  Aufräum-Funktionen für minimale Docker-Image-Größe
#  Idempotent: jeder Lauf entfernt nur, was noch da ist
# =====================================================

clean_pyc() {
    [ -d "$1" ] || return 0
    find "$1" -type d -name '__pycache__' -prune -exec rm -rf {} + 2>/dev/null
    find "$1" -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete 2>/dev/null
}

clean_tests() {
    [ -d "$1" ] || return 0
    find "$1" -type d \( \
        -name 'tests' -o -name 'test' -o -name 'testing' \
        -o -name '__tests__' -o -name '*-test' -o -name 'test_*' \
    \) -prune -exec rm -rf {} + 2>/dev/null
    find "$1" -type f \( \
        -name 'test_*.py' -o -name '*_test.py' -o -name 'conftest.py' \
    \) -delete 2>/dev/null
    find "$1" -type f \( -name 'pytest.ini' -o -name 'tox.ini' \) -path '*/tests/*' -delete 2>/dev/null
}

clean_docs() {
    [ -d "$1" ] || return 0
    find "$1" -type f \( \
        -name '*.md' -o -name '*.rst' -o -name '*.txt' \
        -name 'CHANGELOG*' -o -name 'CHANGES*' -o -name 'HISTORY*' \
        -o -name 'LICENSE*' -o -name 'NOTICE*' -o -name 'AUTHORS*' \
        -o -name 'CONTRIBUTING*' -o -name 'README*' -o -name 'VERSION*' \
    \) -delete 2>/dev/null
}

clean_distinfo() {
    [ -d "$1" ] || return 0
    find "$1" -type f -name 'RECORD'         -delete 2>/dev/null
    find "$1" -type f -name 'RECORD.json'    -delete 2>/dev/null
    find "$1" -type f -name 'INSTALLER'      -delete 2>/dev/null
    find "$1" -type f -name 'WHEEL'          -delete 2>/dev/null
    find "$1" -type f -name 'top_level.txt'  -delete 2>/dev/null
}

clean_strip() {
    [ -d "$1" ] || return 0
    find "$1" -type f \( -name '*.so' -o -name '*.so.*' \) \
        -exec strip --strip-unneeded {} \; 2>/dev/null
    find "$1" -type f -executable -not -name '*.py' -not -name '*.pyc' \
        -exec strip --strip-unneeded {} \; 2>/dev/null
}

clean_caches() {
    rm -rf /root/.cache /root/.local /root/.config /root/.npm /root/.pip \
           /tmp/* /var/tmp/* /var/cache/* /var/log/* \
           /opt/venv/share /opt/venv/man \
           /opt/staging/awesome-resources/crewAI-examples/docs \
           /opt/staging/awesome-resources/crewAI-tools/docs \
           /opt/staging/awesome-resources/marketplace-crew-template/docs \
           /opt/staging/awesome-resources/Awesome-AI-Agents-HUB-for-CrewAI/docs \
           2>/dev/null
    rm -rf /opt/venv/lib/python3.12/site-packages/pip* \
           /opt/venv/lib/python3.12/site-packages/wheel* \
           2>/dev/null
    rm -f /opt/venv/bin/pip* /opt/venv/bin/wheel \
          2>/dev/null
}

clean_hf_caches() {
    rm -rf /root/.cache/huggingface \
           /root/.cache/torch \
           /root/.cache/ms-playwright \
           /root/.cache/selenium \
           /root/.cache/uv \
           /root/.cache/wheel \
           /root/.cache/pip \
           /root/.cache/docling \
           /root/.cache/onnxruntime \
           /root/.cache/torch_extensions \
           2>/dev/null
}

all_clean() {
    for target in "$@"; do
        echo "  [clean] $target"
        clean_pyc      "$target"
        clean_tests    "$target"
        clean_docs     "$target"
        clean_distinfo "$target"
        clean_strip    "$target"
    done
    clean_caches
    clean_hf_caches
}
CLEANUP_EOF
RUN chmod +x /usr/local/bin/cleanup.sh \
    && /usr/local/bin/cleanup.sh all_clean /opt/venv /opt/staging

# ────────────────────────────────────────────────────────────
#  STAGE 2 — RUNTIME (slim + artefacts from Stage 0 + Stage 1)
#  Phase 20: also bundles Node.js runtime (slim) for Next.js standalone server.
# ────────────────────────────────────────────────────────────
FROM python:${IMAGE_TAG_RUNTIME} AS runtime

# Phase 22 (2026-07-11): Same merged-usr / BuildKit-cache issue.
# Runtime base layer (or its cache) intermittently ships without /bin/sh.
# Without an explicit SHELL directive, the next RUN step fails with
# "exec: '/bin/sh': stat /bin/sh: no such file or directory" at container init.
# /bin/bash is always present in python:3.12-slim-bookworm — pin it.
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PATH="/opt/venv/bin:$PATH" \
    # Phase 20: Next.js telemetry OFF in runtime (Stage 0 already sets it for build).
    # Belt-and-suspenders: the runtime ENV guarantees the webui process never sends
    # anonymous usage data even if the build-time ENV is somehow lost across stages.
    NEXT_TELEMETRY_DISABLED=1

# 1) Runtime libs only — no *-dev packages
#    ca-certificates + curl needed to fetch NodeSource GPG key for nodejs install.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpq5 \
        libxml2 libxslt1.1 \
        libjpeg62-turbo libpng16-16 libwebp7 \
        libfreetype6 libfontconfig1 \
        libsm6 libxext6 libxrender1 libgl1 libglib2.0-0 \
        ca-certificates libstdc++6 \
        tini \
        curl \
        gnupg \
        git \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* /var/cache/apt /var/log/apt /var/log/dpkg.log /tmp/* /var/tmp/*

# 1b) Install Node.js 22 slim from NodeSource — needed by Next.js standalone
#     server (`node /ShizoAI-Studio/webui/server.js`). Slim variant ≈50MB.
RUN mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key \
       | gpg --dearmor -o /etc/apt/keyrings/nodesource.gpg \
    && echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_22.x nodistro main" \
       > /etc/apt/sources.list.d/nodesource.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends nodejs \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* /var/cache/apt /var/log/apt /var/log/dpkg.log /tmp/* /var/tmp/* \
    && node --version && npm --version

# 2) venv from builder
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /usr/local/bin/cleanup.sh /usr/local/bin/cleanup.sh
RUN chmod +x /usr/local/bin/cleanup.sh

# 3) FastAPI code from builder (NO Streamlit, NO upstream Crewai-Studio clone)
COPY --from=builder /opt/staging/api /ShizoAI-Studio/api

# 4) Next.js standalone build from Stage 0
#    Contains server.js + minimal node_modules + .next/static chunks
#    + .next/server/app/*.html (one per route, for the FastAPI SPA fallback
#    on :8080 when Caddy hits the gateway directly — main.py now points at
#    /ShizoAI-Studio/webui/.next/server/app for its UI_BUILD_DIR).
COPY --from=ui-build /opt/staging/webui-standalone /ShizoAI-Studio/webui

# Carry over the cloned awesome-resources from builder → runtime so the
# auto-seed can AST-scan them at container start (Streamlit parity).
COPY --from=builder /opt/staging/awesome-resources /opt/staging/awesome-resources

# 4b) /build/app/ bootstrap scripts (Phase 24, 2026-07-24)
#     Previously the docker-compose `command:` referenced scripts under
#     /build/app/ that were materialised by an external docker volume
#     (`shizoai_build_mount`). After a fresh image rebuild that volume
#     contained the OLD copy of inline_data_parity.py, which had a race
#     condition (ran migrations before the schema existed, skipped them,
#     then seeder hit UndefinedTable errors and inserted 0 rows).
#     Phase 24 fix: bake every shizoai-runtime bootstrap script the
#     compose command references directly into the image so the container
#     is self-sufficient even when the external volume is absent or stale.
RUN mkdir -p /build/app
COPY --from=builder /opt/staging/api/inline_data_parity.py /build/app/inline_data_parity.py

# 5) Static assets (crews, knowledge, config.json — NO .streamlit/config.toml anymore)
RUN mkdir -p /ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai/assets/crews
COPY assets/config.json /ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai/assets/config.json
COPY assets/crews/ /ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai/assets/crews/
COPY assets/crews/ /ShizoAI-Studio/crews/
COPY assets/knowledge/ /ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai/assets/knowledge/
COPY assets/knowledge/ /ShizoAI-Studio/assets/knowledge/

# ============================================================
#  FINALE CLEANUP-PASSAGE
# ============================================================
RUN /usr/local/bin/cleanup.sh all_clean /opt/venv /usr/local/lib/python3.12 \
    && find /usr/local/lib/python3.12 -maxdepth 1 -type d \( \
           -name 'test' -o -name 'lib2to3' -o -name 'idlelib' \
           -o -name 'tkinter' -o -name 'turtledemo' -o -name 'turtle' \
       \) -prune -exec rm -rf {} + 2>/dev/null \
    && rm -rf /usr/local/lib/python3.12/site-packages/pip* \
              /usr/local/lib/python3.12/site-packages/wheel* \
              /usr/local/lib/python3.12/site-packages/setuptools/_vendor \
              /usr/local/lib/python3.12/ensurepip \
              /usr/local/lib/python3.12/distutils \
              /usr/share/doc /usr/share/man /usr/share/locale /usr/share/i18n \
              /usr/share/info /usr/share/lintian /usr/share/linda \
              /usr/share/X11 /usr/share/bash-completion \
              /usr/share/zoneinfo-icu /usr/share/misc \
              /var/cache/* /var/cache/apt /var/cache/debconf \
              /var/lib/dpkg /var/log/* /tmp/* /var/tmp/* \
              /root/.cache /root/.local /root/.config \
              2>/dev/null

# 6) Non-root user
#    chown scoped to runtime dirs (api + webui only — NOT -R over the whole
#    /ShizoAI-Studio tree, because /ShizoAI-Studio/awesome-resources can hold
#    millions of cloned-repo files and chown -R over them takes >5min).
#    Compose bind-mounts set the UID on the workspace at runtime, so we only
#    need the api + webui trees to be readable by `shizoai`.
RUN useradd -m -u 1000 -s /bin/bash shizoai \
    && chown -R shizoai:shizoai /ShizoAI-Studio/api /ShizoAI-Studio/webui \
    && chmod -R u+rX /ShizoAI-Studio/api /ShizoAI-Studio/webui

USER shizoai
WORKDIR /ShizoAI-Studio

# Two ports (Phase 20):
#   3000 — Next.js webui (PUBLIC via Caddy). Browser-facing.
#   8080 — FastAPI gateway (INTERNAL via shared_net). Browser never sees it;
#          Next.js rewrites /api/* → :8080 server-side.
#   8080 in shizoapi container — FastMCP SSE (INTERNAL ONLY, no `ports:` in compose).
EXPOSE 3000 8080

# tini as PID 1
ENTRYPOINT ["/usr/bin/tini", "--"]
# start_studio.py runs side-effects then supervises:
#   - uvicorn main:app --port 8080  (FastAPI gateway, internal)
#   - node /ShizoAI-Studio/webui/server.js -p 3000  (Next.js webui, public)
CMD ["python", "/ShizoAI-Studio/api/start_studio.py"]