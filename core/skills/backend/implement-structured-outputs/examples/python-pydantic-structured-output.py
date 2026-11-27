from __future__ import annotations

import json
from typing import Callable, Literal
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError


class InvoiceExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    thought_process: str = Field(description="Scratchpad verification stripped before returning.")
    invoice_number: str = Field(pattern=r"^INV-[0-9]{6,12}$")
    currency: Literal["VND", "USD", "EUR"]
    total_minor: int = Field(ge=0)


class PublicInvoiceResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    invoice_number: str
    currency: Literal["VND", "USD", "EUR"]
    total_minor: int


class StructuredOutputError(RuntimeError):
    """Raised when bounded constrained-decoding + repair loop fails closed."""


def extract_with_bounded_repair(
    call_gateway: Callable[[str, dict], str],
    document_text: str,
    max_retries: int = 2,
) -> PublicInvoiceResult:
    adapter = TypeAdapter(InvoiceExtraction)
    schema = InvoiceExtraction.model_json_schema()
    prompt = f"Extract invoice fields strictly as JSON from:\n{document_text}"

    last_error = ""
    for attempt in range(max_retries + 1):
        raw_payload = call_gateway(prompt, schema)
        try:
            parsed = adapter.validate_json(raw_payload)
            return PublicInvoiceResult(
                invoice_number=parsed.invoice_number,
                currency=parsed.currency,
                total_minor=parsed.total_minor,
            )
        except ValidationError as exc:
            last_error = exc.json()
            if attempt >= max_retries:
                break
            prompt = (
                f"Previous JSON failed validation:\n{last_error}\n"
                f"Correct only invalid fields for source:\n{document_text}"
            )
    raise StructuredOutputError(f"Exceeded {max_retries} repair retries: {last_error}")


if __name__ == "__main__":
    sample = json.dumps({
        "thought_process": "Checked subtotal and ISO currency.",
        "invoice_number": "INV-202601",
        "currency": "VND",
        "total_minor": 450000,
    })
    print(extract_with_bounded_repair(lambda _p, _s: sample, "Invoice INV-202601 450000 VND"))
