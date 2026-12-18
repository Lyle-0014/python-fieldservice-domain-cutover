import os

from src.field_service import InfraiClient, WorkOrder, onboard_sending_domain, send_follow_up


order = WorkOrder(
    order_id="WO-1042",
    customer_email=os.environ["DEMO_EMAIL_TO"],
    photo_urls=("https://photos.example/WO-1042/front.jpg",),
    dispatch_status="completed",
    technician_note="Replaced the worn belt and tested the unit.",
)
client = InfraiClient()
print(onboard_sending_domain(client, os.environ["SENDING_DOMAIN"]))
print(send_follow_up(client, order))
