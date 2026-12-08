/* core.js — どのアプリでも同じ部分(共通の土台)。アプリごとに書き換えず、直すときは全アプリのこのファイルを差し替える。
 * 使い方(index.html の本体スクリプトより前に):<script src="core.js"></script>
 *   Core.init({app:'itdigest', name:'ITトレンド ダイジェスト', schedule:{days:[2,4,6], hour:10}})
 * 提供する機能:
 *   Core.getJSON(path)            キャッシュを避けてJSONを読む
 *   Core.bindSearch(ids, fn)      日本語の変換を途切れさせない検索欄(変換中は再描画しない)
 *   Core.askClaude(prompt)        質問文を入れた状態で claude.ai を開く(コピーもしておく)
 *   Core.backup(state) / Core.restore()   記録をファイルで保存・復元(共有シート → ファイルに保存)
 *   Core.loadStatus() / Core.statusHTML(s)  更新の状態(取得・要約がいつ動いたか)を表示
 */
(function () {
  'use strict';
  const Core = { version: '2026.12.08', cfg: { app: 'app', name: 'アプリ', schedule: null } };
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const pad = n => String(n).padStart(2, '0');
  const WD = '日月火水木金土';

  Core.init = function (cfg) {
    Object.assign(Core.cfg, cfg || {});
    // iPhoneが空き容量不足などで記録を消さないよう、保存を続けるよう頼む(ホーム画面のアプリでは通ることが多い)
    try { navigator.storage && navigator.storage.persist && navigator.storage.persist().catch(() => {}); } catch (_) {}
    if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
    injectCSS();
  };

  Core.getJSON = async function (p) {
    const r = await fetch(p + (p.includes('?') ? '&' : '?') + 't=' + Date.now(), { cache: 'no-store' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return r.json();
  };

  /* ---- 検索欄:IME(日本語変換)中は何もしない。確定後と、英数字は少し待ってから fn(id, value) ---- */
  Core.bindSearch = function (ids, fn) {
    let composing = false, timer = null;
    const mine = e => e.target && ids.includes(e.target.id);
    const fire = el => {
      if (composing) return;
      const id = el.id, val = el.value, pos = el.selectionStart;
      fn(id, val);
      const b = document.getElementById(id);  // 画面を作り直した後の新しい入力欄にフォーカスを戻す
      if (b && document.activeElement !== b) { b.focus({ preventScroll: true }); try { b.setSelectionRange(pos, pos); } catch (_) {} }
    };
    document.addEventListener('compositionstart', e => { if (mine(e)) { composing = true; clearTimeout(timer); } });
    document.addEventListener('compositionend', e => { if (mine(e)) { composing = false; clearTimeout(timer); timer = setTimeout(() => fire(e.target), 0); } });
    document.addEventListener('input', e => {
      if (!mine(e) || composing || e.isComposing) return;
      clearTimeout(timer); const el = e.target; timer = setTimeout(() => fire(el), 200);
    });
  };

  /* ---- Claudeに聞く:?q= で入力欄に入れて開く。入らなかったとき用にコピーもしておく ---- */
  Core.askClaude = function (prompt) {
    const p = String(prompt || '');
    try { navigator.clipboard && navigator.clipboard.writeText(p).catch(() => {}); } catch (_) {}
    const q = p.length > 3500 ? p.slice(0, 3500) + '…' : p;  // URLが長すぎると開けないため
    window.open('https://claude.ai/new?q=' + encodeURIComponent(q), '_blank', 'noopener');
    return '質問を入れた状態でClaudeを開きました。入力欄が空なら、コピー済みの質問文を貼り付けて送信してください。';
  };

  /* ---- 記録のバックアップ(ファイル) ---- */
  Core.backup = async function (state) {
    const d = new Date();
    const name = `${Core.cfg.app}-backup-${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}.json`;
    const body = JSON.stringify({ app: Core.cfg.app, saved_at: d.toISOString(), state });
    const blob = new Blob([body], { type: 'application/json' });
    try {
      const file = new File([blob], name, { type: 'application/json' });
      if (navigator.canShare && navigator.canShare({ files: [file] })) {
        await navigator.share({ files: [file], title: name });  // iPhone:共有シート →「"ファイル"に保存」
        return '保存しました';
      }
    } catch (e) { if (e && e.name === 'AbortError') return 'キャンセルしました'; }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
    return 'ダウンロードしました';
  };
  Core.restore = function () {  // ボタンを押したときに呼ぶ(ファイル選択はタップ操作の中でしか開けない)
    return new Promise((res, rej) => {
      const i = document.createElement('input'); i.type = 'file'; i.accept = '.json,application/json';
      i.onchange = async () => {
        try {
          const f = i.files && i.files[0]; if (!f) throw new Error('ファイルが選ばれていません');
          const d = JSON.parse(await f.text());
          if (d && d.app && d.state) { if (d.app !== Core.cfg.app) throw new Error('別のアプリの記録です'); res(d.state); }
          else if (d && typeof d === 'object') res(d);  // 以前の「記録をコピー」形式も受け付ける
          else throw new Error('記録のファイルではありません');
        } catch (e) { rej(e); }
      };
      i.click();
    });
  };

  /* ---- 更新の状態 ---- */
  // data/status/fetch.json … GitHub Actions が記事を取得したとき書く
  // data/status/build.json … Claude のタスクが号を作ったとき書く
  Core.loadStatus = async function () {
    const [f, b] = await Promise.all([Core.getJSON('data/status/fetch.json').catch(() => null), Core.getJSON('data/status/build.json').catch(() => null)]);
    return { fetch: f, build: b };
  };
  const parseJST = s => { if (!s) return null; const d = new Date(String(s).length <= 16 ? s + ':00+09:00' : s); return isNaN(d) ? null : d; };
  const fmt = d => { const j = new Date(d.getTime() + 9 * 3600e3); return `${j.getUTCMonth() + 1}/${j.getUTCDate()}(${WD[j.getUTCDay()]}) ${j.getUTCHours()}:${pad(j.getUTCMinutes())}`; };
  const ago = d => { const h = (Date.now() - d) / 3600e3; return h < 1 ? 'たった今' : h < 24 ? `${Math.floor(h)}時間前` : `${Math.floor(h / 24)}日前`; };
  // 予定では最後にいつ更新されているはずか(schedule.days の曜日、hour 時以降)
  function lastDue(s) {
    if (!s || !s.days) return null;
    const now = new Date(Date.now() + 9 * 3600e3);
    for (let i = 0; i < 8; i++) {
      const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() - i, (s.hour || 10) - 9));
      if (s.days.includes(new Date(d.getTime() + 9 * 3600e3).getUTCDay()) && d <= Date.now()) return new Date(d.getTime() - 4 * 3600e3);  // 4時間前から実行された分も可
    }
    return null;
  }
  Core.statusInfo = function (s) {
    const out = { level: 'ok', head: '', notes: [] };
    const b = s && s.build, f = s && s.fetch;
    const bAt = b && parseJST(b.at), fAt = f && parseJST(f.at);
    if (!bAt) { out.level = 'wait'; out.head = 'まだ一度も更新されていません'; }
    else {
      out.head = `最終更新 ${fmt(bAt)}(${ago(bAt)})`;
      const due = lastDue(Core.cfg.schedule);
      if (due && bAt < due) { out.level = 'warn'; out.notes.push('予定の更新が来ていません。Claudeのタスクの実行画面を確認してください。'); }
      if (!b.edition && Date.now() - bAt < 3 * 86400e3) { out.level = 'warn'; out.notes.push('前回の更新では新しい号が作られませんでした。'); }
      if (b.note) out.notes.push(String(b.note));
    }
    if (f) {
      const bad = (f.sources || []).filter(x => !x.ok).map(x => x.name);
      if (bad.length) { if (out.level === 'ok') out.level = 'warn'; out.notes.push('読めなかった情報源:' + bad.join('、')); }
      if (fAt && Date.now() - fAt > 36 * 3600e3) { out.level = 'warn'; out.notes.push(`記事の取得(GitHub Actions)が${ago(fAt)}から止まっています。`); }
    }
    return out;
  };
  Core.statusHTML = function (s) {
    const i = Core.statusInfo(s);
    const b = s && s.build;
    const detail = b ? [b.edition ? `号 ${b.edition}` : '', b.items != null ? `記事 ${b.items}件` : '', b.terms_added ? `用語 +${b.terms_added}` : ''].filter(Boolean).join(' ・ ') : '';
    return `<details class="cst ${i.level}"><summary><i></i><span>${esc(i.head)}</span>${i.level === 'warn' ? '<b>要確認</b>' : ''}</summary>` +
      `<div>${detail ? `<p>${esc(detail)}</p>` : ''}${i.notes.map(n => `<p>${esc(n)}</p>`).join('')}${s && s.fetch && s.fetch.at ? `<p>記事の取得:${esc(fmt(parseJST(s.fetch.at)))}</p>` : ''}</div></details>`;
  };
  function injectCSS() {
    if (document.getElementById('core-css')) return;
    const st = document.createElement('style'); st.id = 'core-css';
    st.textContent = `.cst{font-size:12.5px;color:var(--sub,#667);margin:8px 0}.cst summary{display:flex;align-items:center;gap:7px;cursor:pointer;list-style:none}.cst summary::-webkit-details-marker{display:none}
.cst i{width:7px;height:7px;border-radius:50%;background:#2fa36b;flex:none}.cst.warn i{background:#e08a00}.cst.wait i{background:#999}
.cst b{font-size:11px;color:#fff;background:#e08a00;border-radius:5px;padding:0 6px}.cst>div{margin:6px 0 0 14px}.cst p{margin:2px 0}`;
    document.head.appendChild(st);
  }

  window.Core = Core;
})();
