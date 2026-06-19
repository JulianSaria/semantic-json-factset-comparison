#!/bin/bash
if [ -n "$ENV_CONFIG_ENDPOINT" ] && [ -n "$ENV_API_KEY" ]; then
  curl $ENV_CONFIG_ENDPOINT -H "x-api-key: $ENV_API_KEY" > /home/semantic-similarity-backend/code/config/config.yaml
else
  echo "ENV_CONFIG_ENDPOINT or the ENV_API_KEY environment variable are not available!"
fi
python ./semantic-similarity-backend/run.py