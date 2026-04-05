from decimal import Decimal
from urllib.parse import quote

from app.models.customer import Customer
from app.models.debt import Debt


def clean_phone_for_whatsapp(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())

    if digits.startswith("51"):
        return digits

    if len(digits) == 9:
        return f"51{digits}"

    return digits


def build_reminder_message(customer: Customer, debt: Debt) -> str:
    pending = Decimal(str(debt.pending_amount))
    concept_name = debt.concept_rel.name if debt.concept_rel else "deuda"

    return (
        f"Hola {customer.full_name}, te recordamos que tienes un saldo pendiente de "
        f"S/ {pending:.2f} por \"{concept_name}\", con vencimiento {debt.due_date}. "
        f"Por favor, comunícate con nosotros para regularizar tu pago. Gracias."
    )


def build_whatsapp_url(phone: str, message: str) -> str:
    clean_phone = clean_phone_for_whatsapp(phone)
    encoded_message = quote(message)
    return f"https://wa.me/{clean_phone}?text={encoded_message}"