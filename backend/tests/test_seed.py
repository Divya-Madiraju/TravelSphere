from app.seeds.run_seed import seed_database


def test_seed_database_is_idempotent(test_db):
    first = seed_database(test_db)
    assert first["status"] == "seeded"
    assert first["bookings"] == 18
    second = seed_database(test_db)
    assert second["status"] == "already_seeded"
