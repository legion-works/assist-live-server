FROM python:3.14.10-slim-bookworm@sha256:e60ad028afdcdd14772a3d46decf0eaf616720f9102aeb4397a2045ff6718c3d AS build
WORKDIR /build
RUN pip install --no-cache-dir uv==0.13.1
COPY pyproject.toml uv.lock ./
COPY client/ client/
COPY server/ server/
COPY assets/manifest.json assets/manifest.json
RUN uv sync --locked --no-dev --no-editable --package assist-live-server
COPY tools/check_release.py tools/asset_rights.py tools/check_assets.py tools/
RUN /build/.venv/bin/python tools/check_release.py --write-provenance /build/wheel-provenance.json

FROM python:3.14.10-slim-bookworm@sha256:e60ad028afdcdd14772a3d46decf0eaf616720f9102aeb4397a2045ff6718c3d AS runtime
ARG ASSIST_LIVE_VERSION=0.0.0+local
LABEL org.opencontainers.image.title="assist-live-server" \
      org.opencontainers.image.source="https://github.com/legion-works/assist-live-server" \
      org.opencontainers.image.licenses="Project code: Apache-2.0; third-party components: see /app/THIRD_PARTY_NOTICES.md"
ENV PATH="/build/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ASSIST_LIVE_DATA=/data
ENV ORT_DISABLE_TELEMETRY=1
ENV ASSIST_LIVE_VERSION=${ASSIST_LIVE_VERSION}
RUN groupadd --gid 10001 assist-live && useradd --uid 10001 --gid 10001 --no-create-home assist-live \
    && mkdir /data && chown 10001:10001 /data
COPY --from=build /build/.venv /build/.venv
COPY --from=build /build/wheel-provenance.json /app/wheel-provenance.json
WORKDIR /app
COPY LICENSE THIRD_PARTY_NOTICES.md ./
COPY docs/corresponding-source.md ./CORRESPONDING_SOURCE.md
COPY assets/licenses/espeak-ng/COPYING.UCD ./licenses/espeak-ng/COPYING.UCD
COPY assets/licenses/libtashkeel/LICENSE ./licenses/libtashkeel/LICENSE
RUN dpkg-query -W -f='${binary:Package}\t${Version}\t${source:Package}\t${source:Version}\n' > debian-source-packages.tsv
USER 10001:10001
EXPOSE 8099/tcp
VOLUME ["/data"]
HEALTHCHECK --interval=30s --timeout=5s --start-period=10m CMD ["assist-live-server", "--healthcheck"]
CMD ["assist-live-server"]

FROM runtime AS app
USER root
COPY assist-live-server/run.py /app/run.py
LABEL io.hass.type="addon" io.hass.name="assist-live-server" \
      io.hass.description="Experimental realtime voice server" \
      io.hass.url="https://github.com/legion-works/assist-live-server"
ENTRYPOINT ["python", "/app/run.py"]

FROM runtime AS service
USER 10001:10001
