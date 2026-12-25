
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, DBAPIError
from ..database.connection import engine
def run_test():
    try:
        with engine.begin() as connection:
            connection.execute(text("""
                CREATE TEMPORARY TABLE commit_parent_probe (
                    id INTEGER PRIMARY KEY
                ) ON COMMIT DROP
            """))

            connection.execute(text("""
                CREATE TEMPORARY TABLE commit_child_probe (
                    id INTEGER PRIMARY KEY,
                    parent_id INTEGER,
                    CONSTRAINT deferred_parent_fk
                        FOREIGN KEY (parent_id)
                        REFERENCES commit_parent_probe(id)
                        DEFERRABLE INITIALLY DEFERRED
                ) ON COMMIT DROP
            """))

            # This insert succeeds during flush/statement execution.
            # The foreign-key constraint is deferred until commit.
            connection.execute(text("""
                INSERT INTO commit_child_probe (id, parent_id)
                VALUES (1, 999)
            """))

            print("PASS: Invalid reference accepted before commit.")
            print("Now leaving transaction context; PostgreSQL should reject COMMIT.")

    except (IntegrityError, DBAPIError) as exc:
        print("PASS: PostgreSQL rejected the transaction.")
        print("Exception:", type(exc).__name__)
        print("Database error:", getattr(exc, "orig", exc))


if __name__ == "__main__":
    run_test()
