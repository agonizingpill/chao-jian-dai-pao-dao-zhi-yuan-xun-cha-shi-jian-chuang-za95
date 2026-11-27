from sqlalchemy import select

from core.records import get, insert, need, scan, update
from domain.learning import circular_minutes
from domain.patrol_windows_model import patrol_windows
from domain.lead_shifts_model import lead_shifts
from domain.lead_shifts_service import verify_arrival
from domain.checkin_vouchers_model import checkin_vouchers


def _minute_of_day(value):
    """从已规范化的 UTC+8 时刻字符串取日内分钟，兼容 'YYYY-MM-DD HH:MM' 与带偏移量写法。"""
    clock = value[11:16]
    hour, minute = clock.split(':')
    return int(hour) * 60 + int(minute)


def _route_of_window(conn, window_code):
    window = get(conn, patrol_windows, window_code)
    return window['route']


def nearest_sample(conn, voucher):
    """同路已签回（含已签到、已交回）班次里，圆周距离最近的扫码时刻。"""
    route = _route_of_window(conn, get(conn, lead_shifts, voucher['shift'])['window'])
    target_minute = _minute_of_day(voucher['scanned_at'])
    samples = []
    for shift in scan(conn, lead_shifts):
        if shift['code'] == voucher['shift'] or shift['on_site'] is None:
            continue
        sample_route = _route_of_window(conn, shift['window'])
        if sample_route != route:
            continue
        gap = circular_minutes(target_minute, _minute_of_day(shift['on_site']))
        samples.append((gap, shift))
    if not samples:
        return None
    gap, shift = min(samples, key=lambda item: (item[0], item[1]['code']))
    return {'sample_shift': shift['code'], 'sample_scanned_at': shift['on_site'],
            'circular_gap_minutes': gap}


def _ordered(conn):
    rows = []
    for voucher in scan(conn, checkin_vouchers):
        nearest = nearest_sample(conn, voucher)
        row = dict(voucher)
        if nearest is None:
            row['sample_shift'] = None
            row['sample_scanned_at'] = None
            row['circular_gap_minutes'] = None
        else:
            row.update(nearest)
        rows.append(row)
    # 待复核优先；离样本越远越先核，无样本排在最后；同序按编号稳定。
    rows.sort(key=lambda row: (
        row['state'] != '待复核',
        row['circular_gap_minutes'] is None,
        -(row['circular_gap_minutes'] or 0),
        row['code'],
    ))
    return rows


def submit_voucher(conn, user, data):
    # 补传重试不重复收单：同编号直接回既有凭证。
    existing = conn.execute(
        select(checkin_vouchers).where(checkin_vouchers.c.code == data.code)).mappings().first()
    if existing is not None:
        return dict(existing)

    shift = get(conn, lead_shifts, data.shift, lock=True)
    from domain.calendar_clock import local_time
    scanned_at = local_time(data.scanned_at).strftime('%Y-%m-%d %H:%M')

    # 现场已签到（或已交回）的班次只收凭证，不再参与到场确认。
    state = '仅作凭证' if shift['state'] != '已领班' else '待复核'
    return insert(conn, checkin_vouchers, code=data.code, shift=data.shift,
                  checkpoint=data.checkpoint, scanned_at=scanned_at,
                  source=data.source, state=state)


def confirm_voucher(conn, user, data):
    shift_ref = get(conn, checkin_vouchers, data.voucher)

    # 确认重试仍回原先认的单：已认到场则原样返回，不重复处理。
    if shift_ref['state'] == '已认到场':
        return shift_ref
    need(shift_ref['state'] == '待复核', '此凭证仅作留档，不能确认到场')

    # 先锁班次再锁凭证，保证补传与确认并发时的一致加锁顺序。
    shift = get(conn, lead_shifts, shift_ref['shift'], lock=True)
    voucher = get(conn, checkin_vouchers, data.voucher, lock=True)
    if voucher['state'] == '已认到场':
        return voucher
    need(voucher['state'] == '待复核', '此凭证仅作留档，不能确认到场')
    # 确认先成（现场已签到/已交回，或已被别的凭证认入）：待复核单不再确认，仅留作凭证。
    need(shift['state'] == '已领班', '该班次已签到，补传单只留作凭证')

    # 过了原签到校验才记到场，失败则保留待复核，不改动班次。
    arrival = verify_arrival(conn, shift, voucher['checkpoint'], voucher['scanned_at'])
    update(conn, lead_shifts, shift['code'], state='已签到',
           checkpoint=voucher['checkpoint'], on_site=arrival, confirmed_voucher=voucher['code'])
    # 同一班次其余待复核单转为留档凭证。
    others = conn.execute(select(checkin_vouchers.c.code).where(
        checkin_vouchers.c.shift == shift['code'], checkin_vouchers.c.code != voucher['code'],
        checkin_vouchers.c.state == '待复核')).all()
    for (other,) in others:
        update(conn, checkin_vouchers, other, state='仅作凭证')
    return update(conn, checkin_vouchers, data.voucher, state='已认到场')


def list_vouchers(conn, user):
    return _ordered(conn)
