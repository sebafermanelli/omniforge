from crm.models import Order


def to_json(order: Order):
    return {"id": order.id, "customer_name": order.customer_name, "total": order.total}
