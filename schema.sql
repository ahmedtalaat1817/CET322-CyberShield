CREATE TABLE IF NOT EXISTS quiz_results (
    id UUID PRIMARY KEY,
    score SMALLINT NOT NULL,
    total SMALLINT NOT NULL CHECK (total > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (score >= 0 AND score <= total)
);
