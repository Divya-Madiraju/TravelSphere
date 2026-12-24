from app.api.v1.crm import _compute_tier
from app.api.v1.documents import _mask_number


def test_crm_tiering_and_document_masking():
    assert _compute_tier(0) == "silver"
    assert _compute_tier(3000) == "gold"
    assert _compute_tier(10000) == "platinum"
    assert _compute_tier(25000) == "diamond"

    assert _mask_number("AB") == "****"
    assert _mask_number("P123456789") == "******6789"
