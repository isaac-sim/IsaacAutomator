# Dockerfile for runnig and distributing the app

FROM ubuntu:24.04

ARG WITH_PACKER=1

ENV DEBIAN_FRONTEND=noninteractive
ENV force_color_prompt=yes

# paths for python
ENV PYTHONPATH=/app:/app/lib:/app/src:/app/py:/app/python:/app/cli:/app/utils:/app/tests

# misc
RUN apt-get update && apt-get install -qy \
    software-properties-common \
    apt-transport-https \
    ca-certificates \
    openssh-client \
    lsb-release \
    python3-pip \
    apt-utils \
    dnsutils \
    gnupg \
    unzip \
    rsync \
    curl \
    nano \
    wget \
    gpg \
    jq

# hashicorp sources
RUN wget -O- https://apt.releases.hashicorp.com/gpg | \
    gpg --dearmor | \
    tee /usr/share/keyrings/hashicorp-archive-keyring.gpg > /dev/null

RUN echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(grep -oP '(?<=UBUNTU_CODENAME=).*' /etc/os-release || lsb_release -cs) main" | tee /etc/apt/sources.list.d/hashicorp.list

RUN apt-get update

# terraform
# pinned to the last release before 2026-12-05 (HashiCorp security bulletin HCSEC-2026-64), like packer
RUN apt-get install -qy terraform=1.17.3-1

# install packer & plugins (only copy the files needed for packer init)
# packer pinned and its plugins capped at their last releases before 2026-12-05 (HCSEC-2026-64)
COPY src/packer/azure/isaac-workstation.pkr.hcl /tmp/app/src/packer/azure/
COPY src/packer/aws/isaac-workstation.pkr.hcl /tmp/app/src/packer/aws/
COPY src/packer/gcp/isaac-workstation.pkr.hcl /tmp/app/src/packer/gcp/
RUN if [ "$WITH_PACKER" = "1" ]; then \
    apt-get install -yq packer=1.16.3-1; \
    (cd /tmp/app/src/packer/azure && packer init isaac-workstation.pkr.hcl) \
    && (cd /tmp/app/src/packer/aws && packer init isaac-workstation.pkr.hcl) \
    && (cd /tmp/app/src/packer/gcp && packer init isaac-workstation.pkr.hcl); \
    else \
    echo "Skipping Packer installation"; \
    fi

# azure command line
RUN curl -sL https://aka.ms/InstallAzureCLIDeb | bash
# store azure credentials in a persistent location
RUN ln -s /app/state/.azure /root/.azure

# create dir if it doesnt exist
RUN echo "mkdir -p /app/state/.azure" >> /root/.bashrc

# pip
RUN pip install --break-system-packages "click>=8.1" randomname pwgen debugpy

# ansible
ENV ANSIBLE_FORCE_COLOR=true
# for some reason, the ansible.cfg file is not being picked up on Windows
ENV ANSIBLE_CONFIG="/app/src/ansible/ansible.cfg"
RUN pip install --break-system-packages ansible
RUN ansible-galaxy collection install community.docker

# gcloud
# @see https://cloud.google.com/sdk/docs/install
RUN apt-get install -yq apt-transport-https ca-certificates gnupg
RUN echo "deb [signed-by=/usr/share/keyrings/cloud.google.gpg] https://packages.cloud.google.com/apt cloud-sdk main" | tee -a /etc/apt/sources.list.d/google-cloud-sdk.list
RUN curl -fsSL https://packages.cloud.google.com/apt/doc/apt-key.gpg | gpg --dearmor -o /usr/share/keyrings/cloud.google.gpg
RUN apt-get update && apt-get install -yq google-cloud-cli
RUN mkdir -p /root/.config && ln -s /app/state/.gcp /root/.config/gcloud
RUN echo "mkdir -p /app/state/.gcp" >> /root/.bashrc

# alibaba cloud cli
# @see https://github.com/aliyun/aliyun-cli#installation
RUN /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/aliyun/aliyun-cli/HEAD/install.sh)"
RUN aliyun auto-completion

# aws cli
# @see https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html
WORKDIR /tmp
RUN case "$(dpkg --print-architecture)" in \
    amd64) curl -sS "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip" ;; \
    arm64) curl -sS "https://awscli.amazonaws.com/awscli-exe-linux-aarch64.zip" -o "awscliv2.zip" ;; \
    esac
RUN unzip awscliv2.zip
RUN ./aws/install
# store aws credentials in a persistent location
RUN ln -s /app/state/.aws /root/.aws
RUN echo "mkdir -p /app/state/.aws" >> /root/.bashrc

# copy app code into container
COPY . /app

# store bash history in the state directory
RUN echo 'export HISTFILE=/app/state/.bash_history' >> /root/.bashrc && \
    echo 'export HISTSIZE=10000' >> /root/.bashrc && \
    echo 'export HISTFILESIZE=20000' >> /root/.bashrc && \
    echo 'shopt -s histappend' >> /root/.bashrc && \
    echo 'export PROMPT_COMMAND="history -a; ${PROMPT_COMMAND}"' >> /root/.bashrc

# bash completions
RUN echo 'source /app/.completions' >> /root/.bashrc

# customoize bash prompt
RUN echo "export PS1='\[\033[01;33m\][Isaac Automator \[\033[00;33m\]\${VERSION}\[\033[01;33m\]]\[\033[00m\]\[\033[00m\]:\w\$ \[\033[00m\]'" >>  /root/.bashrc
WORKDIR /app

ENTRYPOINT [ "/bin/sh", "-c" ]

ENV VERSION="v5.0.1"

# Keep Terraform's working data (.terraform: provider plugins + modules) OFF the
# bind-mounted /app. On macOS, Docker Desktop's VirtioFS bind mount cannot reliably
# execute the downloaded provider binaries (exec format errors) or read freshly
# written module metadata, which breaks `terraform apply`. A container-local path
# avoids this and is harmless on Linux (plugins just re-download per container).
ENV TF_DATA_DIR=/opt/tf-data
