# Project Summary
This system is a globally-distributed, active-active reselling price intelligence platform on Azure that ingests marketplace data from multiple sources, serves a public browse-and-track experience, and demonstrates measurable regional failover and defense against realistic attacks. Built as infrastructure-as-code, developed locally, and deployed to Azure for validation.

## Project Diagram
(will probably put this in architecture.md)


## Running locally

### With Docker (recommended)
docker compose --env-file .env -f docker/docker-compose.yml up --build

### Without Docker (for development / IDE support)
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt