# Changelog

## Unreleased

Tidy work for a repo that is easy to study. Visitor copy, totals, and answers stayed the same.

- Moved the visitor page from `demo/` to `apps/demo/` (#143).
- Made `apps/demo/app.py` the entry, and split the mixed route and page files (#144).
- Split the receipt answer logic into short files, and named the client folders (#145).
- Moved the tests to `tests/` and grouped them to match the source (#146).
- Moved the app image file to `deploy/Dockerfile`, and tidied the env template and forms (#147).

Deploy notes for this series:

- The image file is now `deploy/Dockerfile`. Build from the repo root with `docker build -f deploy/Dockerfile .`.
- Compose still builds with context at the repo root.
- On the server after the pull, remove the leftover untracked `demo/` folder, then run `docker compose --env-file .env -f deploy/docker-compose.yml up --build -d`.
