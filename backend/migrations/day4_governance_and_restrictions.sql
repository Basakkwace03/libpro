ALTER TABLE public.users
ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;
 
ALTER TABLE public.users
ADD COLUMN IF NOT EXISTS status_changed_at TIMESTAMP NULL;
 
ALTER TABLE public.users
ADD COLUMN IF NOT EXISTS status_changed_by INTEGER NULL;
 
ALTER TABLE public.users
ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMP NULL;
 
ALTER TABLE public.users
ADD COLUMN IF NOT EXISTS last_activity_at TIMESTAMP NULL;
 
ALTER TABLE public.users
ADD COLUMN IF NOT EXISTS automatically_deactivated BOOLEAN NOT NULL DEFAULT FALSE;
 
ALTER TABLE public.users
ADD COLUMN IF NOT EXISTS deactivation_reason VARCHAR(255) NULL;
 
UPDATE public.users
SET last_activity_at = CURRENT_TIMESTAMP
WHERE last_activity_at IS NULL;
 
ALTER TABLE public.books
ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP NULL;
 
ALTER TABLE public.books
ADD COLUMN IF NOT EXISTS deleted_by INTEGER NULL;
 
ALTER TABLE public.books
ADD COLUMN IF NOT EXISTS deletion_reason VARCHAR(255) NULL;
 
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'fk_books_deleted_by'
    ) THEN
        ALTER TABLE public.books
        ADD CONSTRAINT fk_books_deleted_by
        FOREIGN KEY (deleted_by)
        REFERENCES public.users(user_id)
        ON DELETE SET NULL;
    END IF;
END $$;
 
CREATE TABLE IF NOT EXISTS public.audit_logs (
    audit_id SERIAL PRIMARY KEY,
    actor_user_id INTEGER NULL REFERENCES public.users(user_id) ON DELETE SET NULL,
    actor_role VARCHAR(30) NOT NULL DEFAULT 'SYSTEM',
    action VARCHAR(60) NOT NULL,
    module VARCHAR(60) NOT NULL,
    record_type VARCHAR(60) NOT NULL,
    record_id INTEGER NULL,
    description VARCHAR(255) NOT NULL,
    previous_data TEXT NULL,
    new_data TEXT NULL,
    reason VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
 
CREATE TABLE IF NOT EXISTS public.trash_records (
    trash_id SERIAL PRIMARY KEY,
    record_type VARCHAR(60) NOT NULL,
    record_id INTEGER NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    snapshot TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Deleted',
    deleted_by INTEGER NULL REFERENCES public.users(user_id) ON DELETE SET NULL,
    deleted_by_role VARCHAR(30) NOT NULL,
    deletion_reason VARCHAR(255) NOT NULL,
    deleted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    restored_by INTEGER NULL REFERENCES public.users(user_id) ON DELETE SET NULL,
    restored_at TIMESTAMP NULL,
    restoration_reason VARCHAR(255) NULL,
    purged_by INTEGER NULL REFERENCES public.users(user_id) ON DELETE SET NULL,
    purged_at TIMESTAMP NULL,
    purge_reason VARCHAR(255) NULL
);
 
CREATE INDEX IF NOT EXISTS ix_audit_logs_created_at
ON public.audit_logs(created_at);
 
CREATE INDEX IF NOT EXISTS ix_audit_logs_action
ON public.audit_logs(action);
 
CREATE INDEX IF NOT EXISTS ix_audit_logs_module
ON public.audit_logs(module);
 
CREATE INDEX IF NOT EXISTS ix_trash_records_status
ON public.trash_records(status);
 
CREATE INDEX IF NOT EXISTS ix_trash_records_deleted_at
ON public.trash_records(deleted_at);
 
CREATE INDEX IF NOT EXISTS ix_users_last_activity_at
ON public.users(last_activity_at);
 
COMMIT;
