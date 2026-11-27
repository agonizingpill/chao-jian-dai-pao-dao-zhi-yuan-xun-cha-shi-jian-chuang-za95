from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


class SubmitVoucher(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
    shift: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
    checkpoint: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    scanned_at: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    source: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class ConfirmVoucher(BaseModel):
    model_config = ConfigDict(extra="forbid")
    voucher: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
