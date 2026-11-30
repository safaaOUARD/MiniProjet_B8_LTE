# Mini-projet B8 — ns-3.42 + 5G-LENA (module nr) + scénarios NR du projet.
#
# Construire (depuis la racine du projet, pas depuis nr/) :
#   docker build -f nr/Dockerfile -t b8-nr .
#
# Lancer un shell avec les résultats montés dans le dossier du projet (PowerShell) :
#   docker run --rm -it -v "${PWD}/results_nr:/work/results_nr" -v "${PWD}/results:/work/results" b8-nr
#
# Compatibilité (tableau du dépôt cttc-lena/nr) : ns-3.42 <-> 5G-LENA v3.1, v3.2 ou v3.3.
FROM ubuntu:22.04

ARG DEBIAN_FRONTEND=noninteractive
ARG NS3_TAG=ns-3.42
ARG NR_TAG=v3.3.1

RUN apt-get update && apt-get install -y --no-install-recommends \
        g++ cmake ninja-build make pkg-config ccache \
        python3 python3-pip git ca-certificates \
        libsqlite3-dev libxml2-dev libgsl-dev libeigen3-dev \
        python3-numpy python3-pandas python3-scipy python3-matplotlib \
    && rm -rf /var/lib/apt/lists/*

# Même arborescence que le projet : /work/ns3/ns-3.42, /work/scripts, /work/results_nr...
WORKDIR /work
RUN mkdir -p ns3 \
    && git -c http.version=HTTP/1.1 clone --depth 1 --branch ${NS3_TAG} \
        https://gitlab.com/nsnam/ns-3-dev.git ns3/ns-3.42 \
    && git -c http.version=HTTP/1.1 clone --depth 1 --branch ${NR_TAG} \
        https://gitlab.com/cttc-lena/nr.git ns3/ns-3.42/contrib/nr

WORKDIR /work/ns3/ns-3.42

# 1) Noyau ns-3 + module nr : couche mise en cache (longue : 20 à 40 min), sans nos scénarios
RUN ./ns3 configure -d optimized --disable-tests --disable-examples --disable-python \
    && ./ns3 build

# 2) Nos scénarios : seule cette couche est reconstruite quand on modifie nr/*.cc
COPY nr/nr-port-common.h nr/s1_validation_nr.cc nr/s2_charge_grues_nr.cc \
     nr/s3_ordonnanceurs_nr.cc scratch/
RUN ./ns3 build s1_validation_nr s2_charge_grues_nr s3_ordonnanceurs_nr \
    && ls build/scratch | grep -E "ns3.42-s[123]_.*_nr-optimized"

# 3) Scripts d'analyse (le lanceur attend ns3/ns-3.42 à côté de scripts/)
WORKDIR /work
COPY scripts/run_all_nr.py scripts/compare_lte_nr.py scripts/

CMD ["bash"]
