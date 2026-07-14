# Design Decisions
A log of the engineering decisions made during this project. All entries are final and can only be editted by adding a new one. Format very loosely follows ADR (Architecture Decision Record) conventions. 

## 14/07/2026 service code under src/ rather than top-level folders

**COntext** 
First plan called for separate top-level folders per service 

**Decicion** 
All service code is under 'src/' and a 'src/common/' for shared normalization and schema code.

**Consequences**
- Easier navigation and shorter import paths for shared code.
- If the project grows larger, may need to revisit.