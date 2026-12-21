from app.paymob import calculate_transaction_hmac, verify_transaction_hmac


def sample_transaction():
    return {
        "amount_cents": 10000,
        "created_at": "2025-01-01T00:00:00Z",
        "currency": "EGP",
        "error_occured": False,
        "has_parent_transaction": False,
        "id": 123,
        "integration_id": 456,
        "is_3d_secure": True,
        "is_auth": False,
        "is_capture": False,
        "is_refunded": False,
        "is_standalone_payment": True,
        "is_voided": False,
        "order": {"id": 789},
        "owner": 12,
        "pending": False,
        "source_data": {"pan": "2346", "sub_type": "VISA", "type": "card"},
        "success": True,
    }


def test_transaction_hmac_is_verified():
    transaction = sample_transaction()
    signature = calculate_transaction_hmac(transaction, "test-secret")

    assert verify_transaction_hmac(transaction, signature, "test-secret")
    assert not verify_transaction_hmac(transaction, signature, "wrong-secret")
    assert not verify_transaction_hmac(transaction, signature + "00", "test-secret")


def test_transaction_hmac_rejects_tampered_amount():
    transaction = sample_transaction()
    signature = calculate_transaction_hmac(transaction, "test-secret")
    transaction["amount_cents"] = 1

    assert not verify_transaction_hmac(transaction, signature, "test-secret")


def test_transaction_hmac_rejects_tampered_nested_order_id():
    transaction = sample_transaction()
    signature = calculate_transaction_hmac(transaction, "test-secret")
    transaction["order"]["id"] = 999

    assert not verify_transaction_hmac(transaction, signature, "test-secret")


def test_transaction_hmac_rejects_missing_signature_or_secret():
    transaction = sample_transaction()

    assert not verify_transaction_hmac(transaction, "", "test-secret")
    assert not verify_transaction_hmac(transaction, "abc", "")
