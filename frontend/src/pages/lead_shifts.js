        import {workspace} from '../workspace.js';
        import {request} from '../api.js';
        import {actionForm} from '../controls.js';
        import {el, display} from '../dom.js';
        import {dataView, status} from '../widgets.js';

        const voucherColumns = [
          {name: 'code', label: '补传单编号'},
          {name: 'shift', label: '领班号'},
          {name: 'checkpoint', label: '扫码检查点'},
          {name: 'scanned_at', label: '断网扫码时刻 UTC+8'},
          {name: 'source', label: '补传手机'},
          {name: 'sample_shift', label: '同路最近已签回班次'},
          {name: 'sample_scanned_at', label: '样本扫码时刻'},
          {name: 'circular_gap_minutes', label: '圆周间隔分钟'},
          {name: 'state', label: '复核状态'}
        ];

        const voucherActions = [
          {
            name: 'submit_voucher',
            label: '补传断网扫码单',
            path: '/checkin_vouchers/submit-voucher',
            fields: [
              {name: 'code', label: '补传单编号', kind: 'text', initial: 'VOUCHER-QA-1'},
              {name: 'shift', label: '领班号', kind: 'text', initial: 'SHIFT-QA'},
              {name: 'checkpoint', label: '扫码检查点', kind: 'text', initial: 'GATE-EAST'},
              {name: 'scanned_at', label: '扫码时刻 · YYYY-MM-DD HH:MM', kind: 'text', initial: '2090-12-15 00:09'},
              {name: 'source', label: '补传手机', kind: 'text', initial: 'PHONE-甲'}
            ],
            help: '同一班次可由两部手机补传不同扫码时刻。重试同编号不会重复收单；现场已签到的班次只留作凭证。',
            roles: ['operator', 'reviewer'],
            success: '已收单'
          },
          {
            name: 'confirm_voucher',
            label: '复核确认补传单',
            path: '/checkin_vouchers/confirm-voucher',
            fields: [
              {name: 'voucher', label: '补传单编号', kind: 'text', initial: 'VOUCHER-QA-1'}
            ],
            help: '离同路已签回样本越远越先核。选中的单须通过原签到校验（检查点、潮窗、封闭）才记到场；无样本也可确认。',
            roles: ['reviewer'],
            success: '已处理'
          }
        ];

        async function voucherDesk(root, role) {
          const panel = el('section', {class: 'ledger', 'aria-label': '断网补传单复核台'});
          const refresh = async () => {
            try {
              const rows = await request('/checkin_vouchers');
              panel.replaceChildren(
                el('h2', {}, '断网补传单复核台'),
                el('p', {}, '待复核优先，按同路已签回班次的圆周间隔由远到近排列；无样本者排在最后但仍可选。'),
                dataView(rows, voucherColumns, 'table'));
            } catch (error) {
              panel.replaceChildren(status(error.message, 'error'));
            }
          };
          const actions = voucherActions.filter(x => x.roles.includes(role));
          root.append(el('div', {class: 'work stack'}, panel,
            actions.length ? el('section', {class: 'actions'}, actions.map(x => actionForm(x, refresh))) : null));
          await refresh();
        }

        const page = {
  "title": "志愿者领班和检查点签收",
  "module": "带队与签到",
  "caption": "带队与签到",
  "detail": "带队员按名额和潮窗领班，到指定入口时签到，再由负责人签回。断网期间的扫码由补传单复核台按圆周距离排序后确认，封闭状态在签到时重新核查。",
  "path": "/lead_shifts",
  "columns": [
    {
      "name": "code",
      "label": "编号"
    },
    {
      "name": "window",
      "label": "关联潮窗"
    },
    {
      "name": "lead",
      "label": "带队员"
    },
    {
      "name": "contact",
      "label": "队内联络号"
    },
    {
      "name": "on_site",
      "label": "到场时间 UTC+8"
    },
    {
      "name": "checkpoint",
      "label": "签到检查点"
    },
    {
      "name": "confirmed_voucher",
      "label": "认入补传单"
    },
    {
      "name": "state",
      "label": "交接状态"
    }
  ],
  "layout": "stack",
  "view": "table",
  "actions": [
    {
      "name": "assign_lead",
      "label": "确认志愿者领班",
      "path": "/lead_shifts/assign-lead",
      "fields": [
        {
          "name": "code",
          "label": "领班号",
          "kind": "text",
          "initial": "SHIFT-QA"
        },
        {
          "name": "window",
          "label": "潮窗编号",
          "kind": "text",
          "initial": "WINDOW-QA"
        },
        {
          "name": "lead",
          "label": "带队员",
          "kind": "text",
          "initial": "温河"
        },
        {
          "name": "contact",
          "label": "队内联络号",
          "kind": "text",
          "initial": "TD-030"
        }
      ],
      "help": "检查路线开放状态和窗口中的剩余名额。",
      "roles": [
        "operator",
        "reviewer"
      ],
      "success": "已写入"
    },
    {
      "name": "check_in",
      "label": "检查点签到",
      "path": "/lead_shifts/check-in",
      "fields": [
        {
          "name": "shift",
          "label": "领班号",
          "kind": "text",
          "initial": "SHIFT-QA"
        },
        {
          "name": "checkpoint",
          "label": "扫码检查点",
          "kind": "text",
          "initial": "GATE-EAST"
        },
        {
          "name": "arrived_at",
          "label": "到场时间 · YYYY-MM-DD HH:MM",
          "kind": "text",
          "initial": "2090-12-15 00:11"
        }
      ],
      "help": "记录本次演练的检查点扫码时间。",
      "roles": [
        "operator",
        "reviewer"
      ],
      "success": "已写入"
    },
    {
      "name": "hand_back",
      "label": "负责人签回班次",
      "path": "/lead_shifts/hand-back",
      "fields": [
        {
          "name": "shift",
          "label": "领班号",
          "kind": "text",
          "initial": "SHIFT-QA"
        }
      ],
      "help": "签回后旧记录仍可读取，名额释放。",
      "roles": [
        "reviewer"
      ],
      "success": "已写入"
    }
  ]
};

        export const {title} = page;
        export const key = "lead_shifts";
        export async function render(root, role) {
          await workspace(root, role, page);
          await voucherDesk(root, role);
        }
