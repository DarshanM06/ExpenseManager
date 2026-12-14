from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
import config

DATABASE_URL = config.DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_sqlite_migrations():
    """Safely migrate existing SQLite tables to support multi-user & category budgets."""
    with engine.begin() as conn:
        # Check expenses table columns
        exp_cols = [
            row[1] for row in conn.execute(text("PRAGMA table_info(expenses)")).fetchall()
        ]
        if exp_cols and "user_id" not in exp_cols:
            conn.execute(text("ALTER TABLE expenses ADD COLUMN user_id INTEGER"))

        # Check budgets table columns & unique constraint
        bud_cols = [
            row[1] for row in conn.execute(text("PRAGMA table_info(budgets)")).fetchall()
        ]
        if bud_cols and "user_id" not in bud_cols:
            # Recreate budgets table so uniqueness is (user_id, month) instead of just month
            conn.execute(text("ALTER TABLE budgets RENAME TO budgets_old"))
            conn.execute(text("""
                CREATE TABLE budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    month VARCHAR NOT NULL,
                    amount FLOAT NOT NULL,
                    category_limits TEXT,
                    UNIQUE(user_id, month)
                )
            """))
            conn.execute(text("""
                INSERT INTO budgets (id, user_id, month, amount, category_limits)
                SELECT id, NULL, month, amount, NULL FROM budgets_old
            """))
            conn.execute(text("DROP TABLE budgets_old"))
        elif bud_cols and "category_limits" not in bud_cols:
            conn.execute(text("ALTER TABLE budgets ADD COLUMN category_limits TEXT"))



def run_sqlite_migrations():
    """Safely migrate existing SQLite tables to support multi-user & category budgets."""
    with engine.begin() as conn:
        # Check expenses table columns
        exp_cols = [
            row[1] for row in conn.execute(text("PRAGMA table_info(expenses)")).fetchall()
        ]
        if exp_cols and "user_id" not in exp_cols:
            conn.execute(text("ALTER TABLE expenses ADD COLUMN user_id INTEGER"))

        # Check budgets table columns & unique constraint
        bud_cols = [
            row[1] for row in conn.execute(text("PRAGMA table_info(budgets)")).fetchall()
        ]
        if bud_cols and "user_id" not in bud_cols:
            # Recreate budgets table so uniqueness is (user_id, month) instead of just month
            conn.execute(text("ALTER TABLE budgets RENAME TO budgets_old"))
            conn.execute(text("""
                CREATE TABLE budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    month VARCHAR NOT NULL,
                    amount FLOAT NOT NULL,
                    category_limits TEXT,
                    UNIQUE(user_id, month)
                )
            """))
            conn.execute(text("""
                INSERT INTO budgets (id, user_id, month, amount, category_limits)
                SELECT id, NULL, month, amount, NULL FROM budgets_old
            """))
            conn.execute(text("DROP TABLE budgets_old"))
        elif bud_cols and "category_limits" not in bud_cols:
            conn.execute(text("ALTER TABLE budgets ADD COLUMN category_limits TEXT"))