FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        cmake \
        git \
        libgomp1 \
        python3 \
        python3-dev \
        python3-distutils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src

COPY third_party/solvers/TexasSolver-console/ /src/TexasSolver-console/
COPY docker/texas-solver/export.sh /usr/local/bin/export-texas-solver

RUN chmod +x /usr/local/bin/export-texas-solver \
    && cmake -S /src/TexasSolver-console -B /src/TexasSolver-console/build -DCMAKE_BUILD_TYPE=Release \
    && cmake --build /src/TexasSolver-console/build --target install --parallel

CMD ["/usr/local/bin/export-texas-solver"]
