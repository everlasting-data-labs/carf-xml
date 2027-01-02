# syntax=docker/dockerfile:1

FROM python:3.12-alpine AS builder

WORKDIR /build
COPY pyproject.toml LICENSE README.md ./
COPY src ./src

RUN pip install --no-cache-dir --no-compile --prefix=/install .

FROM python:3.12-alpine

LABEL org.opencontainers.image.title="carf-xml" \
      org.opencontainers.image.description="Zero-dependency OECD CARF v2.0, EU DAC8 & EU DAC7 AEOI XML validator, 35-country TIN checksum verifier, and CSV-to-XML converter." \
      org.opencontainers.image.url="https://carfxml.cuhuuhoang.com/" \
      org.opencontainers.image.documentation="https://carfxml.cuhuuhoang.com/dac8-carf-2027-filing-guide" \
      org.opencontainers.image.source="https://github.com/everlasting-data-labs/carf-xml" \
      org.opencontainers.image.vendor="Everlasting Data Labs" \
      org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1

COPY --from=builder /install /usr/local

# Remove packaging tools from runtime image to minimize size and attack surface
RUN rm -rf /usr/local/lib/python3.12/site-packages/pip* \
           /usr/local/lib/python3.12/site-packages/wheel* \
           /usr/local/lib/python3.12/site-packages/setuptools* \
           /usr/local/lib/python3.12/ensurepip \
           /usr/local/bin/pip* \
           /root/.cache

WORKDIR /data
USER 65534:65534

ENTRYPOINT ["carf-xml"]
CMD ["--help"]
