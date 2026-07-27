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

## 27/07/2026 flat listing model and normalization for the common layer
**Decision**
Flat listing model. both data sources (ebay and synthetic) land in a single model. The flat model does not foreclose a later split: adding a product_id foreign key later is an additive change that does not require migrating existing data.

**Consequences**
Simpler schema and faster to build.

**DEcision**
Natural key: (source, source_item_id, observed_at)
No UUIDs used becuase source is part of the key. multi-region writers do not need to coordinate ID generation across regions to avoid collisions.

**Consequences**
- Multi-region writers do not need to coordinate ID generation.
- If we ever need source-independent identity, a UUID can be added as a secondary identifier without changing the primary key.

**Decision** 
prices are stored as decimal. Currency conversion is deferred to query time as floats cannot exactly represent base-10 fractions

**Consequences**
- Financial arithmetic is exact throughout the pipeline.
- Filtering by currency is the default expected pattern in the API layer.

**Decision**
All datetime fields are validated at the model boundary and rejected if naive. Aware datetimes are normalized to UTC on ingestion.

**Consequences** 
- Correct ordering across regions is guaranteed by construction.

**Decision** 
Validation failures at the ingestion boundary do not raise. They produce a DeadLetter capturing the raw payload plus the Pydantic error. Ingesters return a NormalizationResult containing both ok and failed lists.

**Consequences**
- The 'NormalizationResult.failure_rate' property is exposed for future alerting on schema drift.
- Non-ValidationError exceptions still propagate. Only Pydantic validation failures are quarantined.

**Decision** 
A pytest-based test suite lives at tests/, mirroring the src/ directory structure. Test files span model validation, normalization behaviour, and json roundtrip serialization.

**Consequences**
- Any regression to the normalization layer surfaces immediately during local development.
- Test files add roughly 500 lines of code that must be maintained alongside production changes.

Day 2 complete 
49 tests passing, contract verified end-to-end. 