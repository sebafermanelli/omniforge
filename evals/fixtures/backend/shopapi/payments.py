"""Charging orders through the payment gateway."""


def charge_order(order, gateway):
    gateway.charge(order["id"], order["total"])
    order["status"] = "paid"
    return {"ok": True}
