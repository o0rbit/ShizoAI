-- Migration 010: convert env_vars.value_encrypted from TEXT to BYTEA
-- Bug-O-fix (2026-07-17): Fernet ciphertext is bytes, not text. The original
-- schema declared value_encrypted as TEXT and the app code passes a `bytes`
-- param to SQLAlchemy text() — psycopg2 encodes bytes as a hex-escape
-- string (e.g. backslash-x-67414141...) which Fernet.decrypt() then
-- rejects. Switch the column type to BYTEA so bytes are stored byte-for-byte.
--
-- See: env_store.create_env_var (INSERT) and env_store.update_env_var
-- (UPDATE) — both CAST \:v / \:v_enc to bytea now.

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name='env_vars' AND column_name='value_encrypted'
          AND data_type='text'
    ) THEN
        -- Existing rows are the psycopg2 hex-escape format
        -- (a leading backslash followed by 'x' then hex digits).
        -- decode() on that exact format returns bytea directly.
        ALTER TABLE env_vars
            ALTER COLUMN value_encrypted TYPE BYTEA
            USING decode(value_encrypted, 'escape');
    END IF;
END $$;
