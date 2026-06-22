# R-RECO-SEARCH

- Endpoint: `GET /recommendationOrchestrator/search`
- Query input:
  - `query` required, non-empty
  - `topk` optional, integer
- Expected:
  - invalid `query` -> HTTP 400 / error
  - valid `query` -> HTTP 200 / success

# R-USER-LOGIN

- Endpoint: `POST /users/login`
- Body input:
  - `username` required
  - `password` required
- Expected:
  - valid credentials -> HTTP 200
  - wrong credentials / missing field -> HTTP 4xx + error

# R-PAPER-LIST

- Endpoint: `GET /papers/list`
- Query input:
  - `page` optional, positive integer
  - `page_size` optional, positive integer
- Expected:
  - valid pagination -> HTTP 200 + data list
  - invalid pagination -> HTTP 400 + error

