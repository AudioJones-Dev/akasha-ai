# API Spec

## MVP Endpoints
- POST /projects
- POST /projects/{id}/media
- POST /media/{id}/analyze
- GET /media/{id}/shots
- GET /projects/{id}/shot-list
- POST /projects/{id}/sequence-recommendations
- POST /recommendations/{id}/approve

## Contract Principle
All AI outputs must include model, timestamp, confidence, and source references.
