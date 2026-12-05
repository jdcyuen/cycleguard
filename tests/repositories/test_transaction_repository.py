from unittest.mock import MagicMock

import pytest
import psycopg2

from repositories.transaction_repo import (
    TransactionRepository,
    TransactionRepositoryError,
)
from models.transaction import Transaction


@pytest.fixture
def mock_conn():
    return MagicMock()

@pytest.fixture
def mock_cursor():
    return MagicMock()



@pytest.fixture
def repository(mock_conn, mock_cursor):
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
    return TransactionRepository(mock_conn)

def test_delete_by_import_history_id():
    conn = MagicMock()
    cursor = MagicMock()

    cursor.rowcount = 247

    conn.cursor.return_value.__enter__.return_value = cursor

    repo = TransactionRepository(conn)

    result = repo.delete_by_import_history_id(
        import_history_id=42,
    )

    assert result == 247

    sql, params = cursor.execute.call_args.args

    assert "DELETE FROM cycleguard.transactions" in sql
    assert "WHERE import_history_id = %s" in sql
    assert params == (42,)

    assert not conn.commit.called
    assert not conn.rollback.called

def test_delete_by_import_history_id_returns_row_count(
    repository,
    mock_cursor,
):
    import_id = 123
    mock_cursor.rowcount = 5

    result = repository.delete_by_import_history_id(import_id)

    assert result == 5
    mock_cursor.execute.assert_called_once()


def test_delete_by_import_history_id_executes_expected_sql(
    repository,
    mock_cursor,
    mock_conn,
):
    import_history_id = 123

    repository.delete_by_import_history_id(import_history_id)

    mock_cursor.execute.assert_called_once()

    sql, params = mock_cursor.execute.call_args.args

    assert "DELETE FROM cycleguard.transactions" in sql
    assert "WHERE import_history_id = %s" in sql
    assert params == (import_history_id,)

    mock_conn.commit.assert_not_called()
    mock_conn.rollback.assert_not_called()


def test_delete_by_import_history_id_does_not_commit(
    repository,
    mock_conn,
    mock_cursor,
):
    mock_cursor.rowcount = 5

    repository.delete_by_import_history_id(123)

    mock_conn.commit.assert_not_called()
    mock_conn.rollback.assert_not_called()


def test_delete_by_import_history_id_raises_repository_error(
    repository,
    mock_cursor,
    mock_conn,
):

    mock_cursor.execute.side_effect = Exception(
        "database error"
    )

    with pytest.raises(
        TransactionRepositoryError,
        match="Unable to delete transactions",
    ):
        repository.delete_by_import_history_id(123)

    mock_conn.commit.assert_not_called()
    mock_conn.rollback.assert_not_called()

def test_delete_by_import_history_id_preserves_original_exception(
    repository,
    mock_cursor,
):
    original_error = Exception("database error")

    mock_cursor.execute.side_effect = original_error

    with pytest.raises(
        TransactionRepositoryError
    ) as exc_info:
        repository.delete_by_import_history_id(123)

    assert exc_info.value.__cause__ is original_error

def test_insert_transaction_success(
    repository,
    mock_conn,
):
    cursor = (
        mock_conn.cursor.return_value
        .__enter__.return_value
    )

    cursor.fetchone.return_value = (123,)

    result = repository.insert(
        Transaction(
            import_history_id=0,
            account_id=1,
            security_id=10,
            run_date="2026-06-17",
            settlement_date="2026-06-18",
            action="BUY",
            trade_type="TRADE",
            purpose="RMD",
            price=100.00,
            quantity=5,
            commission=1.00,
            fees=0.50,
            accrued_interest=0,
            amount=500.00,
            cash_balance=10000.00,
        )
    )

    assert result.id == 123
    assert result.account_id == 1
    assert result.security_id == 10
    assert result.action == "BUY"
    assert result.purpose == "RMD"

    assert cursor.execute.call_count == 3

    assert (
        cursor.execute.call_args_list[0].args[0]
        == "SAVEPOINT transaction_insert_savepoint"
    )

    assert "INSERT INTO cycleguard.transactions" in (
        cursor.execute.call_args_list[1].args[0]
    )

    assert (
        cursor.execute.call_args_list[2].args[0]
        == "RELEASE SAVEPOINT transaction_insert_savepoint"
    )

def test_get_by_id_returns_transaction_with_purpose(
    repository,
    mock_conn,
):
    cursor = (
        mock_conn.cursor.return_value
        .__enter__.return_value
    )

    cursor.fetchone.return_value = (
        123,                 # id
        456,                 # import_history_id
        1,                   # account_id
        10,                  # security_id
        "2026-06-17",        # run_date
        "2026-06-18",        # settlement_date
        "DISTRIBUTION",      # action
        "CASH",              # trade_type
        "RMD",               # purpose
        100.00,              # price
        5,                   # quantity
        0.00,                # commission
        0.00,                # fees
        0.00,                # accrued_interest
        500.00,              # amount
        10000.00,            # cash_balance
    )

    result = repository.get_by_id(123)

    assert isinstance(result, Transaction)
    assert result.id == 123
    assert result.action == "DISTRIBUTION"
    assert result.trade_type == "CASH"
    assert result.purpose == "RMD"

    cursor.execute.assert_called_once()

def test_list_for_account_returns_transactions_with_purpose(
    repository,
    mock_conn,
):
    cursor = (
        mock_conn.cursor.return_value
        .__enter__.return_value
    )

    cursor.fetchall.return_value = [
        (
            123,
            456,
            1,
            10,
            "2026-06-17",
            "2026-06-18",
            "DISTRIBUTION",
            "CASH",
            "RMD",
            100.00,
            5,
            0.00,
            0.00,
            0.00,
            500.00,
            10000.00,
        )
    ]

    results = repository.list_for_account(1)

    assert len(results) == 1
    assert isinstance(results[0], Transaction)
    assert results[0].id == 123
    assert results[0].action == "DISTRIBUTION"
    assert results[0].trade_type == "CASH"
    assert results[0].purpose == "RMD"

    cursor.execute.assert_called_once()

def test_exists_returns_true_when_transaction_exists(
    repository,
    mock_conn,
):
    cursor = (
        mock_conn.cursor.return_value
        .__enter__.return_value
    )

    cursor.fetchone.return_value = (True,)

    result = repository.exists(
        Transaction(
            account_id=1,
            run_date="2026-06-17",
            security_id=10,
            amount=500.00,
            action="BUY",
            trade_type="TRADE",
        )
    )

    assert result is True

    cursor.execute.assert_called_once()


def test_exists_returns_false_when_transaction_missing(
    repository,
    mock_conn,
):
    cursor = (
        mock_conn.cursor.return_value
        .__enter__.return_value
    )

    cursor.fetchone.return_value = (False,)

    result = repository.exists(
        Transaction(
            account_id=1,
            run_date="2026-06-17",
            security_id=10,
            amount=500.00,
            action="BUY",
            trade_type="TRADE",
        )
    )

    assert result is False

    cursor.execute.assert_called_once()

# ---------------------------------------------------------------------
# count_by_import_history_id()
# ---------------------------------------------------------------------

def test_count_by_import_history_id_success(
    repository,
    mock_conn,
):
    cursor = (
        mock_conn.cursor.return_value
        .__enter__.return_value
    )

    cursor.fetchone.return_value = (25,)

    result = repository.count_by_import_history_id(42)

    assert result == 25

    cursor.execute.assert_called_once()

    sql, params = cursor.execute.call_args.args

    assert "SELECT COUNT(*)" in sql
    assert "FROM cycleguard.transactions" in sql
    assert "WHERE import_history_id = %s" in sql
    assert params == (42,)

    mock_conn.commit.assert_not_called()
    mock_conn.rollback.assert_not_called()


def test_count_by_import_history_id_returns_zero(
    repository,
    mock_conn,
):
    cursor = (
        mock_conn.cursor.return_value
        .__enter__.return_value
    )

    cursor.fetchone.return_value = (0,)

    result = repository.count_by_import_history_id(42)

    assert result == 0

    mock_conn.commit.assert_not_called()
    mock_conn.rollback.assert_not_called()


def test_count_by_import_history_id_database_error(
    repository,
    mock_conn,
):
    cursor = (
        mock_conn.cursor.return_value
        .__enter__.return_value
    )

    cursor.execute.side_effect = psycopg2.Error()

    with pytest.raises(
        TransactionRepositoryError,
        match="Unable to count transactions",
    ):
        repository.count_by_import_history_id(42)

    mock_conn.commit.assert_not_called()
    mock_conn.rollback.assert_not_called()