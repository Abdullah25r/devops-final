# TimePods database image: PostgreSQL 17 with the application schema built in.
FROM postgres:17-bookworm
# Scripts in this folder run once, when the data directory is empty.
# The schema uses IF NOT EXISTS, so the API can safely apply it again.
COPY schema.sql /docker-entrypoint-initdb.d/01-schema.sql
EXPOSE 5432
HEALTHCHECK --interval=5s --timeout=5s --start-period=15s --retries=20 \
  CMD pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB" || exit 1
