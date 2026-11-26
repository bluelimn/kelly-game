import { FONT_FAMILY } from '../fonts';

/**
 * 캔버스 위에 띄우는 HTML 창(이름 입력, 저장 코드 복사·붙여넣기, 확인). 캔버스에는 글자 입력칸이 없어서
 * 태블릿 키보드·붙여넣기가 되는 진짜 입력칸을 잠깐 올린다. 창이 떠 있는 동안 게임은 눌리지 않는다.
 */
const COLORS = { bg: '#0d0f1a', panel: '#1f2a4a', border: '#b8c0cc', text: '#e8e6dc', accent: '#e8b95f', dim: '#7a8196' };

interface DialogOptions {
  title: string;
  message?: string;
  /** 입력칸(없으면 확인 창) */
  input?: { value: string; multiline?: boolean; placeholder?: string; readOnly?: boolean; maxLength?: number };
  ok?: string;
  cancel?: string | null;
  /** 입력칸 내용을 복사하는 단추 */
  copy?: boolean;
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, style: Partial<CSSStyleDeclaration>, text?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  Object.assign(e.style, style);
  if (text !== undefined) e.textContent = text;
  return e;
}

function button(label: string, primary: boolean): HTMLButtonElement {
  return el('button', {
    font: `700 15px ${FONT_FAMILY}, sans-serif`,
    color: COLORS.text,
    background: primary ? '#3a4c80' : COLORS.panel,
    border: `1px solid ${COLORS.border}`,
    borderRadius: '4px',
    padding: '8px 16px',
    marginLeft: '8px',
    cursor: 'pointer',
  }, label);
}

/** 창을 띄우고, 확인하면 입력값(입력칸이 없으면 '')을, 취소하면 null 을 돌려준다. */
export function openDialog(opts: DialogOptions): Promise<string | null> {
  return new Promise((resolve) => {
    const overlay = el('div', {
      position: 'fixed',
      inset: '0',
      zIndex: '20',
      background: 'rgba(5,6,12,0.75)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
    });
    const box = el('div', {
      width: 'min(560px, 90vw)',
      background: COLORS.bg,
      border: `1px solid ${COLORS.border}`,
      borderRadius: '6px',
      padding: '16px',
      color: COLORS.text,
      font: `15px ${FONT_FAMILY}, sans-serif`,
      boxSizing: 'border-box',
    });
    box.append(el('div', { font: `700 17px ${FONT_FAMILY}, sans-serif`, color: COLORS.accent, marginBottom: '8px' }, opts.title));
    if (opts.message) box.append(el('div', { marginBottom: '10px', lineHeight: '1.5', whiteSpace: 'pre-wrap' }, opts.message));

    let field: HTMLInputElement | HTMLTextAreaElement | null = null;
    if (opts.input) {
      field = opts.input.multiline ? document.createElement('textarea') : document.createElement('input');
      Object.assign(field.style, {
        width: '100%',
        boxSizing: 'border-box',
        font: `14px ${opts.input.multiline ? 'monospace' : `${FONT_FAMILY}, sans-serif`}`,
        color: COLORS.text,
        background: '#05060c',
        border: `1px solid ${COLORS.dim}`,
        borderRadius: '4px',
        padding: '8px',
        userSelect: 'text',
        webkitUserSelect: 'text',
        height: opts.input.multiline ? '120px' : 'auto',
        wordBreak: 'break-all',
      } as Partial<CSSStyleDeclaration>);
      field.value = opts.input.value;
      if (opts.input.placeholder) field.placeholder = opts.input.placeholder;
      if (opts.input.readOnly) field.readOnly = true;
      if (opts.input.maxLength && field instanceof HTMLInputElement) field.maxLength = opts.input.maxLength;
      box.append(field);
    }
    const note = el('div', { color: COLORS.dim, minHeight: '18px', marginTop: '6px', fontSize: '13px' });
    box.append(note);

    const row = el('div', { display: 'flex', justifyContent: 'flex-end', marginTop: '8px' });
    const close = (value: string | null) => {
      overlay.remove();
      resolve(value);
    };
    if (opts.copy && field) {
      const copy = button('복사', false);
      copy.onclick = async () => {
        field!.select();
        try {
          await navigator.clipboard.writeText(field!.value);
          note.textContent = '복사했다 — 다른 기기의 「코드 불러오기」에 붙여 넣는다';
        } catch {
          document.execCommand('copy');
          note.textContent = '선택해 두었다 — 길게 눌러 복사한다';
        }
      };
      row.append(copy);
    }
    if (opts.cancel !== null) {
      const cancel = button(opts.cancel ?? '취소', false);
      cancel.onclick = () => close(null);
      row.append(cancel);
    }
    const ok = button(opts.ok ?? '확인', true);
    ok.onclick = () => close(field ? field.value : '');
    row.append(ok);
    box.append(row);

    // 창 밖으로 입력이 새어 나가 게임이 반응하지 않게 막는다.
    for (const type of ['pointerdown', 'pointerup', 'keydown', 'keyup', 'wheel']) {
      overlay.addEventListener(type, (e) => e.stopPropagation());
    }
    overlay.append(box);
    document.body.append(overlay);
    if (field && !opts.input?.readOnly) field.focus();
    else if (field) field.select();
  });
}
