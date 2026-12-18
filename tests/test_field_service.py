from src.field_service import WorkOrder, follow_up_needed


def test_completed_order_with_photo_and_note_needs_follow_up():
    order = WorkOrder("WO-1", "shop@example.com", ("photo.jpg",), "completed", "Unit tested")
    assert follow_up_needed(order) is True


def test_dispatched_order_does_not_get_customer_follow_up():
    order = WorkOrder("WO-2", "shop@example.com", ("photo.jpg",), "dispatched", "Unit tested")
    assert follow_up_needed(order) is False
