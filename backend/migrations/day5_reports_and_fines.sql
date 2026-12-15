ALTER TABLE fines
ADD COLUMN IF NOT EXISTS daily_rate
DOUBLE PRECISION NOT NULL DEFAULT 0;
 
ALTER TABLE fines
ADD COLUMN IF NOT EXISTS withdrawn_date DATE NULL;
 
ALTER TABLE fines
ADD COLUMN IF NOT EXISTS withdrawn_by INTEGER NULL;
 
ALTER TABLE fines
ADD COLUMN IF NOT EXISTS withdrawal_reason VARCHAR(255) NULL;
 
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'fk_fines_withdrawn_by'
    ) THEN
        ALTER TABLE fines
        ADD CONSTRAINT fk_fines_withdrawn_by
        FOREIGN KEY (withdrawn_by)
        REFERENCES users(user_id)
        ON DELETE SET NULL;
    END IF;
END
$$;
 
CREATE INDEX IF NOT EXISTS ix_fines_status
ON fines(status);
 
CREATE INDEX IF NOT EXISTS ix_fines_withdrawn_by
ON fines(withdrawn_by);
 
COMMIT;
