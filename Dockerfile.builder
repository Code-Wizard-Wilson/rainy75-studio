FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential git python3 python3-pip python3-venv cmake ninja-build \
      device-tree-compiler protobuf-compiler gperf ccache wget curl xz-utils unzip file \
      libffi-dev libssl-dev ca-certificates && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /work
