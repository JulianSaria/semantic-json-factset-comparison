
# using ubuntu LTS version
FROM ubuntu:22.04 AS builder-image

# avoid stuck build due to user prompt
ARG DEBIAN_FRONTEND=noninteractive
ARG CONFIG_ENDPOINT
ARG API_KEY

RUN apt-get -yq update && \
    apt-get -yq upgrade

RUN apt-get -qqy install python3.11 python3.11-dev python3.11-venv python3-pip python3-wheel build-essential && \
    apt-get -qqy install software-properties-common && \
	apt-get clean && rm -rf /var/lib/apt/lists/*

# create and activate virtual environment
# using final folder name to avoid path issues with packages
RUN python3.11 -m venv /home/semantic-similarity-backend/venv
ENV PATH="/home/semantic-similarity-backend/venv/bin:$PATH"

# install requirements
COPY requirements.txt .
RUN pip3 install --no-cache-dir wheel
RUN pip3 install --no-cache-dir -r requirements.txt

FROM ubuntu:22.04 AS runner-image
RUN apt-get update && apt-get install --no-install-recommends -y python3.11 python3-venv curl && \
	apt-get clean && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home semantic-similarity-backend
COPY --from=builder-image /home/semantic-similarity-backend/venv /home/semantic-similarity-backend/venv

USER root
RUN mkdir /home/semantic-similarity-backend/code
WORKDIR /home/semantic-similarity-backend/code
COPY . .

EXPOSE 5000

# make sure all messages always reach console
ENV PYTHONUNBUFFERED=1
ENV ENV_CONFIG_ENDPOINT=$CONFIG_ENDPOINT
ENV ENV_API_KEY=$API_KEY

# activate virtual environment
ENV VIRTUAL_ENV=/home/semantic-similarity-backend/venv
ENV PATH="/home/semantic-similarity-backend/venv/bin:$PATH"

CMD ["python", "/home/semantic-similarity-backend/code/run.py"]