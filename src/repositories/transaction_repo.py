from genericpath import exists
from config import account_config_loader
from models.transaction import Transaction
from typing import Optional

import psycopg2

from core.logger import get_logger

logger = get_logger(__name__)


class TransactionRepositoryError(Exception):
    """Raised when transaction repository operations fail."""

class DuplicateTransactionError(TransactionRepositoryError):
    """Raised when a transaction violates the duplicate fingerprint."""
	
class TransactionRepository:
    """
    Repository for cycleguard.transactions table.
    """

    def __init__(
        self,
        conn,
    ):
        self.conn = conn


    def insert(
        self,
        transaction: Transaction,
    ) -> Transaction:
        """
        Insert a transaction record.

        Returns:
            Transaction with its generated id populated.
        """

        logger.info(
            "Inserting transaction "
            "account_id=%s "
            "symbol=%s "
            "run_date=%s "
            "action=%s "
            "import_history_id=%s",
            transaction.account_id,
            transaction.symbol,
            transaction.run_date,
            transaction.action,
            transaction.import_history_id,
        )

        logger.debug(
            "Transaction: %s",
            transaction,
        )

        try:
            transaction_id: int

            with self.conn.cursor() as cur:
                cur.execute(
                    "SAVEPOINT transaction_insert_savepoint"
                )

                try:
                    params = (
                        transaction.import_history_id,
                        transaction.account_id,
                        transaction.security_id,
                        transaction.run_date,
                        transaction.settlement_date,
                        transaction.action,
                        transaction.trade_type,
                        transaction.purpose,
                        transaction.price,
                        transaction.quantity,
                        transaction.commission,
                        transaction.fees,
                        transaction.accrued_interest,
                        transaction.amount,
                        transaction.cash_balance,
                    )

                    logger.debug(
                        "SQL parameters: %r",
                        params,
                    )

                    cur.execute(
                        """
                        INSERT INTO cycleguard.transactions
                        (
                            import_history_id,
                            account_id,
                            security_id,
                            run_date,
                            settlement_date,
                            action,
                            trade_type,
                            purpose,
                            price,
                            quantity,
                            commission,
                            fees,
                            accrued_interest,
                            amount,
                            cash_balance
                        )
                        VALUES
                        (
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s
                        )
                        RETURNING id
                        """,
                        params,
                    )

                    transaction_id = cur.fetchone()[0]

                except Exception:
                    cur.execute(
                        "ROLLBACK TO SAVEPOINT "
                        "transaction_insert_savepoint"
                    )
                    cur.execute(
                        "RELEASE SAVEPOINT "
                        "transaction_insert_savepoint"
                    )
                    raise

                else:
                    cur.execute(
                        "RELEASE SAVEPOINT "
                        "transaction_insert_savepoint"
                    )

            logger.info(
                "Transaction inserted successfully "
                "for account_id=%s",
                transaction.account_id,
            )

            return Transaction(
                id=transaction_id,
                account_id=transaction.account_id,
                security_id=transaction.security_id,
                symbol=transaction.symbol,
                run_date=transaction.run_date,
                settlement_date=transaction.settlement_date,
                action=transaction.action,
                trade_type=transaction.trade_type,
                purpose=transaction.purpose,
                price=transaction.price,
                quantity=transaction.quantity,
                commission=transaction.commission,
                fees=transaction.fees,
                accrued_interest=transaction.accrued_interest,
                amount=transaction.amount,
                cash_balance=transaction.cash_balance,
                import_history_id=transaction.import_history_id,
            )

        except psycopg2.errors.UniqueViolation as exc:
            if exc.diag.constraint_name == "uq_transaction":
                logger.info(
                    "Duplicate transaction detected "
                    "account_id=%s",
                    transaction.account_id,
                )

                raise DuplicateTransactionError(
                    "Duplicate transaction "
                    f"for account_id={transaction.account_id}"
                ) from exc

            logger.error(
                "Transaction integrity error",
                exc_info=True,
            )

            raise TransactionRepositoryError(
                "Transaction integrity error "
                f"for account_id={transaction.account_id}"
            ) from exc

        except psycopg2.IntegrityError as exc:
            logger.error(
                "Transaction integrity error",
                exc_info=True,
            )

            raise TransactionRepositoryError(
                "Transaction integrity error "
                f"for account_id={transaction.account_id}"
            ) from exc

        except psycopg2.Error as exc:
            logger.error(
                "Transaction database error",
                exc_info=True,
            )

            raise TransactionRepositoryError(
                "Failed to insert transaction "
                f"for account_id={transaction.account_id}"
            ) from exc
    def exists(
        self,
        transaction: Transaction,
    ) -> bool:
        """
        Returns True if an equivalent transaction already exists.

        Duplicate transactions are identified by:
            - account_id
            - run_date
            - security_id
            - amount
            - action
            - settlement_date
            - price
            - quantity

        NULL values match NULL values.
        """

        logger.info(
            "Checking for existing transaction "
            "account_id=%s "
            "symbol=%s "
            "run_date=%s",
            transaction.account_id,
            transaction.symbol,
            transaction.run_date,
        )

        logger.debug(
            "Transaction: %s",
            transaction,
        )

        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM cycleguard.transactions
                        WHERE account_id = %s
                        AND run_date = %s
                        AND security_id IS NOT DISTINCT FROM %s
                        AND amount = %s
                        AND action = %s
                        AND settlement_date IS NOT DISTINCT FROM %s
                        AND price IS NOT DISTINCT FROM %s
                        AND quantity IS NOT DISTINCT FROM %s
                    )
                    """,
                    (
                        transaction.account_id,
                        transaction.run_date,
                        transaction.security_id,
                        transaction.amount,
                        transaction.action,
                        transaction.settlement_date,
                        transaction.price,
                        transaction.quantity,
                    ),
                )

                row = cur.fetchone()
                exists: bool = bool(row[0]) if row else False

                if exists:
                    logger.info("Duplicate transaction found.")
                else:
                    logger.info("No duplicate transaction found.")

                return exists

        except psycopg2.Error as exc:
            logger.exception("Failed checking transaction existence.")

            raise TransactionRepositoryError(
                "Failed to check transaction existence "
                f"for account_id={transaction.account_id}"
            ) from exc

    def get_by_id(
        self,
        transaction_id: int,
    ) -> Optional[Transaction]:
        """
        Returns the transaction with the specified id,
        or None if it does not exist.
        """

        logger.info(
            "Looking up transaction id=%s",
            transaction_id,
        )

        try:

            with self.conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT
                        id,
                        import_history_id,
                        account_id,
                        security_id,
                        run_date,
                        settlement_date,
                        action,
                        trade_type,
                        purpose,
                        price,
                        quantity,
                        commission,
                        fees,
                        accrued_interest,
                        amount,
                        cash_balance
                    FROM cycleguard.transactions
                    WHERE id = %s
                    """,
                    (transaction_id,),
                )

                row = cur.fetchone()

                if row is None:

                    logger.info(
                        "Transaction id=%s not found.",
                        transaction_id,
                    )

                    return None

                logger.info(
                    "Found transaction id=%s",
                    transaction_id,
                )

                return Transaction(
                    id=row[0],
                    import_history_id=row[1],
                    account_id=row[2],
                    security_id=row[3],
                    run_date=row[4],
                    settlement_date=row[5],
                    action=row[6],
                    trade_type=row[7],
                    purpose=row[8],
                    price=row[9],
                    quantity=row[10],
                    commission=row[11],
                    fees=row[12],
                    accrued_interest=row[13],
                    amount=row[14],
                    cash_balance=row[15],
                )

        except psycopg2.Error as exc:

            logger.exception(
                "Failed retrieving transaction id=%s",
                transaction_id,
            )

            raise TransactionRepositoryError(
                f"Failed retrieving transaction id={transaction_id}"
            ) from exc

    def list_for_account(
        self,
        account_id: int,
    ) -> list[Transaction]:
    
        """
        Returns all transactions for an account,
        ordered by run date.
        """

        logger.info(
            "Retrieving transactions for account_id=%s",
            account_id,
        )

        try:

            with self.conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT
                        id,
                        import_history_id,
                        account_id,
                        security_id,
                        run_date,
                        settlement_date,
                        action,
                        trade_type,
                        purpose,
                        price,
                        quantity,
                        commission,
                        fees,
                        accrued_interest,
                        amount,
                        cash_balance
                    FROM cycleguard.transactions
                    WHERE account_id = %s
                    ORDER BY run_date, id
                    """,
                    (account_id,),
                )

                rows = cur.fetchall()

                logger.info(
                    "Retrieved %d transactions.",
                    len(rows),
                )

                return [
                    Transaction(
                        id=row[0],
                        import_history_id=row[1],
                        account_id=row[2],
                        security_id=row[3],
                        run_date=row[4],
                        settlement_date=row[5],
                        action=row[6],
                        trade_type=row[7],
                        purpose=row[8],
                        price=row[9],
                        quantity=row[10],
                        commission=row[11],
                        fees=row[12],
                        accrued_interest=row[13],
                        amount=row[14],
                        cash_balance=row[15],
                    )
                    for row in rows
                ]

        except psycopg2.Error as exc:

            logger.exception(
                "Failed retrieving transactions for account_id=%s",
                account_id,
            )

            raise TransactionRepositoryError(
                f"Failed retrieving transactions for account_id={account_id}"
            ) from exc

    def delete_by_import_history_id(
        self,
        import_history_id: int,
        ) -> int:
        
        """
        Deletes all transactions created by the specified import.

        ```
        Args:
            import_history_id: ID of the import history record.

        Returns:
            Number of transactions deleted.

        Raises:
            TransactionRepositoryError:
                If the delete operation fails.
        """

        sql = """
            DELETE FROM cycleguard.transactions
            WHERE import_history_id = %s;
        """

        logger.info(
            "Deleting transactions for import_history_id=%s",
            import_history_id,
        )

        try:
            with self.conn.cursor() as cur:

                cur.execute(
                    sql,
                    (import_history_id,),
                )

                rows_deleted = cur.rowcount

            logger.info(
                "Deleted %s transaction(s) "
                "for import_history_id=%s",
                rows_deleted,
                import_history_id,
            )

            return rows_deleted

        except Exception as exc:

            logger.exception(
                "Failed deleting transactions "
                "for import_history_id=%s",
                import_history_id,
            )

            raise TransactionRepositoryError(
                "Unable to delete transactions "
                f"for import_history_id={import_history_id}"
            ) from exc

    def count_by_import_history_id(
        self,
        import_history_id: int,
    ) -> int:
        """
        Returns the number of transactions created by the specified import.
        """

        sql = """
            SELECT COUNT(*)
            FROM cycleguard.transactions
            WHERE import_history_id = %s
        """

        logger.info(
            "Counting transactions for import_history_id=%s",
            import_history_id,
        )

        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    sql,
                    (import_history_id,),
                )

                row = cur.fetchone()

            count = row[0]

            logger.debug(
                "Found %s transaction(s) for import_history_id=%s",
                count,
                import_history_id,
            )

            return count

        except psycopg2.Error as exc:
            logger.exception(
                "Failed counting transactions "
                "for import_history_id=%s",
                import_history_id,
            )

            raise TransactionRepositoryError(
                "Unable to count transactions "
                f"for import_history_id={import_history_id}"
            ) from exc
