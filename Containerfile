ARG FEDORA_VERSION=45

# Build context staged separately so the final image carries no stray files.
FROM scratch AS ctx
COPY build_files /build_files
COPY secureboot /secureboot
COPY packages.txt /packages.txt

FROM quay.io/fedora/fedora-kinoite:${FEDORA_VERSION}

# Firn version (YY.MM.DD), set by CI. Local test builds get a placeholder.
ARG FIRN_VERSION=0.0.0-local

# udev rules, module-load config, etc. land in /usr/lib so they ship in the image.
COPY system_files/ /

RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=secret,id=akmod_key \
    FIRN_VERSION="${FIRN_VERSION}" bash /ctx/build_files/build.sh

RUN if command -v bootc >/dev/null 2>&1; then bootc container lint; fi

LABEL org.opencontainers.image.source="https://github.com/robmaurizio/firn-linux" \
      org.opencontainers.image.licenses="Apache-2.0"