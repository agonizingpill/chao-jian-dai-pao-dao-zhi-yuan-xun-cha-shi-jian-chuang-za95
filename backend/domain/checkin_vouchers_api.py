from fastapi import APIRouter, Depends

from core.auth import actor, allow
from core.audit import record
from core.db import transaction
from domain import checkin_vouchers_service as service
from domain.checkin_vouchers_schemas import SubmitVoucher, ConfirmVoucher

router = APIRouter()

@router.get('/checkin_vouchers')
def list_checkin_vouchers(user=Depends(actor)):
    with transaction() as conn:
        return service.list_vouchers(conn, user)


@router.post('/checkin_vouchers/submit-voucher')
def submit_voucher(data: SubmitVoucher, user=Depends(actor)):
    allow(user, ('operator', 'reviewer'))
    with transaction() as conn:
        output = service.submit_voucher(conn, user, data)
        record(conn, user, 'checkin_vouchers.submit_voucher')
        return output


@router.post('/checkin_vouchers/confirm-voucher')
def confirm_voucher(data: ConfirmVoucher, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.confirm_voucher(conn, user, data)
        record(conn, user, 'checkin_vouchers.confirm_voucher')
        return output
