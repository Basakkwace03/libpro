from sqlalchemy import text
from sqlalchemy.engine import Engine
 
 
DAY1_STATEMENTS = [
    """
    ALTER TABLE fines
    ADD COLUMN IF NOT EXISTS daily_rate
    DOUBLE PRECISION NOT NULL DEFAULT 0
    """,
]
 
 
DAY4_STATEMENTS = [
    """
    ALTER TABLE users
    ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE
    """,
    """
    ALTER TABLE users
    ADD COLUMN IF NOT EXISTS status_changed_at TIMESTAMP NULL
    """,
    """
    ALTER TABLE users
    ADD COLUMN IF NOT EXISTS status_changed_by INTEGER NULL
    """,
    """
    ALTER TABLE users
    ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMP NULL
    """,
    """
    ALTER TABLE users
    ADD COLUMN IF NOT EXISTS last_activity_at TIMESTAMP NULL
    """,
    """
    ALTER TABLE users
    ADD COLUMN IF NOT EXISTS automatically_deactivated
    BOOLEAN NOT NULL DEFAULT FALSE
    """,
    """
    ALTER TABLE users
    ADD COLUMN IF NOT EXISTS deactivation_reason VARCHAR(255) NULL
    """,
    """
    UPDATE users
    SET last_activity_at = CURRENT_TIMESTAMP
    WHERE last_activity_at IS NULL
    """,
    """
    ALTER TABLE books
    ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP NULL
    """,
    """
    ALTER TABLE books
    ADD COLUMN IF NOT EXISTS deleted_by INTEGER NULL
    """,
    """
    ALTER TABLE books
    ADD COLUMN IF NOT EXISTS deletion_reason VARCHAR(255) NULL
    """,
    """
    DO $$
    BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint
            WHERE conname = 'fk_books_deleted_by'
        ) THEN
            ALTER TABLE books
            ADD CONSTRAINT fk_books_deleted_by
            FOREIGN KEY (deleted_by)
            REFERENCES users(user_id)
            ON DELETE SET NULL;
        END IF;
    END
    $$
    """,
    """
    CREATE TABLE IF NOT EXISTS user_status_logs (
        log_id SERIAL PRIMARY KEY,
        target_user_id INTEGER NOT NULL
            REFERENCES users(user_id) ON DELETE CASCADE,
        performed_by INTEGER NULL
            REFERENCES users(user_id) ON DELETE SET NULL,
        action VARCHAR(20) NOT NULL,
        reason VARCHAR(255) NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_logs (
        audit_id SERIAL PRIMARY KEY,
        actor_user_id INTEGER NULL
            REFERENCES users(user_id) ON DELETE SET NULL,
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
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS trash_records (
        trash_id SERIAL PRIMARY KEY,
        record_type VARCHAR(60) NOT NULL,
        record_id INTEGER NOT NULL,
        display_name VARCHAR(255) NOT NULL,
        snapshot TEXT NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'Deleted',
        deleted_by INTEGER NULL
            REFERENCES users(user_id) ON DELETE SET NULL,
        deleted_by_role VARCHAR(30) NOT NULL,
        deletion_reason VARCHAR(255) NOT NULL,
        deleted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        restored_by INTEGER NULL
            REFERENCES users(user_id) ON DELETE SET NULL,
        restored_at TIMESTAMP NULL,
        restoration_reason VARCHAR(255) NULL,
        purged_by INTEGER NULL
            REFERENCES users(user_id) ON DELETE SET NULL,
        purged_at TIMESTAMP NULL,
        purge_reason VARCHAR(255) NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS ix_audit_logs_created_at ON audit_logs(created_at)",
    "CREATE INDEX IF NOT EXISTS ix_audit_logs_action ON audit_logs(action)",
    "CREATE INDEX IF NOT EXISTS ix_audit_logs_module ON audit_logs(module)",
    "CREATE INDEX IF NOT EXISTS ix_trash_records_status ON trash_records(status)",
    "CREATE INDEX IF NOT EXISTS ix_trash_records_deleted_at ON trash_records(deleted_at)",
    "CREATE INDEX IF NOT EXISTS ix_users_last_activity_at ON users(last_activity_at)",
]
 
 
DAY5_STATEMENTS = [
    """
    ALTER TABLE fines
    ADD COLUMN IF NOT EXISTS daily_rate
    DOUBLE PRECISION NOT NULL DEFAULT 0
    """,
    """
    ALTER TABLE fines
    ADD COLUMN IF NOT EXISTS withdrawn_date DATE NULL
    """,
    """
    ALTER TABLE fines
    ADD COLUMN IF NOT EXISTS withdrawn_by INTEGER NULL
    """,
    """
    ALTER TABLE fines
    ADD COLUMN IF NOT EXISTS withdrawal_reason VARCHAR(255) NULL
    """,
    """
    DO $$
    BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint
            WHERE conname = 'fk_fines_withdrawn_by'
        ) THEN
            ALTER TABLE fines
            ADD CONSTRAINT fk_fines_withdrawn_by
            FOREIGN KEY (withdrawn_by)
            REFERENCES users(user_id)
            ON DELETE SET NULL;
        END IF;
    END
    $$
    """,
    "CREATE INDEX IF NOT EXISTS ix_fines_status ON fines(status)",
    "CREATE INDEX IF NOT EXISTS ix_fines_withdrawn_by ON fines(withdrawn_by)",
]
 
 
def _execute_statements(engine: Engine, statements: list[str]) -> None:
    if engine.dialect.name != "postgresql":
        return
 
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
 
 
def apply_day1_migration(engine: Engine) -> None:
    _execute_statements(engine, DAY1_STATEMENTS)
 
 
def apply_day4_migration(engine: Engine) -> None:
    _execute_statements(engine, DAY4_STATEMENTS)
 
 
def apply_day5_migration(engine: Engine) -> None:
    _execute_statements(engine, DAY5_STATEMENTS)


DAY6_STATEMENTS = [
    """
    ALTER TABLE books
    ADD COLUMN IF NOT EXISTS edition VARCHAR(100)
    NOT NULL DEFAULT 'Not specified'
    """,
    """
    ALTER TABLE books
    ADD COLUMN IF NOT EXISTS description TEXT
    NOT NULL DEFAULT 'No description provided.'
    """,
    """
    UPDATE books
    SET publisher = 'Not specified'
    WHERE publisher IS NULL OR BTRIM(publisher) = ''
    """,
    """
    UPDATE books
    SET category = 'Uncategorized'
    WHERE category IS NULL OR BTRIM(category) = ''
    """,
    """
    UPDATE books
    SET publication_year = EXTRACT(YEAR FROM CURRENT_DATE)::INTEGER
    WHERE publication_year IS NULL
    """,
    "ALTER TABLE books ALTER COLUMN publisher SET NOT NULL",
    "ALTER TABLE books ALTER COLUMN category SET NOT NULL",
    "ALTER TABLE books ALTER COLUMN publication_year SET NOT NULL",
    """
    CREATE TABLE IF NOT EXISTS book_copies (
        copy_id SERIAL PRIMARY KEY,
        book_id INTEGER NOT NULL
            REFERENCES books(book_id) ON DELETE CASCADE,
        barcode VARCHAR(80) NOT NULL UNIQUE,
        copy_number INTEGER NOT NULL,
        shelf_location VARCHAR(120) NULL,
        condition VARCHAR(30) NOT NULL DEFAULT 'Good',
        status VARCHAR(30) NOT NULL DEFAULT 'Available',
        acquisition_date DATE NULL DEFAULT CURRENT_DATE,
        is_active BOOLEAN NOT NULL DEFAULT TRUE,
        withdrawn_at TIMESTAMP NULL,
        withdrawn_by INTEGER NULL
            REFERENCES users(user_id) ON DELETE SET NULL,
        withdrawal_reason VARCHAR(255) NULL,
        CONSTRAINT uq_book_copy_number UNIQUE (book_id, copy_number)
    )
    """,
    """
    ALTER TABLE borrows
    ADD COLUMN IF NOT EXISTS copy_id INTEGER NULL
    """,
    """
    ALTER TABLE reservations
    ADD COLUMN IF NOT EXISTS copy_id INTEGER NULL
    """,
    """
    DO $$
    BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint
            WHERE conname = 'fk_borrows_copy_id'
        ) THEN
            ALTER TABLE borrows
            ADD CONSTRAINT fk_borrows_copy_id
            FOREIGN KEY (copy_id)
            REFERENCES book_copies(copy_id)
            ON DELETE SET NULL;
        END IF;
    END
    $$
    """,
    """
    DO $$
    BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint
            WHERE conname = 'fk_reservations_copy_id'
        ) THEN
            ALTER TABLE reservations
            ADD CONSTRAINT fk_reservations_copy_id
            FOREIGN KEY (copy_id)
            REFERENCES book_copies(copy_id)
            ON DELETE SET NULL;
        END IF;
    END
    $$
    """,
    "CREATE INDEX IF NOT EXISTS ix_book_copies_book_id ON book_copies(book_id)",
    "CREATE INDEX IF NOT EXISTS ix_book_copies_barcode ON book_copies(barcode)",
    "CREATE INDEX IF NOT EXISTS ix_book_copies_status ON book_copies(status)",
    "CREATE INDEX IF NOT EXISTS ix_borrows_copy_id ON borrows(copy_id)",
    "CREATE INDEX IF NOT EXISTS ix_reservations_copy_id ON reservations(copy_id)",
    """
    INSERT INTO book_copies (
        book_id,
        barcode,
        copy_number,
        shelf_location,
        condition,
        status,
        acquisition_date,
        is_active
    )
    SELECT
        books.book_id,
        'LP-' || LPAD(books.book_id::TEXT, 6, '0') || '-' ||
            LPAD(copy_series.copy_number::TEXT, 4, '0'),
        copy_series.copy_number,
        books.location,
        'Good',
        'Available',
        CURRENT_DATE,
        TRUE
    FROM books
    CROSS JOIN LATERAL generate_series(
        1,
        GREATEST(books.total_copies, 0)
    ) AS copy_series(copy_number)
    ON CONFLICT DO NOTHING
    """,
    """
    WITH open_borrows AS (
        SELECT
            borrow_id,
            book_id,
            ROW_NUMBER() OVER (
                PARTITION BY book_id ORDER BY borrow_id
            ) AS sequence_number
        FROM borrows
        WHERE return_date IS NULL AND copy_id IS NULL
    ),
    available_copies AS (
        SELECT
            copy_id,
            book_id,
            ROW_NUMBER() OVER (
                PARTITION BY book_id ORDER BY copy_number
            ) AS sequence_number
        FROM book_copies
        WHERE is_active = TRUE AND status = 'Available'
    )
    UPDATE borrows
    SET copy_id = available_copies.copy_id
    FROM open_borrows
    JOIN available_copies
      ON available_copies.book_id = open_borrows.book_id
     AND available_copies.sequence_number = open_borrows.sequence_number
    WHERE borrows.borrow_id = open_borrows.borrow_id
    """,
    """
    UPDATE book_copies
    SET status = 'Borrowed'
    WHERE copy_id IN (
        SELECT copy_id
        FROM borrows
        WHERE return_date IS NULL AND copy_id IS NOT NULL
    )
    """,
    """
    WITH ready_reservations AS (
        SELECT
            reservation_id,
            book_id,
            ROW_NUMBER() OVER (
                PARTITION BY book_id ORDER BY reservation_id
            ) AS sequence_number
        FROM reservations
        WHERE status = 'Ready for Pickup' AND copy_id IS NULL
    ),
    available_copies AS (
        SELECT
            copy_id,
            book_id,
            ROW_NUMBER() OVER (
                PARTITION BY book_id ORDER BY copy_number
            ) AS sequence_number
        FROM book_copies
        WHERE is_active = TRUE AND status = 'Available'
    )
    UPDATE reservations
    SET copy_id = available_copies.copy_id
    FROM ready_reservations
    JOIN available_copies
      ON available_copies.book_id = ready_reservations.book_id
     AND available_copies.sequence_number = ready_reservations.sequence_number
    WHERE reservations.reservation_id = ready_reservations.reservation_id
    """,
    """
    UPDATE book_copies
    SET status = 'Reserved'
    WHERE copy_id IN (
        SELECT copy_id
        FROM reservations
        WHERE status = 'Ready for Pickup' AND copy_id IS NOT NULL
    )
    """,
    """
    UPDATE books
    SET
        total_copies = inventory.total_copies,
        available_copies = inventory.available_copies
    FROM (
        SELECT
            book_id,
            COUNT(*) FILTER (
                WHERE is_active = TRUE AND status <> 'Withdrawn'
            )::INTEGER AS total_copies,
            COUNT(*) FILTER (
                WHERE is_active = TRUE AND status = 'Available'
            )::INTEGER AS available_copies
        FROM book_copies
        GROUP BY book_id
    ) AS inventory
    WHERE books.book_id = inventory.book_id
    """,
]


def apply_day6_migration(engine: Engine) -> None:
    _execute_statements(engine, DAY6_STATEMENTS)

