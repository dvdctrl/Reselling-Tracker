# Design Decisions
A log of the engineering decisions made during this project. All entries are final and can only be editted by adding a new one. Format very loosely follows ADR (Architecture Decision Record) conventions. 

## 14/07/2026 Service code under src/ rather than top-level folders

**Context** 
First plan called for separate top-level folders per service 

**Decicion** 
All service code is under 'src/' and a 'src/common/' for shared normalization and schema code.

**Consequences**
- Easier navigation and shorter import paths for shared code.
- If the project grows larger, may need to revisit.

## 15/07/2026 Python and FastAPI for the app and ingestion layer

**Context** 
I needed to pick between java (which i've used before for courework) and python for the API, ingestion, and synthetic generator

**Decision**
Python with FastAPI for the API, plain Python for ingestion and the synthetic generator. Pydantic for the shared schema and normalization in 'src/common/'. Ultimately python is easier to write and with the focus of the project being the architecture not the app that is what i landed on.

**Consequences**
- Faster to write and iterate; pydantic is close to purpose-built for the normalization layer.
- Smaller Docker images, faster local rebuild loop.
- Locks in the Python ecosystem for the whole project.

**Decision**
Made a non-root user (app) in app container in case of any vulnerabilities.

Day 1 complete 
working local stack: both postgress and FastApi app stub working on the compose network with reachable endpoints.