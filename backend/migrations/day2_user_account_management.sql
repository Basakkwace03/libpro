ALTER TABLE users
    ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;
 
ALTER TABLE users
    ADD COLUMN IF NOT EXISTS status_changed_at TIMESTAMP NULL;
 
ALTER TABLE users
    ADD COLUMN IF NOT EXISTS status_changed_by INTEGER NULL;
 
CREATE TABLE IF NOT EXISTS user_status_logs (
    log_id SERIAL PRIMARY KEY,
    target_user_id INTEGER NOT NULL,
    performed_by INTEGER NULL,
    action VARCHAR(20) NOT NULL,
    reason VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_user_status_logs_target
        FOREIGN KEY (target_user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_user_status_logs_actor
        FOREIGN KEY (performed_by)
        REFERENCES users(user_id)
        ON DELETE SET NULL
);
 
CREATE INDEX IF NOT EXISTS ix_user_status_logs_target_user_id
    ON user_status_logs(target_user_id);
 
CREATE INDEX IF NOT EXISTS ix_user_status_logs_performed_by
    ON user_status_logs(performed_by);
 
CREATE INDEX IF NOT EXISTS ix_user_status_logs_created_at
    ON user_status_logs(created_at);
 
UPDATE users
SET is_active = TRUE
WHERE is_active IS NULL;
 
COMMIT;
