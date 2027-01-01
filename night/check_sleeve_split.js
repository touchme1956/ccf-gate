#!/usr/bin/env node
/* night/check_sleeve_split.js — 入金総額を城/網へどう割るかを実ブラウザで確かめる
 *
 * ■ なぜ要るか（実害）
 *   2026-09-22、ユーザーが総額に 100万 を入れたら **全額が網へ**行った。
 *   これは故障ではなく v9.9.167（2026-08-21 ユーザー明示指示「足りないものから順番に投資する」）の
 *   設計どおり——城 47.7% が目標 30% を 17.7pt 超過していたので取り分が 0 になった。
 *   ユーザー指示「常に網70%城30%になるように配れるような仕様にしてほしい」で
 *   `portfolio.json` の `target.sleeve_split_mode` を新設し `target`（常に目標比）を既定にした。
 *
 * ■ 判定
 *   ① mode='target' … 100万 → 城30万 / 網70万（今の姿に関係なく）
 *   ② 合計が総額にぴったり一致する（端数を寄せる規約）
 *   ③ 採らなかったほう（不足按分）の金額を画面に併記する（v9.9.52＝どちらも隠さない）
 *   ④ mode='gap' に戻すと v9.9.167 の挙動（超過側は0）へ戻る＝1語で可逆
 *   ⑤ 比率を変えると（城50/網50）追随する＝比率を書き写していない
 *   ⑪ 割り方 'cat'（区分の比率が最優先・2026-10-05）／⑬ 区分は ETF側の各本と個別株（v9.9.201・NASDAQ100/XLK/SMH/個別株）
 *   ⑫ 実データ（state.json＋全パック）で 注文書・◈ ETF の節・上の1行・区分の比率の表が同じことを言う
 *   ⑭ iDeCo（v9.9.202）: 自動引き落としの分は注文書で配らず、'cat' では NASDAQ100 の区分を先に買ったものとして数える
 *   ⑮ こどもNISA（v9.9.203）: 子どもの口座の自動の積立も注文書で配らない・NISA の月の計画より少なければ知らせる。
 *      2026-10-08「比率に数えて」から iDeCo と同じく bucket（NASDAQ100）の区分に数える（ccfCatBudget の pre は配列も受け、区分ごとに足す）・
 *      注文書の行の「✓ 保有へ」で口座 こどもNISA のロットを🏦保有へ足す・bucket が空なら比率の外（旧の扱い）
 *   ⑯ その他 ETF・投資信託（v9.9.206）: target.ami_other の buy の本（2026-10-10 から ITA・それまで XLK）の区分に、目標0%の本と目標に無い本の保有も数える・
 *      区分の名前は「その他 ETF・投資信託」・設定を消せば v9.9.203 の姿（buy の本だけの区分＋区分の外の「その他」の1行）。
 *      実データの部分は buy の本を正本（portfolio.json）から読む——買う本を替えても検査を書き換えずに済む。
 *      2026-10-13「ITAはその他ETF投資信託はなくして」で正本から ami_other を外した（コードの道は残す）——正本に無ければ
 *      設定のある形（買う本 ITA）を検査の中で作って見続ける（正本は触らない）
 *   ⑰ 同じ扱いの本（v9.9.214・2026-10-12「XLKはQQQと同じ扱いに」）: target.ami_same_bucket の本（XLK）は QQQM と同じく目標の本（iFreeNEXT）の区分に数え、
 *      その他には数えない・表示は「同じ指数」でなく「同じ扱い」・設定を消せば XLK はその他へ戻る（実データの部分も ⑯ と同じく、正本に
 *      ami_other が無ければ設定のある形を作って見る）
 *   ⑱ 持っていない個別株を先に（v9.9.215・2026-10-12「個別株の持っていない銘柄を優先して」）: catIn._unownedFirst なら保有ゼロの個別株を
 *      区分の比率より先に1株ずつ（候補の規則・並びは従来のまま・入金で買えるだけ）・残りを区分の比率で・設定が無ければ旧の姿
 *   ⑲ その他の区分をなくした（2026-10-13「ITAはその他ETF投資信託はなくして」）: 正本に ami_other が無ければ、ITA は SHLD・XLV・FBT と
 *      同じく自分だけの区分（名前は ITA）・注文書のどこにも「その他 ETF・投資信託」が出ない・XLK は NASDAQ100 に数える・
 *      今の保有では区分の外の「その他（目標0%…）」の行も出ない
 *   ★⑯⑰⑲ の実データで見る本（OTHER_BOOK）: ITA が正本で目標>0 なら ITA。2026-10-22「ITAをppaに5％移して」→ MISL へ替えて ITA を0%にした
 *      ので、0%なら正本の目標>0 の ETF（NASDAQ100・SMH・投資信託・暗号資産以外）を ami_names の順で（名指しの ITA をやめた・⑳ と同じ作法）
 *   ⑳ 持っていない本を先に・ETF も（2026-10-13「個別株優先やめて持ってないやつ優先」）: catIn._unownedFirst==='all' なら、保有ゼロの
 *      ETF・投資信託の1株で買う本も個別株と一緒に区分の比率より先に1株ずつ（目標の大きい順→1株の安い順・金額で買う本と
 *      不足が半株に届かない本は候補にしない）・true/'castle' は個別株だけ（⑱）。実データは盤に値段の無い本（XLV・FBT・SHLD・
 *      main に入るまで）へ検査の中で値段を足して見る（盤に値段があればそちらを使う）。⑱ の実データの部分は 'castle' を検査の中で作って見る
 *
 *   ㉑ 投資信託の区分が2つ（2026-10-14「SMH15％SOX10に変えてマージして」＝楽天・プラス・SOX）: 端数と使い残しは2つの投資信託の区分へ取り分の比で・
 *      2本ともお金を受ける月の行の文・旧の組み方（mkNb）の端数は1回だけ。2026-10-15「SMH1本に変えて」で正本から楽天・プラス・SOX を外した
 *      （コードの道は残す）——正本に無ければ、2本の形（SMH の10を楽天・プラス・SOX へ・ami_funds は旧の設定 target.ami_mix_superseded_2026_10_15d）を
 *      検査の中で作って見続ける（正本は触らない・盤に基準価額が無ければ検査の中で足す）。2026-10-16「… SMTモメンタム10％ …」で正本の投資信託が
 *      再び2つ（iFreeNEXT と SMT 米国株式モメンタム）になったので、正本に2つ以上あれば正本の形のまま見る（楽天・プラス・SOX を足して3つにしない）。
 *      同日の最終「… 個別株10％ これが最終で」で SMT を外して1本に戻った＝旧の設定から2本の形を作る道へ戻る（コードは変えていない）
 *
 *   ㉕ 別枠＝比率の計算に入れない（2026-11-15 ユーザー明示指示「マイクロソフトとASMLはもう別枠として計算して」→ 選択「比率の計算から外す」・v9.9.223）:
 *         target.ratio_outside の本は区分の比率の分母にも、どの区分の「今」にも数えない（ami_same_bucket に名前があっても別枠が先）。
 *         合成: 分母・各区分の%・区分の取り分・席の入れ替わりの帯の文／実データ: 区分の表の「⊘ 別枠」の行・個別株の節の「⊘ 別枠」・引き継ぎに出さない・
 *         🛒買付順位の印「・別枠」・目標ポートフォリオの「別枠」・設定を外すと個別株の区分（引き継ぎ）へ戻る
 *   ㉔ 個別株の MSFT を NASDAQ100 の区分に数える（2026-11-02 ユーザー明示指示「MSFTはNASDAQ100に入れて」・v9.9.222）:
 *      ① 合成: 数える先の表示名（cinNm）は投資信託の本なら指数の名前（IFREE-NDX → NASDAQ100）・ETF はティッカー（SMH）。
 *         席の入れ替わりの帯は、区分に数える社が出ても「引き継ぐ」と言わず「売らずに持ち続ける・NASDAQ100 の区分に数える」
 *      ② 実データ（正本・cat・入金20万）: NASDAQ100 の区分の今が MSFT の分だけ増え、個別株の区分の今が同じだけ減る（MSFT・ASML の2社とも ETF の区分＝個別株は0%）・
 *         引き継ぎに MSFT が出ない・表の名前に MSFT・🛒買付順位の印「NASDAQ100 に数える」・目標ポートフォリオの MSFT の行も「NASDAQ100 に数える」・
 *         画面のどこにも「IFREE-NDX に数える」と出ない
 *   ㉓ 個別株の保有を ETF の区分に数える（2026-11-02 ユーザー明示指示「ASMLはSMHに入れて」）: target.ami_same_bucket に個別株（城）の名前があれば、
 *      その保有は ETF の区分（ASML → SMH）の「今」に足し、個別株の区分の「今」から引く（ccfPfLive の cin・ccfNetRows）。行そのものは個別株のまま。
 *      ① 合成の保有で純関数（区分の保有・個別株の比率・ETF の名前の一覧に入れない・区分の名前「◈ SMH（同じ扱いの ASML を含む）」）
 *      ② 実データ（正本・cat・入金20万）: SMH の区分の今が ASML の分だけ増え、個別株の区分の今が同じだけ減る・引き継ぎに ASML を出さない・
 *         🛒買付順位の ASML の印「SMH に数える」・設定を外すと元へ戻る
 *
 * playwright が要るので CI には入れていない。使い方: node night/check_sleeve_split.js
 */
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.dirname(__dirname), PORT = 8795;
const CHROME = process.env.CHROME_PATH || '/opt/pw-browsers/chromium-1194/chrome-linux/chrome';

let OVER = null;                      // portfolio.json を差し替えて配る（正本は触らない）
let DASHX = null;                     // ⑳: out/dashboard.json の quotes に無い本だけ値段を足して配る（盤にまだ値段の無い本・正本は触らない）
const srv = http.createServer((q, r) => {
  const rel = decodeURIComponent(q.url.split('?')[0]);
  if (OVER && rel.endsWith('/portfolio.json')) {
    r.writeHead(200, { 'Content-Type': 'application/json' }); r.end(JSON.stringify(OVER)); return;
  }
  if (DASHX && rel.endsWith('/out/dashboard.json')) {
    try { const j = JSON.parse(fs.readFileSync(path.join(ROOT, 'out/dashboard.json'), 'utf8')); j.quotes = j.quotes || {};
      for (const t in DASHX) if (!(j.quotes[t] && +j.quotes[t].px > 0)) j.quotes[t] = DASHX[t];
      r.writeHead(200, { 'Content-Type': 'application/json' }); r.end(JSON.stringify(j)); return; } catch (e) { /* 読めなければ元のまま */ }
  }
  let f = path.join(ROOT, rel);
  if (f.endsWith('/')) f += 'index.html';
  try {
    const b = fs.readFileSync(f);
    r.writeHead(200, { 'Content-Type': f.endsWith('.js') ? 'text/javascript'
      : f.endsWith('.json') ? 'application/json' : 'text/html' });
    r.end(b);
  } catch (e) { r.writeHead(404); r.end('x'); }
});

(async () => {
  await new Promise(s => srv.listen(PORT, s));
  const base = JSON.parse(fs.readFileSync(path.join(ROOT, 'portfolio.json'), 'utf8'));
  const b = await chromium.launch({ executablePath: CHROME });
  const pg = await b.newPage();
  const errs = []; pg.on('pageerror', e => errs.push(String(e)));
  let ng = 0;
  const ok = (c, m) => { console.log((c ? '  ✓ ' : '  ✗ ') + m); if (!c) ng++; };

  // 総額を入れて ccfSleeveSplit() を直接読む（表示層でなく判定そのものを見る）
  const split = async (yen) => pg.evaluate(y => {
    localStorage.setItem('pf:monthly_total', String(y));
    return ccfSleeveSplit();
  }, yen);

  const load = async (over) => {
    OVER = over;
    await pg.goto('http://localhost:' + PORT + '/index.html');
    await pg.waitForTimeout(1200);
    // ⚠ v9.9.217〜: 台帳が空の端末では起動時に全パックを自動で取り込む。v9.9.218 からその最中の🛒買付順位は
    //   「取り込み中」だけを出し注文書を作らない（欠けた台帳で選ばない）＝画面の文を読む前に取り込みの終わりを待つ。
    //   同じページの中で台帳は残るので、待つのは最初の load だけ（約1分）
    //   （取り込みが始まる前に読んで素通りしないよう、終わった〔done/fail〕か、台帳が既にあって取り込みが無い〔null〕まで待つ）
    for (let i = 0; i < 180; i++) {
      const r = await pg.evaluate(() => ({ st: window.__ccfAutoImp, n: Object.keys(localStorage).filter(k => k.indexOf('g7:') === 0).length }));
      if (r.st === 'done' || r.st === 'fail' || (r.st === null && r.n > 0)) break;
      await pg.waitForTimeout(1000);
    }
    // ⚠ Ⅵ買付順位は**クリックされるまで描かれない**ので、renderPlan の中で置かれる
    //   window.__ccfSleeveTarget もそれまで null＝mode が 'unknown' へ倒れる。
    //   初版はここで躓いた（「測っていない」が「目標比で割った」に見える経路そのもの）。
    await pg.evaluate(() => showPage(5));
    await pg.waitForTimeout(2600);            // renderPlan が portfolio.json を読み終わるまで
  };

  console.log('■ 総額の割り方（night/check_sleeve_split.js）');

  // ★検査は**正本の既定値を写さない**。mode を明示して両方の挙動を固定し、
  //   「今どちらが選ばれているか」は portfolio.json から読んで**報告するだけ**にする。
  //   ⚠初版は既定を 'target' と書き写していたので、2026-09-22 に正本を 'gap' へ戻した瞬間に
  //     4件が落ちた——コードは正しいのに検査だけが古い値で鳴る、この台帳が繰り返し踏んだ型。
  // ★2027-01-01: 正本は自動の積立を入金額から引かない（target.auto_separate_deposit＝true・比率にだけ数える）。
  //   ⑭⑮ は引く形（旧）を見る検査なので、withMode は既定で引く形にし、新しい形は ㉕ で見る
  const withMode = (m, sep) => { const o = JSON.parse(JSON.stringify(base)); o.target.sleeve_split_mode = m; o.target.auto_separate_deposit = !!sep; return o; };
  // ★2026-11-02: 正本は持っている個別株（MSFT・ASML）を2社とも ETF の区分に数える（ami_same_bucket・v9.9.221〜222）＝今の袖は 城0% / 網100% で
  //   どちらも目標どおり（不足が無い＝門は 'full'＝目標比で割る・正しい挙動）。①②⑥ と cat の倒れ方は「城が目標を超えている月」の割り方を見る検査なので、
  //   個別株（state.json の castle の行）を ETF の区分に数えない形（11-02 より前の数え方）で見る
  const CASTLE_T = (() => { try { const st = JSON.parse(fs.readFileSync(path.join(ROOT, 'state.json'), 'utf8')).data || {};
      return (JSON.parse(st['pf:portfolio'] || '{}').positions || []).filter(p => p.sleeve === 'castle').map(p => String(p.t).toUpperCase()); } catch (e) { return []; } })();
  //   ★2026-11-15（v9.9.223）: 正本は MSFT・ASML を別枠（target.ratio_outside＝比率の計算に入れない）にした——同じ理由で、この形では別枠からも外す（個別株の区分に数える）
  const ownCastle = (o) => { const sb = o && o.target && o.target.ami_same_bucket;
    if (sb) for (const k of Object.keys(sb)) if (Array.isArray(sb[k])) sb[k] = sb[k].filter(t => !CASTLE_T.includes(String(t).toUpperCase()));
    if (o && o.target && Array.isArray(o.target.ratio_outside)) o.target.ratio_outside = o.target.ratio_outside.filter(t => !CASTLE_T.includes(String(t).toUpperCase()));
    return o; };
  // ★2026-10-27: 正本の個別株が0%（ETFだけ）のとき、持っていない個別株を先に買う検査（⑱・⑳ の castle）は個別株10%・ETF×0.9 の形で見る
  //   （個別株の目標が0なら先に買う個別株は無いのが正しい＝検査の前提が成り立たない）
  const castleSim = (o) => { if (+o.target.shiro_castle_pct === 0) { o.target.shiro_castle_pct = 10; o.target.ami_net_pct = 90;
    for (const k in o.target.ami_weights) o.target.ami_weights[k] = +o.target.ami_weights[k] * 0.9; } return o; };

  // ① mode='target' … 今の姿に関係なく常に目標比
  await load(ownCastle(withMode('target')));
  let sp = await split(1000000);
  const now = sp && sp.now ? sp.now : null;
  console.log('   今の袖: ' + (now ? '城' + now.c.toFixed(1) + '% / 網' + now.n.toFixed(1) + '%' : '(読めず)')
    + '　目標 城' + (sp && sp.cPct) + ' / 網' + (sp && sp.nPct));
  ok(sp && sp.mode === 'fixed', "① mode='target' → fixed（常に目標比）");
  // ⚠ 期待値も**正本の比率から作る**（初版は 30/70 を書き写しており、v9.9.188 で 20/80 へ変えた瞬間に鳴った）
  const wantC = sp ? Math.round(1000000 * sp.cPct / (sp.cPct + sp.nPct)) : NaN;
  ok(sp && sp.castle === wantC && sp.net === 1000000 - wantC,
     '   100万 → 城 ' + (sp && sp.castle && sp.castle.toLocaleString()) + ' / 網 ' + (sp && sp.net && sp.net.toLocaleString())
     + '（目標比 ' + (sp && sp.cPct) + ':' + (sp && sp.nPct) + ' なら 城' + (isFinite(wantC) ? wantC.toLocaleString() : '?') + 'が正）');
  ok(sp && (sp.castle + sp.net) === 1000000, '   合計が総額にぴったり一致');
  await pg.evaluate(() => ccfSetTotalAmt({ value: '1000000' }));
  await pg.waitForTimeout(1200);
  let txt = await pg.locator('#pg5').innerText().catch(() => '');
  ok(/常に目標比/.test(txt), '   画面に「常に目標比」と出る');
  ok(/足りないほうから/.test(txt), '   採らなかったほう（不足按分）も併記＝どちらも隠さない');

  // ② mode='gap' … 不足側に厚く（超過側は0）
  await load(ownCastle(withMode('gap')));
  sp = await split(1000000);
  ok(sp && sp.mode === 'gap', "② mode='gap' → 不足側に厚く");
  ok(sp && sp.castle === 0 && sp.net === 1000000,
     '   城が目標超過なので 城 ¥0 / 網 ¥1,000,000（2026-09-22 に見えた挙動）');
  ok(sp && (sp.castle + sp.net) === 1000000, '   合計が総額にぴったり一致');
  await pg.evaluate(() => ccfSetTotalAmt({ value: '1000000' }));
  await pg.waitForTimeout(1200);
  txt = await pg.locator('#pg5').innerText().catch(() => '');
  ok(/足りないほうから/.test(txt), '   画面に「足りないほうから」と出る');
  ok(/目標比/.test(txt), '   採らなかったほう（目標比）も併記＝どちらも隠さない');

  // ③ 城が目標を下回れば gap でも城へ配る＝恒久的に0ではない
  const under = JSON.parse(JSON.stringify(base));
  under.target.sleeve_split_mode = 'gap';
  under.target.shiro_castle_pct = 80; under.target.ami_net_pct = 20;   // 城を大きく不足させる
  await load(under);
  sp = await split(1000000);
  ok(sp && sp.castle > 0 && sp.net === 0,
     '③ 城が目標を下回ると gap でも城へ配る（城 ¥' + (sp && sp.castle && sp.castle.toLocaleString()) + '）＝恒久的に0ではない');

  // ④ 比率を変えると追随する（書き写していない）
  await load(Object.assign(withMode('target'), { target: Object.assign({}, base.target, { sleeve_split_mode: 'target', shiro_castle_pct: 50, ami_net_pct: 50 }) }));
  sp = await split(1000000);
  ok(sp && sp.castle === 500000 && sp.net === 500000,
     '④ 城50/網50 にすると 城¥500,000 / 網¥500,000＝比率を書き写していない');

  // ⑤ 正本がいまどちらを選んでいるかは**読んで報告するだけ**（期待値を書き写さない）
  const live = String((base.target && base.target.sleeve_split_mode) || 'target').toLowerCase();
  await load(null);
  sp = await split(1000000);
  // ★'name'（2026-09-25 新設・銘柄ごとの不足から）は台帳が空のこの検査では材料（銘柄の不足）が無いので
  //   門は 'gap_fallback' と**名乗って** gap へ倒す＝どちらも「正本の name が効いている」の正しい姿
  // ★'cat'（2026-10-05 新設・区分の比率が最優先）も台帳が空だと材料（区分の今の%）が無いので 'cat_fallback' と名乗って gap へ倒す
  const want = (live === 'gap') ? ['gap'] : (live === 'name') ? ['name', 'gap_fallback'] : (live === 'cat') ? ['cat', 'cat_fallback'] : ['fixed'];
  ok(sp && want.includes(sp.mode),
     "⑤ 正本(portfolio.json)の mode='" + live + "' が門にそのまま効いている（判定 " + (sp && sp.mode) + '）'
     + ' → 城 ¥' + (sp && sp.castle && sp.castle.toLocaleString()) + ' / 網 ¥' + (sp && sp.net && sp.net.toLocaleString()));

  // ⑥ mode='name' … 銘柄ごとの不足の合計の比で割る（材料を与えて判定そのものを見る）
  await load(ownCastle(withMode('name')));
  sp = await pg.evaluate(() => { window.__ccfNameGap = { c: 1, n: 3 }; localStorage.setItem('pf:monthly_total', '1000000'); return ccfSleeveSplit(); });
  ok(sp && sp.mode === 'name' && sp.castle === 250000 && sp.net === 750000,
     "⑥ mode='name' → 銘柄の不足 個別1:ETF3 なら 城¥250,000 / 網¥750,000（判定 " + (sp && sp.mode) + ' / 城 ¥' + (sp && sp.castle && sp.castle.toLocaleString()) + '）');
  sp = await pg.evaluate(() => { window.__ccfNameGap = undefined; return ccfSleeveSplit(); });
  ok(sp && sp.mode === 'gap_fallback', "   材料が無ければ 'gap_fallback' と名乗って gap へ倒す（黙って別の割り方にしない）");

  // ⑦ 1株単位の注文（v9.9.196・2026-09-29）: 合成の数字で判定そのものを見る
  //   総資産 242万・入金17万。CW/LRCX/TDG は保有0・目標4%、MSFT は目標4%に対し26%、SMH は目標20%に対し15.7%、
  //   iFreeNEXT（金額で買える）は目標60%。期待: 不足÷目標の大きい CW・LRCX を1株ずつ（安い LRCX が先）、
  //   SMH は残りが1株に届かず来月、TDG は1株(17.7万)が入金より高い、残り ¥34,400 は全部 iFreeNEXT、現金は残さない
  const ws = await pg.evaluate(() => ccfWholeSharePlan([
    { k: 'CW', tw: 4, pos: 0, jpy: 85600 }, { k: 'LRCX', tw: 4, pos: 0, jpy: 50000 },
    { k: 'TDG', tw: 4, pos: 0, jpy: 177000 }, { k: 'MSFT', tw: 4, pos: 26, jpy: 79000 },
    { k: 'SMH', tw: 20, pos: 15.7, jpy: 95800 }, { k: 'IFREE', tw: 60, pos: 16, frac: true }], 170000, 2420000));
  ok(ws && ws.buy.CW && ws.buy.CW.sh === 1 && ws.buy.LRCX && ws.buy.LRCX.sh === 1 && !ws.buy.MSFT && !ws.buy.SMH,
     '⑦ 1株単位: 保有0の CW・LRCX を1株ずつ・目標超過の MSFT は買わない（' + JSON.stringify(ws && ws.buy) + '）');
  ok(ws && ws.big.some(x => x.k === 'TDG') && ws.short.some(x => x.k === 'SMH'),
     '   TDG は「1株が入金より高い」・SMH は「今月は先の銘柄で尽きた」と名指し');
  ok(ws && ws.frac.IFREE === 34400 && ws.rest === 0,
     '   残り ¥34,400 は全部 iFreeNEXT へ・現金は残さない（frac ' + (ws && ws.frac.IFREE) + ' / rest ' + (ws && ws.rest) + '）');
  const ws2 = await pg.evaluate(() => ccfWholeSharePlan([
    { k: 'A', tw: 4, pos: 3.9, jpy: 50000 }, { k: 'F', tw: 60, pos: 70, frac: true }], 170000, 2420000));
  ok(ws2 && !ws2.buy.A && ws2.wait.some(x => x.k === 'A') && ws2.frac.F === 170000,
     '   不足が1株の半分未満なら待つ・投資信託が目標超過でも残りの円はそこへ（現金で残さない）');
  // ⑧ 注文書の表示
  const html = await pg.evaluate(() => {
    const px = { CW: 85600, LRCX: 50000 };
    const pass = [{ nm: 'CW', t: 'CW', pos: 0 }, { nm: 'LRCX', t: 'LRCX', pos: 0 }, { nm: 'VRSK', t: 'VRSK', pos: 0 }];
    const tw = r => (r.t === 'VRSK' ? 0 : 4);
    const pxInfo = r => px[r.t] ? { jpy: px[r.t], px: px[r.t] / 150, ccy: 'USD', label: '$' + (px[r.t] / 150).toFixed(2) } : null;
    const NO = { tot: 2420000, rows: [{ t: 'IFREE-NDX', nm: 'iFreeNEXT', tw: 60, pos: 16, jpy: 5.8, fund: { navPer: 10000 }, alias: [] },
      { t: 'SMH', tw: 20, pos: 15.7, jpy: 95800, label: '1株 ¥95,800' }, { t: 'XLK', tw: 0, pos: 30, jpy: 30000 }] };
    return ccfWholeShareBody(pass, tw, pxInfo, NO, 170000);
  });
  // 2026-09-29 ユーザー指示「買付順位のNISAの文言は消して」→ 口座の文言が**出ない**ことを確かめる
  ok(html && !/NISA|つみたて|特定口座/.test(html.html) && /iFreeNEXT/.test(html.html),
     '⑧ 注文書に NISA・つみたて・特定口座の文言が出ない（行そのものは出る）');
  ok(html && !/VRSK/.test(html.html) && /XLK：目標0%/.test(html.html.replace(/<[^>]+>/g, '')),
     '   目標0%の門外例外（VRSK）は出さない・目標0%の ETF は「目標0%（売らない）」とまとめる');
  ok(html && (html.castle + html.net + html.rest) === 170000,
     '   個別＋ETF＋残り＝入金額にぴったり（個別 ' + (html && html.castle) + ' / ETF ' + (html && html.net) + ' / 残り ' + (html && html.rest) + '）');
  // ⑨ 門外例外の出口条件（watch_exceptions の exit_stop）が立った社は今月の注文から外す（売りではない）
  const stop = await pg.evaluate(() => {
    const keep = window.__ccfExWatch;
    window.__ccfExWatch = { CW: { t: 'CW', exit_stop: true, intcov_ttm: 1.8, exit_intcov_min: 2, asof: '2026-06-27' } };
    const pxInfo = r => ({ jpy: 85600, px: 570, ccy: 'USD', label: '$570' });
    const o = ccfWholeShareBody([{ nm: 'CW', t: 'CW', pos: 0 }], () => 4, pxInfo,
      { tot: 2420000, rows: [{ t: 'IFREE-NDX', nm: 'iFreeNEXT', tw: 60, pos: 16, jpy: 5.8, fund: { navPer: 10000 }, alias: [] }] }, 170000);
    window.__ccfExWatch = keep; return o;
  });
  ok(stop && stop.castle === 0 && /出口条件/.test(stop.html) && stop.net === 170000,
     '⑨ 出口条件の線を割った社は注文から外し、名指しする（個別 ' + (stop && stop.castle) + ' / ETF ' + (stop && stop.net) + '）');

  // ⑩ 席の順位で重み（v9.9.198・2026-10-05 ユーザー明示指示「門を10銘柄にして。…上位5社は比率を高めにして。」）
  //   ccfRankWeights は相対の重みを個別の按分枠へ正規化する。正本の重みは写さず、ここでは合成の数字で判定そのものを見る
  const rk = await pg.evaluate(() => {
    const L = n => Array.from({ length: n }, (_, i) => ({ t: 'S' + (i + 1) }));
    const U = [5, 5, 5, 5, 5, 3, 3, 3, 3, 3];
    return {
      full: ccfRankWeights(L(10), 20, Infinity, U),
      nine: ccfRankWeights(L(9), 20, Infinity, U),
      ex: ccfRankWeights(L(3).concat([{ t: 'EX', ex: true }]), 20, Infinity, [5, 3]),
      bad: ccfRankWeights(L(3), 20, Infinity, [5, 0, 3]), none: ccfRankWeights(L(3), 20, Infinity, null)
    };
  });
  const r2 = x => Math.round(x * 100) / 100, sum = o => r2(Object.values(o || {}).reduce((a, v) => a + v, 0));
  ok(rk.full && rk.full.mode === 'rank' && r2(rk.full.w.S1) === 2.5 && r2(rk.full.w.S5) === 2.5 && r2(rk.full.w.S6) === 1.5
     && r2(rk.full.w.S10) === 1.5 && sum(rk.full.w) === 20 && rk.full.tier.S6 === '席6位',
     '⑩ 席の順位で重み: 10社 [5×5,3×5]・個別20% → 上位5社 2.5% / 6〜10位 1.5%・合計20%（' + (rk.full && r2(rk.full.w.S1)) + ' / ' + (rk.full && r2(rk.full.w.S6)) + '）');
  ok(rk.nine && r2(rk.nine.w.S1) === 2.7 && r2(rk.nine.w.S9) === 1.62 && sum(rk.nine.w) === 20,
     '   席が埋まらない月（9社）は先頭の9個で正規化 → 2.70% / 1.62%・合計20%（' + (rk.nine && r2(rk.nine.w.S1)) + ' / ' + (rk.nine && r2(rk.nine.w.S9)) + '）');
  ok(rk.ex && rk.ex.unit.S3 === 3 && rk.ex.unit.EX === 3 && rk.ex.tier.EX === '門外例外' && sum(rk.ex.w) === 20,
     '   重みが足りない順位と按分に入る門外例外は最後の重み（S3 ' + (rk.ex && rk.ex.unit.S3) + ' / EX ' + (rk.ex && rk.ex.unit.EX) + '）');
  ok(rk.bad === null && rk.none === null, '   0以下の重み・重みなしは null（門が均等へ倒して名指しする）');
  // 保有ゼロどうしは「不足÷目標」が同点（1）——同点は目標の大きい社から（v9.9.198）。旧の「安い順」なら B だけが買われる
  const ws3 = await pg.evaluate(() => ccfWholeSharePlan([
    { k: 'A', tw: 2.7, pos: 0, jpy: 60000 }, { k: 'B', tw: 1.62, pos: 0, jpy: 30000 }], 70000, 2420000));
  ok(ws3 && ws3.buy.A && ws3.buy.A.sh === 1 && !ws3.buy.B && ws3.short.some(x => x.k === 'B'),
     '   保有ゼロの同点は目標の大きい社（A 2.7%）から1株・入金が尽きた B（1.62%）は来月（' + JSON.stringify(ws3 && ws3.buy) + '）');

  // ⑪ 区分の比率が最優先（割り方 'cat'・2026-10-05 ユーザー明示指示「買付順位のETF投資信託個別株の比率を最重要として」）
  //   合成の数字で判定そのものを見る（正本の比率・保有は写さない）
  const cat = await pg.evaluate(() => {
    // v9.9.201 から区分の鍵は任意（金額で買える区分は fund の印で決める）——3区分の c/e/f でも結果は v9.9.199 と同じでなければならない
    const K = { tot: 2440000, c: { t: 20, now: 38.2 }, e: { t: 40, now: 46.1 }, f: { t: 40, now: 15.8, fund: true } };
    const B = ccfCatBudget(K, 170000);
    const items = [
      { k: 'LRCX', g: 'c', tw: 2.7, pos: 0, jpy: 50000 }, { k: 'MCO', g: 'c', tw: 2.7, pos: 0, jpy: 80000 },
      { k: 'MSFT', g: 'c', tw: 2.7, pos: 26, jpy: 79000 }, { k: 'SMH', g: 'e', tw: 20, pos: 15.8, jpy: 95800 },
      { k: 'XLK', g: 'e', tw: 20, pos: 30.3, jpy: 39000 }, { k: 'IFREE', g: 'f', tw: 40, pos: 15.8, frac: true }];
    const P = ccfCatSharePlan(items, 170000, 2440000, K);
    // 区分が目標を下回る月: 個別10%・ETF35%・投資信託55%（投資信託だけ超過）
    const K2 = { tot: 2000000, c: { t: 20, now: 10 }, e: { t: 40, now: 35 }, f: { t: 40, now: 55, fund: true } };
    const B2 = ccfCatBudget(K2, 170000);
    const P2 = ccfCatSharePlan([
      { k: 'LRCX', g: 'c', tw: 10, pos: 5, jpy: 50000 }, { k: 'MCO', g: 'c', tw: 10, pos: 5, jpy: 80000 },
      { k: 'SMH', g: 'e', tw: 20, pos: 15, jpy: 95800 }, { k: 'IFREE', g: 'f', tw: 40, pos: 55, frac: true }], 170000, 2000000, K2);
    // 全区分がほぼ目標どおり（不足の合計が入金より小さい）→ 不足を埋めた残りを目標比で
    const B3 = ccfCatBudget({ tot: 2000000, c: { t: 20, now: 20 }, e: { t: 40, now: 40 }, f: { t: 40, now: 40 } }, 170000);
    return { B, P, B2, P2, B3 };
  });
  const bsum = o => ['c', 'e', 'f'].reduce((a, k) => a + ((o[k] && o[k].b) || 0), 0);
  ok(cat.B.c.b === 0 && cat.B.e.b === 0 && cat.B.f.b === 170000 && bsum(cat.B) === 170000,
     "⑪ 割り方 'cat': 個別38.2%・ETF46.1%（どちらも目標超過）・投資信託15.8% → 取り分 個別¥0／ETF¥0／投資信託¥170,000（" + [cat.B.c.b, cat.B.e.b, cat.B.f.b].join(' / ') + '）');
  ok(!Object.keys(cat.P.buy).length && cat.P.frac.IFREE === 170000 && cat.P.rest === 0
     && ['LRCX', 'MCO', 'SMH'].every(k => cat.P.catfull.some(x => x.k === k)),
     '   保有ゼロの LRCX・MCO や SMH 単体の不足があっても、区分が目標超過なら買わない（catfull）・全額 iFreeNEXT（' + JSON.stringify(cat.P.buy) + ' / frac ' + cat.P.frac.IFREE + '）');
  ok(cat.B2.c.b === 98956 && cat.B2.e.b === 71044 && cat.B2.f.b === 0 && bsum(cat.B2) === 170000,
     '   区分の不足で割る: 個別の不足¥234,000・ETF¥168,000・投資信託0 → ¥98,956／¥71,044／¥0（端数1円は不足の大きい区分へ）（' + [cat.B2.c.b, cat.B2.e.b, cat.B2.f.b].join(' / ') + '）');
  ok(cat.P2.buy.LRCX && cat.P2.buy.LRCX.sh === 1 && !cat.P2.buy.MCO && cat.P2.buy.SMH && cat.P2.buy.SMH.sh === 1
     && cat.P2.frac.IFREE === 24200 && cat.P2.rest === 0 && cat.P2.cat.c.spent === 50000 && cat.P2.cat.e.spent === 95800,
     '   区分の中は1株単位: 個別は LRCX 1株（MCO は残りでは買えず来月）・ETF は SMH 1株（不足は投資信託の取り分から）・端数¥24,200 は投資信託（'
     + JSON.stringify(cat.P2.buy) + ' / frac ' + cat.P2.frac.IFREE + ' / rest ' + cat.P2.rest + '）');
  ok(cat.B3.c.b === 34000 && cat.B3.e.b === 68000 && cat.B3.f.b === 68000,
     '   全区分が目標どおりなら目標比で割る（¥34,000／¥68,000／¥68,000）（' + [cat.B3.c.b, cat.B3.e.b, cat.B3.f.b].join(' / ') + '）');
  const catHtml = await pg.evaluate(() => {
    const px = { LRCX: 50000, MCO: 80000 };
    const pass = [{ nm: 'LRCX', t: 'LRCX', pos: 0 }, { nm: 'MCO', t: 'MCO', pos: 0 }];
    const pxInfo = r => px[r.t] ? { jpy: px[r.t], px: px[r.t] / 150, ccy: 'USD', label: '$' + (px[r.t] / 150).toFixed(2) } : null;
    const NO = { tot: 2440000, rows: [{ t: 'IFREE-NDX', nm: 'iFreeNEXT', tw: 40, pos: 15.8, jpy: 5.8, fund: { navPer: 10000 }, alias: ['QQQM'], alPos: 15.8 },
      { t: 'SMH', tw: 20, pos: 15.8, jpy: 95800, label: '1株 ¥95,800' }, { t: 'XLK', tw: 20, pos: 30.3, jpy: 39000, label: '1株 ¥39,000' },
      { t: 'QQQM', tw: 0, pos: 15.8, jpy: 46000, sameAs: 'IFREE-NDX' }, { t: 'GRID', tw: 0, pos: 1.2, jpy: 30000 }] };
    const K = { tot: 2440000, 'n:IFREE-NDX': { t: 40, now: 15.8, nm: 'NASDAQ100', fnm: 'iFreeNEXT NASDAQ100', fund: true, alias: ['QQQM'] },
      'n:XLK': { t: 20, now: 30.3, nm: 'XLK' }, 'n:SMH': { t: 20, now: 15.8, nm: 'SMH' }, c: { t: 20, now: 36.9, nm: '個別株' },
      _zero: { now: 1.2, nm: ['GRID'] } };
    return ccfWholeShareBody(pass, () => 2.7, pxInfo, NO, 170000, K);
  });
  const ct = catHtml.html.replace(/<[^>]+>/g, '');
  const at = s => ct.indexOf(s);
  ok(/区分の比率（いちばん先に守る）/.test(ct) && at('📈 NASDAQ100（iFreeNEXT NASDAQ100・同じ指数の QQQM を含む）') >= 0
     && at('📈 NASDAQ100') < at('◈ XLK') && at('◈ XLK') < at('◈ SMH') && at('◈ SMH') < at('🏰 個別株')
     && /その他（目標0%で持ち続けている本：GRID）/.test(ct) && /今1\.2%・売らない・新規なし/.test(ct),
     '   注文書の先頭に区分の比率（目標・今・買った後・今月の円）を NASDAQ100 → XLK → SMH → 個別株 の順に出し、目標0%で持っている本は「その他」の1行');
  ok(/区分が目標を超えているので今月なし/.test(ct) && catHtml.fund === 170000 && catHtml.castle === 0 && catHtml.etf === 0
     && (catHtml.castle + catHtml.net + catHtml.rest) === 170000,
     '   区分が目標超過で買わない本は理由を名指し・個別株＋ETF＋投資信託＋残り＝入金額（' + [catHtml.castle, catHtml.etf, catHtml.fund, catHtml.rest].join(' / ') + '）');
  // 画面: 正本を 'cat' にした門で「区分の比率が最優先」と出る（台帳が空なので注文書は無いが、割り方の1行は出る）
  await load(ownCastle(withMode('cat')));
  sp = await pg.evaluate(() => { window.__ccfCat = { tot: 2440000, 'n:IFREE-NDX': { t: 40, now: 15.8, nm: 'NASDAQ100', fund: true },
      'n:XLK': { t: 20, now: 30.3, nm: 'XLK' }, 'n:SMH': { t: 20, now: 15.8, nm: 'SMH' }, c: { t: 20, now: 38.2, nm: '個別株' } };
    window.__ccfNameGap = { c: 9, n: 30 }; localStorage.setItem('pf:monthly_total', '170000'); return ccfSleeveSplit(); });
  ok(sp && sp.mode === 'cat' && sp.castle === 0 && sp.net === 170000 && sp.nCastle === Math.round(170000 * 9 / 39),
     "   ccfSleeveSplit も mode='cat' で同じ取り分（個別 ¥" + (sp && sp.castle) + '）・採らなかったほう（銘柄ごとの不足から 個別 ¥' + (sp && sp.nCastle) + '）を持つ');
  sp = await pg.evaluate(() => { window.__ccfCat = null; return ccfSleeveSplit(); });
  ok(sp && sp.mode === 'cat_fallback', "   材料が無ければ 'cat_fallback' と名乗って gap へ倒す（黙って別の割り方にしない）");

  // ⑬ 4区分（v9.9.201・2026-10-06 ユーザー明示指示「NASDAQ100 40% / XLK20% / SMH20% / 個別株20%」）
  //   ETF側の目標>0 の本はそれぞれ1区分——XLK が目標を超えていても、目標を下回る SMH には SMH の不足のぶん配る
  //   （旧 v9.9.199 は XLK と SMH を「ETF」の1区分にまとめていたので、XLK の超過が SMH の不足を打ち消して ¥0 だった）
  const q4 = await pg.evaluate(() => {
    const K = { tot: 2490000, 'n:IFREE-NDX': { t: 40, now: 15.6, nm: 'NASDAQ100', fnm: 'iFreeNEXT NASDAQ100', fund: true, alias: ['QQQM'] },
      'n:XLK': { t: 20, now: 30.4, nm: 'XLK' }, 'n:SMH': { t: 20, now: 16.0, nm: 'SMH' }, c: { t: 20, now: 38.0, nm: '個別株' }, _zero: { now: 0, nm: [] } };
    const B = ccfCatBudget(K, 170000);
    const B3 = ccfCatBudget({ tot: 2490000, c: { t: 20, now: 38.0 }, e: { t: 40, now: 46.4 }, f: { t: 40, now: 15.6, fund: true } }, 170000);
    const items = [
      { k: 'LRCX', g: 'c', tw: 2.9, pos: 0, jpy: 52000 },
      { k: 'SMH', g: 'n:SMH', tw: 20, pos: 16.0, jpy: 99500 }, { k: 'XLK', g: 'n:XLK', tw: 20, pos: 30.4, jpy: 40000 },
      { k: 'IFREE', g: 'n:IFREE-NDX', tw: 40, pos: 15.6, frac: true }, { k: 'QQQM', g: 'n:IFREE-NDX', tw: 0, pos: 15.6, jpy: 47000 },
      { k: 'GRID', g: 'n:GRID', tw: 0, pos: 0, jpy: 30000 }, { k: 'ODD', g: 'n:ODD', tw: 5, pos: 0, jpy: 10000 }];
    const P = ccfCatSharePlan(items, 170000, 2490000, K);
    // SMH の不足が育った月（取り分が1株の半分以上）→ 足りない分を投資信託の取り分から借りて1株
    const K2 = { tot: 2000000, 'n:IFREE-NDX': { t: 40, now: 30, nm: 'NASDAQ100', fund: true }, 'n:XLK': { t: 20, now: 28, nm: 'XLK' },
      'n:SMH': { t: 20, now: 12, nm: 'SMH' }, c: { t: 20, now: 30, nm: '個別株' } };
    const B2 = ccfCatBudget(K2, 170000);
    const P2 = ccfCatSharePlan([{ k: 'LRCX', g: 'c', tw: 2.9, pos: 0, jpy: 52000 }, { k: 'SMH', g: 'n:SMH', tw: 20, pos: 12, jpy: 99500 },
      { k: 'XLK', g: 'n:XLK', tw: 20, pos: 28, jpy: 40000 }, { k: 'IFREE', g: 'n:IFREE-NDX', tw: 40, pos: 30, frac: true }], 170000, 2000000, K2);
    // 理由の文（注文書の HTML）
    const NO = { tot: 2490000, rows: [{ t: 'IFREE-NDX', nm: 'iFreeNEXT', tw: 40, pos: 15.6, jpy: 5.75, fund: { navPer: 10000 }, alias: ['QQQM'], alPos: 15.6 },
      { t: 'XLK', tw: 20, pos: 30.4, jpy: 40000, label: '1株 ¥40,000' }, { t: 'SMH', tw: 20, pos: 16.0, jpy: 99500, label: '1株 ¥99,500' },
      { t: 'ODD', tw: 5, pos: 0, jpy: 10000, label: '1株 ¥10,000' }] };
    const H = ccfWholeShareBody([], () => 0, () => null, NO, 170000, K);
    return { B, B3, P, B2, P2, ht: H.html.replace(/<[^>]+>/g, ''), H: { fund: H.fund, etf: H.etf, castle: H.castle, rest: H.rest } };
  });
  const k4 = ['n:IFREE-NDX', 'n:XLK', 'n:SMH', 'c'], b4 = o => k4.map(k => (o[k] && o[k].b) || 0);
  ok(q4.B['n:XLK'].b === 0 && q4.B.c.b === 0 && q4.B['n:SMH'].b === 28068 && q4.B['n:IFREE-NDX'].b === 141932
     && b4(q4.B).reduce((a, v) => a + v, 0) === 170000 && q4.B3.e.b === 0,
     '⑬ 4区分: XLK 30.4%・個別株 38.0%（目標超過）は¥0、SMH（16.0%）と NASDAQ100（15.6%）へ不足の比で ¥28,068 ／ ¥141,932（旧の ETF 1区分なら SMH の取り分は ¥' + q4.B3.e.b + '）（' + b4(q4.B).join(' / ') + '）');
  const sh = q4.P.short.find(x => x.k === 'SMH');
  ok(!q4.P.buy.SMH && sh && sh.g === 'n:SMH' && sh.rem === 28068 && q4.P.frac.IFREE === 170000 && q4.P.rest === 0
     && q4.P.catfull.some(x => x.k === 'LRCX' && x.g === 'c') && !q4.P.buy.XLK && !q4.P.buy.QQQM
     && q4.P.nocat.some(x => x.k === 'ODD') && !q4.P.nocat.some(x => x.k === 'GRID'),
     '   SMH の取り分が1株の半分に届かない月は買わず、取り分は NASDAQ100 へ（全額 ¥' + q4.P.frac.IFREE + '）・個別株は区分ごと目標超過（catfull）・区分の無い本（目標>0）は nocat で名指し・目標0%の本は黙って外す');
  ok(q4.B2['n:SMH'].b === 71385 && q4.B2['n:IFREE-NDX'].b === 98615 && q4.P2.buy.SMH && q4.P2.buy.SMH.sh === 1
     && q4.P2.frac.IFREE === 70500 && q4.P2.rest === 0 && q4.P2.cat['n:SMH'].spent === 99500 && q4.P2.cat['n:IFREE-NDX'].spent === 70500,
     '   SMH の取り分（¥71,385）が1株の半分以上の月は、足りない ¥28,115 を NASDAQ100 の取り分から借りて1株・残り ¥70,500 は NASDAQ100（'
     + JSON.stringify(q4.P2.buy) + ' / frac ' + q4.P2.frac.IFREE + ' / rest ' + q4.P2.rest + '）');
  ok(/今月のSMHの取り分 ¥28,068 が1株 ¥99,500 の半分に届かない/.test(q4.ht) && /XLK：目標に届いているので今月なし|XLK・[^：]*：目標に届いているので今月なし|・XLK[^：]*：目標に届いているので今月なし/.test(q4.ht)
     && /⚠区分が読めない/.test(q4.ht) && q4.H.fund === 170000 && q4.H.etf === 0 && (q4.H.castle + q4.H.etf + q4.H.fund + q4.H.rest) === 170000,
     '   注文書の理由: SMH は「取り分 ¥28,068 が1株の半分に届かない」・XLK は「目標に届いている」・区分の無い本は ⚠ で名指し（投資信託 ¥' + q4.H.fund + '）');

  // ⑫ 実データ（state.json の保有＋全パック）で、注文書と ◈ ETF の節が同じことを言う（2026-10-05 実測で食い違っていた:
  //    注文書は QQQM を買わないのに、裏で走る旧の組み方（mkNb）が置いた「つみたて枠を超えた分」を節が読んで「QQQM 今月 買う」と出た）
  const ST = JSON.parse(fs.readFileSync(path.join(ROOT, 'state.json'), 'utf8'));
  for (const m of ['cat', 'name']) {
    OVER = withMode(m);
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    await pg.evaluate(st => { localStorage.clear(); for (const k in st.data) localStorage.setItem(k, st.data[k]);
      localStorage.setItem('ccf:stateSavedAt', st.savedAt); }, ST);
    await pg.reload(); await pg.waitForTimeout(1500);
    await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
    await pg.evaluate(() => { localStorage.setItem('pf:monthly_total', '170000'); showPage(5); }); await pg.waitForTimeout(3200);
    const r12 = await pg.evaluate(() => {
      const OB = window.__ccfOrderNet || null;
      const sec = [...document.querySelectorAll('#pg5 .led.planrow')].filter(e => e.querySelector('.bctl'))
        .map(e => ({ t: e.querySelector('.bctl').dataset.t, buy: /今月 買う/.test(e.innerText), none: /今月なし/.test(e.innerText) }))
        .filter(x => x.buy || x.none);
      const lines = [...document.querySelectorAll('#pg5 div')].filter(d => /区分の比率が最優先・1株単位/.test(d.innerText) && d.innerText.length < 400).map(d => d.innerText);
      const rows = [...document.querySelectorAll('#pg5 .catrow')].filter(e => e.dataset.cat !== 'zero' && e.dataset.cat !== 'outside')   // 目標0%の行・別枠（v9.9.223）の行は区分ではない
        .map(e => ({ g: e.dataset.cat, yen: +((e.innerText.match(/今月 ¥([\d,]+)/) || [0, '0'])[1].replace(/,/g, '')) }));
      const tot = [...document.querySelectorAll('#pg5 div')].map(d => d.innerText).find(x => /^合計 約¥/.test(x.trim()) && x.length < 200) || '';
      const CI = window.__ccfCat || {}, labs = {};
      ccfCatKeys(CI).forEach(g => { labs[g] = ccfCatLabel(CI, g, { plain: true }); });
      // 注文書の「金額で買う」の行（投資信託・暗号資産）の文——v9.9.207 で暗号資産の行が増えた
      const fr = [...document.querySelectorAll('#pg5 div.planrow')].map(e => e.innerText).filter(x => /金額で買う/.test(x));
      return { OB, sec, line: lines.length ? lines[lines.length - 1] : '', rows, tot, labs, fr };
    });
    if (m === 'cat') {
      const ord = r12.rows.map(x => x.g).join(','), ys = r12.rows.map(x => x.yen);
      // v9.9.206〜207: 区分の並びと名前は正本から（v9.9.206 でXLKの区分の名前が「その他 ETF・投資信託」、v9.9.207 で暗号資産の2区分が増えた）
      const TG = base.target, AL = new Set(Object.values(TG.ami_same_index || {}).flat().map(x => String(x).toUpperCase()));
      const want = (TG.ami_names || []).map(x => String(x).toUpperCase()).filter(k => !AL.has(k) && (+(TG.ami_weights || {})[k] || 0) > 0).map(k => 'n:' + k).concat(['c']);
      const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), names = r12.rows.map(x => r12.labs[x.g] || x.g);
      const lineY = names.map(nm => { const mm = r12.line.match(new RegExp('(?:^|／ )' + esc(nm) + ' ¥([\\d,]+)')); return mm ? +mm[1].replace(/,/g, '') : null; });
      const rest = +((r12.tot.match(/残り¥([\d,]+)/) || [0, '0'])[1].replace(/,/g, ''));
      ok(ord === want.join(',') && new RegExp('^' + names.map(nm => esc(nm) + ' ¥[\\d,]+').join(' ／ ')).test(r12.line.trim())
         && JSON.stringify(lineY) === JSON.stringify(ys) && ys.reduce((a, v) => a + v, 0) + rest >= 169900 && ys.reduce((a, v) => a + v, 0) <= 170000,
         "⑫ 割り方 'cat'（実データ）: 区分は " + names.join(' → ') + ' の' + names.length + 'つ（正本の並び）・上の1行と区分の比率の表が同じ円（' + ys.join(' / ') + (rest ? '・残り' + rest : '') + '）');
    }
    // ★暗号資産（v9.9.207）: 金額で買う行は「取引所で金額で買う（NISAの外）」——「残りの円は全部ここへ」は投資信託の行だけ
    {
      const LB = base.target.ami_labels || {}, OB0 = r12.OB || {};
      const cxs = Object.keys(OB0).filter(t => /-USD$/.test(t) && (+OB0[t] || 0) > 0);
      // ★2026-10-14: 投資信託の区分が2つ（iFreeNEXT・楽天・プラス・SOX）になり、2本ともお金を受ける月は「残りの円は投資信託へ（2本の取り分の比で分ける）」と書く
      const REST = /残りの円は(?:全部ここへ|投資信託へ)/;
      const cxBad = cxs.filter(t => { const tx = r12.fr.find(x => x.includes(LB[t] || t)); return !tx || !/取引所で金額で買う/.test(tx) || REST.test(tx); });
      const fundRest = r12.fr.filter(x => REST.test(x));
      const fundY = Object.keys(OB0).filter(t => (base.target.ami_funds || {})[t] && (+OB0[t] || 0) > 0);
      ok(!cxBad.length && fundRest.length >= (fundY.length ? 1 : 0) && fundRest.every(x => !cxs.some(t => x.includes(LB[t] || t))),
         `⑫ 割り方 '${m}'（実データ）: 暗号資産の行（${cxs.map(t => (LB[t] || t) + ' ¥' + OB0[t]).join('・') || 'なし'}）は「取引所で金額で買う」・「残りの円は全部ここへ／投資信託へ」は投資信託の行だけ（${fundRest.length}行）`
         + (cxBad.length ? ' ／ 食い違い ' + cxBad.join('・') : ''));
    }
    const bad = r12.OB ? r12.sec.filter(x => x.buy !== ((+r12.OB[x.t] || 0) > 0)) : [{ t: '注文書の円が無い' }];
    ok(r12.sec.length >= 3 && !bad.length,
       `⑫ 割り方 '${m}'（実データ・入金17万）: ◈ ETF の節の「今月 買う」が注文書の円と一致（` +
       r12.sec.map(x => x.t + (x.buy ? '◯' : '—') + '¥' + (r12.OB ? (+r12.OB[x.t] || 0) : '?')).join(' ') + (bad.length ? ' ／ 食い違い ' + bad.map(x => x.t).join('・') : '') + '）');
  }

  // ⑭ iDeCo（v9.9.202・2026-10-06 ユーザー明示指示「それで入れて」）: 自動引き落としの分は注文書で配らず、
  //    割り方 'cat' では NASDAQ100 の区分を先に買ったものとして数える（ccfCatBudget の pre）。期待値は式から作る（数字を写さない）
  const q14 = await pg.evaluate(() => {
    const TOT = 2490000, P = 40000, T = 140000;
    const K = { tot: TOT, 'n:IFREE-NDX': { t: 40, now: 15.6, nm: 'NASDAQ100', fund: true }, 'n:XLK': { t: 20, now: 30.4, nm: 'XLK' },
      'n:SMH': { t: 20, now: 16.0, nm: 'SMH' }, c: { t: 20, now: 38.0, nm: '個別株' } };
    const Bp = ccfCatBudget(Object.assign({}, K, { pre: { g: 'n:IFREE-NDX', jpy: P } }), T);
    const B0 = ccfCatBudget(K, T), Ball = ccfCatBudget(K, T + P);      // iDeCo なしで 入金だけ／入金＋iDeCo の全体
    const Bx = ccfCatBudget(Object.assign({}, K, { pre: { g: 'n:NOPE', jpy: P } }), T);
    // iDeCo だけで NASDAQ100 の取り分を超える月（NASDAQ100 が目標超過）: NASDAQ100 は iDeCo だけ・入金は残りの区分で
    const KB = { tot: 2000000, 'n:IFREE-NDX': { t: 40, now: 45, fund: true }, 'n:XLK': { t: 20, now: 25 }, 'n:SMH': { t: 20, now: 10 }, c: { t: 20, now: 20 } };
    const Bb = ccfCatBudget(Object.assign({}, KB, { pre: { g: 'n:IFREE-NDX', jpy: P } }), T);
    const items = [{ k: 'LRCX', g: 'c', tw: 2.9, pos: 0, jpy: 52000 }, { k: 'SMH', g: 'n:SMH', tw: 20, pos: 16.0, jpy: 99500 },
      { k: 'XLK', g: 'n:XLK', tw: 20, pos: 30.4, jpy: 40000 }, { k: 'IFREE', g: 'n:IFREE-NDX', tw: 40, pos: 15.6, frac: true }];
    const Pp = ccfCatSharePlan(items, T, TOT, Object.assign({}, K, { pre: { g: 'n:IFREE-NDX', jpy: P } }));
    // 設定の読み方と、注文書が配る額
    const t0 = { ami_funds: { 'RPLUS-NDX': { name: 'x' } }, ideco: { members: [{ who: 'A', jpy: 20000 }, { who: 'B', jpy: 20000 }, { who: 'C', jpy: 0 }], fund: 'RPLUS-NDX', bucket: 'IFREE-NDX', start: '2000-01' } };
    const cPast = ccfIdecoCfg(t0), cFut = ccfIdecoCfg(Object.assign({}, t0, { ideco: Object.assign({}, t0.ideco, { start: '2999-12' }) })),
          cBad = ccfIdecoCfg(Object.assign({}, t0, { ideco: Object.assign({}, t0.ideco, { start: '2027/01' }) }));
    const keep = window.__ccfIdeco, keepS = window.__ccfAutoSep; window.__ccfAutoSep = false; localStorage.setItem('pf:monthly_total', '180000');
    window.__ccfIdeco = cPast; const oa1 = ccfOrderAmt(), ia1 = ccfIdecoAmt();
    window.__ccfIdeco = cFut; const oa2 = ccfOrderAmt(), ia2 = ccfIdecoAmt();
    window.__ccfAutoSep = true; const oaS = ccfOrderAmt(); window.__ccfIdeco = cPast; const oaS1 = ccfOrderAmt();
    window.__ccfIdeco = keep; window.__ccfAutoSep = keepS;
    return { TOT, P, T, Bp, B0, Ball, Bx, Bb, Pp, cPast, cFut, cBad, oa1, ia1, oa2, ia2, oaS, oaS1 };
  });
  const keys14 = ['n:IFREE-NDX', 'n:XLK', 'n:SMH', 'c'];
  const baseP = q14.TOT + q14.P + q14.T;
  const sumB = o => keys14.reduce((a, k) => a + o[k].b, 0);
  // 「入金＋iDeCo」の全体を区分の不足で割った取り分と同じ（NASDAQ100 だけ iDeCo の分を引く）＝iDeCo があっても無くても区分ごとの新しいお金は同じ
  const sameAsAll = keys14.every(k => q14.Bp[k].b === q14.Ball[k].b - (k === 'n:IFREE-NDX' ? q14.P : 0));
  ok(sameAsAll && sumB(q14.Bp) === q14.T && q14.Bp['n:IFREE-NDX'].pre === q14.P,
     '⑭ iDeCo: 「入金＋iDeCo」の全体を区分の不足で割り、NASDAQ100 の取り分から iDeCo を引く（SMH ¥' + q14.Bp['n:SMH'].b + '＝iDeCo なしで18万を割ったとき ¥' + q14.Ball['n:SMH'].b
     + '・NASDAQ100 ¥' + q14.Bp['n:IFREE-NDX'].b + '＋iDeCo ¥' + q14.P.toLocaleString() + '）');
  const bb = q14.Bb, rest = ['n:XLK', 'n:SMH', 'c'];
  ok(bb['n:IFREE-NDX'].b === 0 && rest.reduce((a, k) => a + bb[k].b, 0) === q14.T && bb['n:SMH'].b > 0 && bb['n:XLK'].b === 0,
     '   iDeCo だけで NASDAQ100 の取り分を超える月（目標超過）: NASDAQ100 は iDeCo だけ・入金 ¥' + q14.T.toLocaleString() + ' は残りの区分へ（SMH ¥' + bb['n:SMH'].b + '・個別株 ¥' + bb.c.b + '）');
  ok(keys14.every(k => q14.Bx[k].b === q14.B0[k].b && q14.Bx[k].pre === 0), '   iDeCo の区分が目標に無ければ数えない（取り分は iDeCo なしで入金だけを割ったのと同じ）');
  const ndx = q14.Pp.cat['n:IFREE-NDX'], expAfter = (ndx.now * q14.TOT / 100 + q14.P + ndx.spent) / baseP * 100;
  ok(q14.Pp.pre === q14.P && ndx.pre === q14.P && Math.abs(ndx.after - expAfter) < 1e-9 && (q14.Pp.frac.IFREE + (q14.Pp.buy.SMH ? q14.Pp.buy.SMH.cost : 0) + q14.Pp.rest) === q14.T,
     '   注文書の計画は iDeCo を配らない（配るのは ¥' + q14.T.toLocaleString() + '）・NASDAQ100 の「買った後」は iDeCo を含む（' + ndx.after.toFixed(2) + '%）');
  ok(q14.cPast && q14.cPast.active && q14.cPast.jpy === 40000 && q14.cPast.members.length === 2 && q14.cFut && !q14.cFut.active && q14.cBad && !q14.cBad.active,
     '   設定: 開始月を過ぎたら有効（掛金0の名義は外す・合計 ¥' + (q14.cPast && q14.cPast.jpy) + '）・開始月の前／形の違う開始月は無効');
  ok(q14.oa1 === 140000 && q14.ia1 === 40000 && q14.oa2 === 180000 && q14.ia2 === 0,
     '   注文書が配る額: 有効なら 18万−4万＝¥' + q14.oa1.toLocaleString() + '・開始月の前は ¥' + q14.oa2.toLocaleString());
  ok(q14.oaS === 180000 && q14.oaS1 === 180000,
     '   ㉕ 自動の積立を入金額とは別にする設定（auto_separate_deposit）: iDeCo が有効でも注文書が配るのは入金額そのまま ¥' + q14.oaS1.toLocaleString());
  // 実データ（state.json＋全パック）: 開始月を過ぎた設定なら注文書は入金額−iDeCo を配り iDeCo の行を出す／開始月の前なら全額
  const withIdeco = (st) => { const o = withMode('cat'); if (o.target.ideco) o.target.ideco.start = st; return o; };
  if (!base.target || !base.target.ideco) ok(true, '   ⑭ 実データ: portfolio.json に target.ideco が無い（飛ばす）');
  else for (const [st, act] of [['2000-01', true], ['2999-12', false]]) {
    OVER = withIdeco(st);
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
      localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
    await pg.reload(); await pg.waitForTimeout(1500);
    await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
    await pg.evaluate(() => { localStorage.setItem('pf:monthly_total', '180000'); showPage(5); }); await pg.waitForTimeout(3200);
    const r14 = await pg.evaluate(() => {
      const box = [...document.querySelectorAll('#pg5 div')].find(d => /📋 今月の注文書/.test(d.innerText) && /合計 約/.test(d.innerText) && d.innerText.length < 8000);
      const t = box ? box.innerText : '', m = t.match(/合計 約¥([\d,]+)/), rr = t.match(/残り¥([\d,]+)/);
      return { row: /🏦 iDeCo（自動引き落とし・注文書では買わない）/.test(t), pre: !!(window.__ccfCat && window.__ccfCat.pre),
        tot: m ? +m[1].replace(/,/g, '') : null, rest: rr ? +rr[1].replace(/,/g, '') : 0, ia: ccfIdecoAmt() };
    });
    const IA = act ? (base.target.ideco.members || []).reduce((a, x) => a + (+x.jpy || 0), 0) : 0;
    ok(r14.row === act && r14.pre === act && r14.ia === IA && r14.tot != null && r14.tot + r14.rest <= 180000 - IA && r14.tot + r14.rest >= 180000 - IA - 300,
       '⑭ 実データ・開始月 ' + st + (act ? '（有効）' : '（前）') + ': iDeCo の行 ' + (r14.row ? 'あり' : 'なし') + '・注文書の合計 ¥' + (r14.tot || 0).toLocaleString()
       + (r14.rest ? '＋残り ¥' + r14.rest.toLocaleString() : '') + '（入金18万−iDeCo ¥' + IA.toLocaleString() + '）');
  }

  // ⑮ こどもNISA（v9.9.203・2026-10-08 ユーザー明示指示「来年1月から ideco月3万 子供NISA月3万 NISA月14万で積立 これでやって」）:
  //    子どもの口座の自動の積立は注文書で配らない（入金額 − iDeCo − こどもNISA）。
  //    同日「比率に数えて」: bucket があれば iDeCo と同じく区分の比率に数える（pre は区分ごとに iDeCo と合計）。bucket が空なら比率の外。
  //    NISA の月の計画（target.nisa.monthly_jpy）より注文書で配る額が少ない月は知らせる。期待値は正本の設定から作る（数字を写さない）
  //    ★v9.9.211（2026-10-10「やって」＝iDeCo は住宅ローン控除が終わるまで待つ）: 計画は入金額で持つ（monthly_total_jpy）——NISA の額は
  //    入金額の計画 − その月に始まっている自動の積立。自動の積立の開始月がずれても計画を直さなくてよい（開始月のずれの項を足した）
  const q15 = await pg.evaluate(() => {
    const t0 = { ami_funds: {}, ideco: { members: [{ who: 'A', jpy: 15000 }, { who: 'B', jpy: 15000 }], fund: 'X', bucket: 'IFREE-NDX', start: '2000-01' },
      kodomo_nisa: { members: [{ who: '子ども', jpy: 30000 }, { who: 'Z', jpy: 0 }], fund: '', bucket: 'ifree-ndx', start: '2000-01' } };
    // 自動の積立が2つ（ccfCatBudget の pre は配列も受ける）: 同じ区分なら合計と同じ・別の区分でも合計は入金・区分の取り分を超えたら その区分は自動の積立だけ
    const TOT = 2490000, T = 140000, A = 30000, B2 = 30000;
    const K = { tot: TOT, 'n:IFREE-NDX': { t: 50, now: 15.6, fund: true }, 'n:XLK': { t: 15, now: 30.4 }, 'n:SMH': { t: 20, now: 5.0 }, c: { t: 15, now: 38.0 } };
    const one = ccfCatBudget(Object.assign({}, K, { pre: { g: 'n:IFREE-NDX', jpy: A + B2 } }), T);
    const two = ccfCatBudget(Object.assign({}, K, { pre: [{ g: 'n:IFREE-NDX', jpy: A, parts: [{ lbl: 'iDeCo', jpy: A }] }, { g: 'n:IFREE-NDX', jpy: B2, parts: [{ lbl: 'こどもNISA', jpy: B2 }] }] }), T);
    const twoP = ccfCatSharePlan([{ k: 'IFREE', g: 'n:IFREE-NDX', tw: 50, pos: 15.6, frac: true }], T, TOT,
      Object.assign({}, K, { pre: { g: 'n:IFREE-NDX', jpy: A + B2, parts: [{ lbl: 'iDeCo', jpy: A }, { lbl: 'こどもNISA', jpy: B2 }] } }));
    const diff = ccfCatBudget(Object.assign({}, K, { pre: [{ g: 'n:IFREE-NDX', jpy: A }, { g: 'n:SMH', jpy: B2 }] }), T);
    const allNP = ccfCatBudget(K, T + A + B2);                       // 自動の積立なしで「入金＋自動の積立」の全体を割ったとき
    const KB = { tot: 2000000, 'n:IFREE-NDX': { t: 50, now: 55, fund: true }, 'n:XLK': { t: 15, now: 15 }, 'n:SMH': { t: 20, now: 10 }, c: { t: 15, now: 20 } };
    const over = ccfCatBudget(Object.assign({}, KB, { pre: [{ g: 'n:IFREE-NDX', jpy: A }, { g: 'n:SMH', jpy: B2 }] }), T);
    const miss = ccfCatBudget(Object.assign({}, K, { pre: [{ g: 'n:IFREE-NDX', jpy: A }, { g: 'n:NOPE', jpy: B2 }] }), T);
    const solo = ccfCatBudget(Object.assign({}, K, { pre: { g: 'n:IFREE-NDX', jpy: A } }), T);
    const budget = { one, two, twoP: twoP.cat['n:IFREE-NDX'], diff, allNP, over, miss, solo, T, A, B2,
      partsOld: ccfPreParts({ pre: A }), partsNone: ccfPreParts({ pre: 0 }) };
    const kPast = ccfKodomoCfg(t0), kFut = ccfKodomoCfg(Object.assign({}, t0, { kodomo_nisa: Object.assign({}, t0.kodomo_nisa, { start: '2999-12' }) })),
          kBad = ccfKodomoCfg(Object.assign({}, t0, { kodomo_nisa: Object.assign({}, t0.kodomo_nisa, { start: '2027/01' }) })), kNone = ccfKodomoCfg({});
    const keepI = window.__ccfIdeco, keepK = window.__ccfKodomo, keepN = window.__ccfNisa, keepS = window.__ccfAutoSep; window.__ccfAutoSep = false;
    localStorage.setItem('pf:monthly_total', '200000');
    window.__ccfIdeco = ccfIdecoCfg(t0); window.__ccfKodomo = kPast;
    const both = { oa: ccfOrderAmt(), auto: ccfAutoAmt(), ka: ccfKodomoAmt(), ia: ccfIdecoAmt() };
    window.__ccfKodomo = kFut; const kfut = { oa: ccfOrderAmt(), ka: ccfKodomoAmt() };
    window.__ccfNisa = { monthly_jpy: 140000, monthly_from: '2000-01' }; const npOn = ccfNisaPlan();
    window.__ccfNisa = { monthly_jpy: 140000, monthly_from: '2999-12' }; const npOff = ccfNisaPlan();
    window.__ccfNisa = { holders: ['A'] }; const npNone = ccfNisaPlan();
    // ★v9.9.211: 入金額の計画（monthly_total_jpy＝自動の積立を含む）。NISA の額はその月に始まっている自動の積立を引いた残り
    window.__ccfIdeco = ccfIdecoCfg(t0); window.__ccfKodomo = kPast;
    window.__ccfNisa = { monthly_total_jpy: 200000, monthly_jpy: 999, monthly_from: '2000-01' }; const ntOn = ccfNisaPlan();
    window.__ccfIdeco = ccfIdecoCfg(Object.assign({}, t0, { ideco: Object.assign({}, t0.ideco, { start: '2999-12' }) })); const ntK = ccfNisaPlan();
    window.__ccfNisa = { monthly_total_jpy: 200000, monthly_from: '2999-12' }; const ntOff = ccfNisaPlan();
    const itsS = [{ X: { start: '2029-01', jpy: 30000 }, lbl: 'iDeCo' }, { X: { start: '2027-01', jpy: 30000 }, lbl: 'こどもNISA' }];
    const atT = ['2026-12', '2027-01', '2029-01'].map(m => ccfNisaPlanAt({ mode: 'total', total: 200000 }, itsS, m));
    const atN = ccfNisaPlanAt({ mode: 'nisa', jpy: 140000 }, itsS, '2029-01');
    window.__ccfIdeco = keepI; window.__ccfKodomo = keepK; window.__ccfNisa = keepN;
    return { kPast, kFut, kBad, kNone, both, kfut, npOn, npOff, npNone, budget, ntOn, ntK, ntOff, atT, atN };
  });
  ok(q15.kPast && q15.kPast.active && q15.kPast.jpy === 30000 && q15.kPast.members.length === 1 && q15.kFut && !q15.kFut.active && q15.kBad && !q15.kBad.active && q15.kNone === null,
     '⑮ こどもNISA の設定: 開始月を過ぎたら有効（0円の名義は外す・合計 ¥' + (q15.kPast && q15.kPast.jpy) + '）・開始月の前／形の違う開始月は無効・設定が無ければ null');
  ok(q15.both.oa === 140000 && q15.both.auto === 60000 && q15.both.ka === 30000 && q15.both.ia === 30000 && q15.kfut.oa === 170000 && q15.kfut.ka === 0,
     '   注文書が配る額: 20万 − iDeCo 3万 − こどもNISA 3万 ＝ ¥' + q15.both.oa.toLocaleString() + '・こどもNISA が開始月の前なら ¥' + q15.kfut.oa.toLocaleString());
  ok(q15.npOn && q15.npOn.active && q15.npOn.jpy === 140000 && q15.npOff && !q15.npOff.active && q15.npNone === null,
     '   NISA の月の計画: monthly_from を過ぎたら有効・前は無効・monthly_jpy が無ければ null');
  ok(q15.ntOn && q15.ntOn.mode === 'total' && q15.ntOn.total === 200000 && q15.ntOn.jpy === 140000 && q15.ntOn.active
     && q15.ntK && q15.ntK.jpy === 170000 && q15.ntOff && q15.ntOff.mode === 'total' && !q15.ntOff.active,
     '   入金額の計画（v9.9.211・monthly_total_jpy）: NISA の額＝入金額の計画 − その月に始まっている自動の積立（両方 ¥' + (q15.ntOn && q15.ntOn.jpy || 0).toLocaleString()
     + '・こどもNISA だけ ¥' + (q15.ntK && q15.ntK.jpy || 0).toLocaleString() + '）・monthly_jpy より先に読む・monthly_from の前は無効');
  ok(q15.atT.map(p => p.dep + ':' + p.nisa + ':' + p.au.length).join(',') === '200000:200000:0,200000:170000:1,200000:140000:2'
     && q15.atN.dep === 200000 && q15.atN.nisa === 140000 && q15.atN.au.length === 2,
     '   月ごとの内訳（ccfNisaPlanAt）: 2026-12 NISA ¥200,000・2027-01 ¥170,000＋こどもNISA・2029-01 ¥140,000＋iDeCo＋こどもNISA（入金はどれも ¥200,000）／旧の形は NISA の額に自動の積立を足す');
  {
    const B = q15.budget, ks = ['n:IFREE-NDX', 'n:XLK', 'n:SMH', 'c'], sum = o => ks.reduce((a, k) => a + o[k].b, 0);
    ok(q15.kPast.bucket === 'IFREE-NDX', '   設定: bucket を読む（大文字にそろえる・' + q15.kPast.bucket + '）');
    ok(ks.every(k => B.one[k].b === B.two[k].b && B.one[k].need === B.two[k].need) && B.two['n:IFREE-NDX'].pre === B.A + B.B2
       && B.two['n:IFREE-NDX'].preParts.map(p => p.lbl).join('+') === 'iDeCo+こどもNISA' && B.one['n:IFREE-NDX'].preParts.map(p => p.lbl).join('+') === 'iDeCo',
       '   pre が2つ（同じ NASDAQ100）: 取り分は合計1つ（¥' + (B.A + B.B2).toLocaleString() + '）と同じ（NASDAQ100 ¥' + B.two['n:IFREE-NDX'].b.toLocaleString() + '）・内訳 '
       + B.two['n:IFREE-NDX'].preParts.map(p => p.lbl + ' ¥' + p.jpy).join('＋') + '・内訳の無い形は iDeCo とみなす');
    ok(B.twoP.pre === B.A + B.B2 && B.twoP.preParts.length === 2, '   注文書の計画（ccfCatSharePlan）も内訳を持つ（区分の比率の表が「＋iDeCo ＋こどもNISA」と出す材料）');
    const PREd = { 'n:IFREE-NDX': B.A, 'n:SMH': B.B2 };
    ok(sum(B.diff) === B.T && ks.every(k => B.diff[k].b === B.allNP[k].b - (PREd[k] || 0)) && B.diff['n:SMH'].pre === B.B2,
       '   pre が別の区分（NASDAQ100 と SMH）: 「入金＋自動の積立」の全体を割り、それぞれの区分から引く（合計 ¥' + sum(B.diff).toLocaleString() + '＝入金・SMH ¥' + B.diff['n:SMH'].b.toLocaleString() + '）');
    ok(B.over['n:IFREE-NDX'].b === 0 && sum(B.over) === B.T && B.over['n:SMH'].b > 0 && B.over['n:IFREE-NDX'].pre === B.A && B.over['n:SMH'].pre === B.B2 && ks.every(k => B.over[k].b >= 0),
       '   NASDAQ100 が目標超過: NASDAQ100 は自動の積立だけ・入金 ¥' + B.T.toLocaleString() + ' は残りの区分へ（SMH は自分の自動の積立を引いて ¥' + B.over['n:SMH'].b.toLocaleString() + '）');
    ok(ks.every(k => B.miss[k].b === B.solo[k].b) && B.miss['n:IFREE-NDX'].pre === B.A,
       '   区分に無い pre（n:NOPE）は数えない（取り分は NASDAQ100 の分だけを数えたときと同じ）');
    ok(B.partsOld.length === 1 && B.partsOld[0].lbl === 'iDeCo' && B.partsNone.length === 0, '   表示の内訳: 古い形（pre の額だけ）は iDeCo・0円なら出さない');
  }
  // 実データ（state.json＋全パック・割り方 'cat'）: 開始月を過ぎた設定にして、注文書と区分の比率と入金額の案内を読む
  const KO = base.target && base.target.kodomo_nisa, NPN = base.target && base.target.nisa;
  // 2026-12-04〜「注文書はQQQMで出して」: NASDAQ100 の区分の鍵は正本の bucket から（旧は IFREE-NDX 固定）
  const NDXK = 'n:' + String((KO && KO.bucket) || ((base.target || {}).ideco || {}).bucket || 'IFREE-NDX').toUpperCase();
  if (!KO || !(base.target.ideco)) ok(true, '   ⑮ 実データ: portfolio.json に target.kodomo_nisa か target.ideco が無い（飛ばす）');
  else {
    const IA = (base.target.ideco.members || []).reduce((a, x) => a + (+x.jpy || 0), 0), KA = (KO.members || []).reduce((a, x) => a + (+x.jpy || 0), 0);
    // 入金額の計画: v9.9.211 からは monthly_total_jpy（自動の積立を含む）。旧の形は monthly_jpy（NISA の額）＋自動の積立
    const NPT = NPN && +NPN.monthly_total_jpy > 0 ? +NPN.monthly_total_jpy : 0, NPJ = NPN && +NPN.monthly_jpy > 0 ? +NPN.monthly_jpy : 0;
    const PLAN = NPT || (NPJ ? NPJ + IA + KA : 0);   // iDeCo とこどもNISA が両方始まった月の入金額の計画
    const readBox = async (amt) => {
      await pg.evaluate(a => { localStorage.setItem('pf:monthly_total', String(a)); showPage(5); }, amt); await pg.waitForTimeout(3200);
      return pg.evaluate((K) => {
        const box = [...document.querySelectorAll('#pg5 div')].find(d => /📋 今月の注文書/.test(d.innerText) && /合計 約/.test(d.innerText) && d.innerText.length < 8000);
        const t = box ? box.innerText : '', m = t.match(/合計 約¥([\d,]+)/), rr = t.match(/残り¥([\d,]+)/);
        const note = [...document.querySelectorAll('#pg5 .auto-note')].map(e => e.innerText).join(' ／ ');
        const C = window.__ccfCat || null, pl = C ? ccfPreList(C.pre) : [];
        const line = [...document.querySelectorAll('#pg5 div')].filter(d => /区分の比率が最優先・1株単位/.test(d.innerText) && d.innerText.length < 600).map(d => d.innerText).pop() || '';
        return { kd: /🧒 こどもNISA（子どもの口座の自動の積立・注文書では買わない）/.test(t), id: /🏦 iDeCo（自動引き落とし・注文書では買わない）/.test(t),
          tot: m ? +m[1].replace(/,/g, '') : null, rest: rr ? +rr[1].replace(/,/g, '') : 0, pre: pl.reduce((a, x) => a + (+x.jpy), 0), preN: pl.length,
          kdTxt: ((document.querySelector('#pg5 .kodomo-row') || {}).innerText || ''), ndxRow: ((document.querySelector('#pg5 .catrow[data-cat="' + K + '"]') || {}).innerText || ''),
          line, foot: (t.match(/＋ こどもNISA[^\n]*/) || [''])[0],
          ndxNow: (C && C[K]) ? +C[K].now : null, tot0: C ? +C.tot : null,
          note, warn: !!document.querySelector('#pg5 .plan-warn'), next: (document.querySelector('#pg5 .plan-next') || {}).innerText || '' };
      }, NDXK);
    };
    const loadReal = async (over) => {
      OVER = over;
      await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
      await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
        localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
      await pg.reload(); await pg.waitForTimeout(1500);
      await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
    };
    const act = (() => { const o = withMode('cat'); o.target.ideco.start = '2000-01'; o.target.kodomo_nisa.start = '2000-01';
      if (o.target.nisa) o.target.nisa.monthly_from = '2000-01'; return o; })();
    await loadReal(act);
    const T1 = PLAN || 200000, r1 = await readBox(T1);
    const want1 = T1 - IA - KA;
    // ★2026-10-08「比率に数えて」: 正本に bucket があれば iDeCo とこどもNISA の両方を区分に数える（同じ NASDAQ100 なら pre は1つに合計）
    const KIN = KO.bucket ? KA : 0, yen = v => '¥' + (+v).toLocaleString('ja-JP');
    ok(r1.kd && r1.id && r1.pre === IA + KIN && r1.tot != null && r1.tot + r1.rest <= want1 && r1.tot + r1.rest >= want1 - 300
       && r1.note.includes('注文書で配るのは ¥' + want1.toLocaleString()) && !r1.warn,
       '⑮ 実データ・有効: 入金 ¥' + T1.toLocaleString() + ' → 注文書の合計 ¥' + (r1.tot || 0).toLocaleString() + (r1.rest ? '＋残り ¥' + r1.rest.toLocaleString() : '')
       + '（入金 − iDeCo ¥' + IA.toLocaleString() + ' − こどもNISA ¥' + KA.toLocaleString() + '）・iDeCo とこどもNISA の行あり・区分に数えた分 ¥' + r1.pre.toLocaleString()
       + '（' + (KIN ? 'iDeCo＋こどもNISA' : 'iDeCo だけ') + '）・計画の警告なし');
    if (KIN) {
      ok(r1.preN === 1 && /(NASDAQ100|QQQM) の区分に数える/.test(r1.kdTxt) && /✓ 保有へ/.test(r1.kdTxt)
         && r1.ndxRow.includes('＋iDeCo ' + yen(IA)) && r1.ndxRow.includes('＋こどもNISA ' + yen(KA))
         && r1.line.includes('＋iDeCo ' + yen(IA)) && r1.line.includes('＋こどもNISA ' + yen(KA)) && !/比率の外/.test(r1.line) && /(NASDAQ100|QQQM)/.test(r1.foot),
         '   こどもNISA の行「…NASDAQ100 の区分に数える・✓ 保有へ」・区分の比率の表と上の1行が「＋iDeCo ' + yen(IA) + '＋こどもNISA ' + yen(KA) + '」（' + r1.ndxRow.replace(/\s+/g, ' ').slice(0, 90) + '）');
      // 「✓ 保有へ」: 口座 こどもNISA のロットを🏦保有へ（名義は members の who）。記録した後は NASDAQ100 の区分の「今」が増え、行が「記録済み」になる
      const cl = await pg.evaluate(async (K) => {
        const btn = [...document.querySelectorAll('#pg5 .kodomo-row button')].find(b => /保有へ/.test(b.textContent));
        if (!btn) return { err: 'ボタンが無い' };
        const K0 = window.__ccfKodomo, upx = K0 ? +K0.upx : 0, fund = K0 ? K0.fund : '';
        btn.click(); await new Promise(r => setTimeout(r, 4500));
        const P = JSON.parse(localStorage.getItem('pf:portfolio') || '{}'), row = (P.positions || []).find(x => String(x.t || '').toUpperCase() === fund);
        const ym = ccfTradeToday().slice(0, 7), lots = ((row && row.bdLots) || []).filter(l => l.acct === 'こどもNISA' && String(l.bd || '').slice(0, 7) === ym);
        const C = window.__ccfCat || null;
        return { upx, fund, lots, kdTxt: ((document.querySelector('#pg5 .kodomo-row') || {}).innerText || ''),
          ndxNow: (C && C[K]) ? +C[K].now : null, tot: C ? +C.tot : null };
      }, NDXK);
      const lot = (cl.lots || [])[0], sh = cl.upx > 0 ? Math.floor(KA / cl.upx) : 0;
      const dHeld = (cl.ndxNow != null && r1.ndxNow != null) ? cl.ndxNow * cl.tot / 100 - r1.ndxNow * r1.tot0 / 100 : NaN, vLot = sh * cl.upx;
      ok(!cl.err && cl.lots.length === (KO.members || []).filter(x => +x.jpy > 0).length && !!lot && lot.who === (KO.members[0] || {}).who && lot.jpy === KA && lot.sh === sh
         && /記録済み/.test(cl.kdTxt) && Math.abs(dHeld - vLot) < 2,
         '   「✓ 保有へ」: ' + (cl.err || ('口座 こどもNISA のロット ' + (lot ? lot.who + '・' + yen(lot.jpy) + '・' + lot.sh + '口' : 'なし') + '・NASDAQ100 の区分の保有 +' + yen(Math.round(dHeld))
         + '（ロットの評価 ' + yen(Math.round(vLot)) + '）・行が「記録済み」')));
    }
    if (PLAN) {
      const T2 = PLAN - 30000, r2 = await readBox(T2);
      ok(r2.warn && r2.note.includes('計画どおりなら入金額は ¥' + PLAN.toLocaleString()),
         '   入金 ¥' + T2.toLocaleString() + '（計画より3万少ない）→ 「計画どおりなら入金額は ¥' + PLAN.toLocaleString() + '」と知らせる');
    }
    // ★v9.9.211: 自動の積立の開始月がずれる（こどもNISA は始まり、iDeCo はまだ）——注文書は 入金 − こどもNISA を配り、iDeCo の案内は
    //   「始まるまではその分も注文書で配る」と、iDeCo が始まる月からの入金額の内訳を出す。入金額の計画どおりなら警告なし・少なければ知らせる
    if (NPT) {
      const stg = withMode('cat'); stg.target.ideco.start = '2999-12'; stg.target.kodomo_nisa.start = '2000-01'; stg.target.nisa.monthly_from = '2000-01';
      await loadReal(stg);
      const r5 = await readBox(NPT), w5 = NPT - KA, nx5 = '2999-12 からの入金額 ' + yen(NPT) + '＝NISA ' + yen(NPT - IA - KA) + '（注文書）＋iDeCo ' + yen(IA) + '＋こどもNISA ' + yen(KA);
      ok(r5.kd && !r5.id && r5.tot != null && r5.tot + r5.rest <= w5 && r5.tot + r5.rest >= w5 - 300 && !r5.warn
         && r5.note.includes('は 2999-12 から（始まるまではその分も注文書で配る）') && !r5.note.includes('入金額を全部注文書で配る') && r5.next.includes(nx5),
         '⑮ 開始月がずれる（こどもNISA は有効・iDeCo は 2999-12 から）: 入金 ' + yen(NPT) + ' → 注文書の合計 ' + yen(r5.tot || 0) + (r5.rest ? '＋残り ' + yen(r5.rest) : '')
         + '（入金 − こどもNISA）・警告なし・案内「' + (r5.next || '').slice(0, 70) + '…」');
      const r6 = await readBox(NPT - 30000);
      ok(r6.warn && r6.note.includes('計画（NISA 月' + yen(NPT - KA) + '）より少ない') && r6.note.includes('計画どおりなら入金額は ' + yen(NPT)),
         '   入金 ' + yen(NPT - 30000) + ' → 「計画（NISA 月' + yen(NPT - KA) + '）より少ない——計画どおりなら入金額は ' + yen(NPT) + '」');
    }
    // bucket を空にすると比率の外（旧 v9.9.203 の扱い）: pre は iDeCo だけ・行は「家族の区分の比率には数えない」・上の1行は「（自動・比率の外）」
    if (KO.bucket) {
      const outC = JSON.parse(JSON.stringify(act)); delete outC.target.kodomo_nisa.bucket;
      await loadReal(outC);
      const r4 = await readBox(T1);
      ok(r4.pre === IA && /家族の区分の比率には数えない/.test(r4.kdTxt) && !/保有へ/.test(r4.kdTxt) && /こどもNISA ¥[\d,]+（自動・比率の外）/.test(r4.line)
         && !r4.ndxRow.includes('こどもNISA') && r4.tot + r4.rest <= want1 && r4.tot + r4.rest >= want1 - 300,
         '   bucket を消すと比率の外: 区分に数えるのは iDeCo ¥' + r4.pre.toLocaleString() + ' だけ・行「家族の区分の比率には数えない」・注文書の合計は同じ（¥' + (r4.tot || 0).toLocaleString() + '）');
    }
    // 開始月の前（正本の start のまま）: 行は出さず、案内に「いつから・その月からの入金額」を出す
    const pre = withMode('cat'); pre.target.ideco.start = '2999-12'; pre.target.kodomo_nisa.start = '2999-12'; if (pre.target.nisa) pre.target.nisa.monthly_from = '2999-12';
    await loadReal(pre);
    const r3 = await readBox(170000);
    ok(!r3.kd && !r3.id && r3.pre === 0 && /こどもNISA（[^）]*）は 2999-12 から/.test(r3.note) && (!PLAN || r3.next.includes('2999-12 からの入金額 ¥' + PLAN.toLocaleString())),
       '   開始月の前: 行なし・入金額を全部配る・案内「' + (r3.next || r3.note).slice(0, 80) + '」');
  }

  // ⑯⑰⑲ の実データで見る本（頭注の★）: ITA が目標>0 なら ITA・0%なら正本の目標>0 の ETF を ami_names の順で
  const OTHER_BOOK = (() => {
    const t = base.target || {}, w = t.ami_weights || {}, fund = t.ami_funds || {};
    if (+w.ITA > 0) return 'ITA';
    return (t.ami_names || []).find(n => +w[n] > 0 && n !== 'SMH' && n !== 'XLK' && n !== 'QQQM' && !Object.keys(t.ami_same_index || {}).includes(n) && !fund[n] && !/-USD$/.test(n))  // XLK は⑰⑲で別に見る本（2026-12-04〜 目標10%） || 'ITA';
  })();
  // ⑯ その他 ETF・投資信託（v9.9.206・2026-10-09 ユーザー明示指示「QQQ50% SMH20% 個別株15% その他ETF投資信託15%に変更して」）:
  //   target.ami_other の buy の本の区分に、目標0%で持っている本と目標に無い本（drop）の保有を数える。同じ指数の本（QQQM）は数えない
  {
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    const q16 = await pg.evaluate(() => {
      localStorage.clear();   // 台帳（pf:portfolio）を空にして、下の合成の保有（portfolio.json の形）だけを読ませる
      const mk = (other) => ({ asof: '2026-10-09', positions: [
          { ticker: 'IFREE-NDX', value_jpy: 300000, sleeve: '網' }, { ticker: 'QQQM', value_jpy: 100000, sleeve: '網' },
          { ticker: 'XLK', value_jpy: 150000, sleeve: '網' }, { ticker: 'SMH', value_jpy: 150000, sleeve: '網' },
          { ticker: 'GRID', value_jpy: 50000, sleeve: '網' }, { ticker: 'GLDM', value_jpy: 50000, sleeve: '網' },
          { ticker: 'MSFT', value_jpy: 200000, sleeve: '城' }],
        target: { ami_net_pct: 85, ami_names: ['IFREE-NDX', 'QQQM', 'XLK', 'SMH', 'GRID'],
          ami_weights: { 'IFREE-NDX': 50, QQQM: 0, XLK: 15, SMH: 20, GRID: 0 }, ami_same_index: { 'IFREE-NDX': ['QQQM'] },
          ...(other ? { ami_other: other } : {}) } });
      const on = ccfNetRows(null, mk({ buy: 'XLK', label: 'その他 ETF・投資信託' })), off = ccfNetRows(null, mk(null)), bad = ccfNetRows(null, mk({ buy: 'GRID' }));
      const x = (r, t) => r.rows.find(y => y.t === t);
      const lab = ccfCatLabel({ 'n:XLK': { t: 15, nm: 'その他 ETF・投資信託', other: { buy: 'XLK', members: ['GRID', 'GLDM'] } } }, 'n:XLK', { full: true });
      const labP = ccfCatLabel({ 'n:XLK': { t: 15, nm: 'その他 ETF・投資信託', other: { buy: 'XLK', members: [] } } }, 'n:XLK', { plain: true });
      return { onX: x(on, 'XLK'), offX: x(off, 'XLK'), onI: x(on, 'IFREE-NDX'), onG: x(on, 'GRID'), onDrop: on.drop, offDrop: off.drop, other: on.other,
        badO: bad.other, badX: x(bad, 'XLK'), badG: x(bad, 'GRID'), lab, labP };
    });
    const r1 = v => Math.round(v * 10) / 10;
    ok(r1(q16.onX.pos) === 25 && q16.onX.oth.join(',') === 'GRID,GLDM' && r1(q16.onX.othPos) === 10 && q16.onX.otherBuy && r1(q16.offX.pos) === 15
       && q16.onG.otherOf === 'XLK' && q16.onDrop.length === 1 && q16.onDrop[0].t === 'GLDM' && q16.onDrop[0].otherOf === 'XLK' && !q16.offDrop[0].otherOf
       && r1(q16.onI.pos) === 40 && r1(q16.other.pos) === 25 && q16.other.label === 'その他 ETF・投資信託',
       '⑯ その他 ETF・投資信託: XLK の保有% 15 → ' + r1(q16.onX.pos) + '（目標0%の GRID 5 と目標に無い GLDM 5 を数える）・NASDAQ100 は同じ指数の QQQM だけ（' + r1(q16.onI.pos) + '%）・設定が無ければ 15 のまま');
    ok(q16.badO && /買う本（GRID）が ETF の目標/.test(q16.badO.err || '') && r1(q16.badX.pos) === 15 && !q16.badG.otherOf,
       '   買う本が目標>0 の本でなければ数えず名指し（' + ((q16.badO && q16.badO.err) || '').slice(0, 40) + '…）');
    ok(q16.lab === '◈ その他 ETF・投資信託（今は XLK で買う・GRID・GLDM を含む）' && q16.labP === 'その他 ETF・投資信託',
       '   区分の名前: 表「' + q16.lab + '」・文の中「' + q16.labP + '」');
    // 実データ（state.json＋全パック・割り方 'cat'）に GRID を3株足して: 区分の比率の表・上の1行・材料（__ccfCat）が その他 として数える
    const ST2 = JSON.parse(JSON.stringify(ST)), P2 = JSON.parse(ST2.data['pf:portfolio'] || '{"positions":[]}');
    P2.positions.push({ t: 'GRID', nm: 'GRID', sleeve: 'net', kind: 'ETF', sh: 3, ccy: 'USD', npx: 179.79, bpx: 179.79, bjpy: 80000 });
    ST2.data['pf:portfolio'] = JSON.stringify(P2);
    // 実データの「その他」の買う本（2026-10-10 から ITA）。2026-10-13「ITAはその他ETF投資信託はなくして」で正本から ami_other を外した——
    //   コードの道は残っているので、正本に無ければ設定のある形（買う本 ITA）を検査の中で作って見続ける（正本は触らない）
    const AO16 = base.target.ami_other || { buy: OTHER_BOOK, label: 'その他 ETF・投資信託' };
    const BUY = AO16.buy;
    const load16 = async (over) => {
      OVER = over;
      await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
      await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
        localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST2);
      await pg.reload(); await pg.waitForTimeout(1500);
      await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
      await pg.evaluate(() => { localStorage.setItem('pf:monthly_total', '170000'); showPage(5); }); await pg.waitForTimeout(3200);
      return pg.evaluate((BUY) => {
        const C = window.__ccfCat || {};
        const rowTxt = ((document.querySelector('#pg5 .catrow[data-cat="n:' + BUY + '"]') || {}).innerText || '');
        const zero = ((document.querySelector('#pg5 .catrow[data-cat="zero"]') || {}).innerText || '');
        const line = [...document.querySelectorAll('#pg5 div')].filter(d => /区分の比率が最優先・1株単位/.test(d.innerText) && d.innerText.length < 600).map(d => d.innerText).pop() || '';
        return { x: C['n:' + BUY] || null, z: C._zero || null, tot: +C.tot || 0, rowTxt, zero, line, keys: ccfCatKeys(C) };
      }, BUY);
    };
    const ao = withMode('cat'); ao.target.ami_other = AO16;
    const w16 = await load16(ao);
    const noAo = withMode('cat'); delete noAo.target.ami_other;
    const w16off = await load16(noAo);
    // 設定を消した姿の「区分の外のその他」（目標0%で持っている本の合計）＝設定ありのその他の区分へ足し込まれる分
    const zeroPct = w16off.z && w16off.z.nm.includes('GRID') ? w16off.z.now : NaN;
    ok(!!ao.target.ami_other && w16.x && w16.x.nm === ao.target.ami_other.label && w16.x.other && w16.x.other.members.includes('GRID')
       && Math.abs(w16.x.now - (w16off.x.now + zeroPct)) < 0.05 && w16.z && w16.z.now === 0 && !w16.zero
       && new RegExp('その他 ETF・投資信託（今は ' + BUY + ' で買う・[^）]*GRID を含む）').test(w16.rowTxt)
       // 区分の並びは ami_names の順（2026-10-10 に買う本が ITA になり、その他は SMH の後ろへ）——並びではなく4区分がそろっていることを見る
       && /^(NASDAQ100|QQQM) ¥[\d,]+ ／ /.test(w16.line.trim()) && / ／ その他 ETF・投資信託 ¥[\d,]+/.test(w16.line) && / ／ SMH ¥[\d,]+/.test(w16.line) && / ／ 個別株 ¥[\d,]+/.test(w16.line),
       '⑯ 実データ＋GRID 3株（買う本 ' + BUY + '）: その他の区分の今 ' + (w16.x ? w16.x.now.toFixed(1) : '?') + '%＝' + BUY + ' ' + (w16off.x ? w16off.x.now.toFixed(1) : '?') + '%＋目標0%の本（' + (w16off.z ? w16off.z.nm.join('・') : '?') + '）' + (+zeroPct).toFixed(1)
       + '%・区分の外の「その他」の行なし・表「' + w16.rowTxt.split('\n')[0].slice(0, 50) + '」・上の1行「' + w16.line.trim().slice(0, 60) + '」');
    ok(w16off.x && w16off.x.nm === BUY && !w16off.x.other && /その他（目標0%で持ち続けている本：[^）]*GRID/.test(w16off.zero),
       '   ami_other を消すと v9.9.203 の姿: ' + BUY + ' は自分だけの区分・GRID は区分の外の「その他（目標0%…）」の1行');
  }

  // ⑰ 同じ扱いの本（v9.9.214・2026-10-12 ユーザー明示指示「XLKはQQQと同じ扱いに」）: target.ami_same_bucket の本（XLK）は
  //   QQQM（ami_same_index）と同じく目標の本（iFreeNEXT）の区分に数え、その他 ETF・投資信託には数えない。表示は「同じ指数」でなく「同じ扱い」
  {
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    const q17 = await pg.evaluate(() => {
      localStorage.clear();
      const mk = (sb) => ({ asof: '2026-10-12', positions: [
          { ticker: 'IFREE-NDX', value_jpy: 300000, sleeve: '網' }, { ticker: 'QQQM', value_jpy: 100000, sleeve: '網' },
          { ticker: 'XLK', value_jpy: 150000, sleeve: '網' }, { ticker: 'SMH', value_jpy: 150000, sleeve: '網' },
          { ticker: 'GRID', value_jpy: 50000, sleeve: '網' }, { ticker: 'GLDM', value_jpy: 50000, sleeve: '網' },
          { ticker: 'MSFT', value_jpy: 200000, sleeve: '城' }],
        target: { ami_net_pct: 85, ami_names: ['IFREE-NDX', 'QQQM', 'XLK', 'SMH', 'ITA', 'GRID'],
          ami_weights: { 'IFREE-NDX': 42.5, QQQM: 0, XLK: 0, SMH: 25.5, ITA: 17, GRID: 0 }, ami_same_index: { 'IFREE-NDX': ['QQQM'] },
          ami_other: { buy: 'ITA', label: 'その他 ETF・投資信託' }, ...(sb ? { ami_same_bucket: sb } : {}) } });
      const on = ccfNetRows(null, mk({ 'IFREE-NDX': ['XLK'] })), off = ccfNetRows(null, mk(null));
      const x = (r, t) => r.rows.find(y => y.t === t);
      const I = x(on, 'IFREE-NDX');
      const lab = ccfCatLabel({ 'n:IFREE-NDX': { t: 42.5, nm: 'NASDAQ100', fnm: 'iFreeNEXT NASDAQ100', fund: true, alias: I.aliasNm, alParts: I.alParts } }, 'n:IFREE-NDX', { full: true });
      const labOld = ccfCatLabel({ 'n:IFREE-NDX': { t: 42.5, nm: 'NASDAQ100', fnm: 'iFreeNEXT NASDAQ100', fund: true, alias: ['QQQM'] } }, 'n:IFREE-NDX', { full: true });
      const sa = ccfSameAll({ ami_same_index: { 'ifree-ndx': ['QQQM'] }, ami_same_bucket: { 'IFREE-NDX': ['XLK', 'QQQM'], note: 'x' } });
      return { onI: I, onX: x(on, 'XLK'), onT: x(on, 'ITA'), offI: x(off, 'IFREE-NDX'), offX: x(off, 'XLK'), offT: x(off, 'ITA'), onDrop: on.drop,
        other: on.other, otherOff: off.other, note: ccfAliasNote(I), noteNw: ccfAliasNote(I, { nowrap: true }),
        noteOld: ccfAliasNote({ alias: ['QQQM'], aliasNm: ['QQQM'], alPos: 17.4 }), lab, labOld, sa };
    });
    const r1 = v => Math.round(v * 10) / 10;
    ok(r1(q17.onI.pos) === 55 && q17.onX.sameAs === 'IFREE-NDX' && q17.onX.sameKind === 'bucket' && !q17.onX.otherOf
       && r1(q17.onT.pos) === 10 && q17.other.members.map(m => m.t).join(',') === 'GRID,GLDM'
       && r1(q17.offI.pos) === 40 && r1(q17.offT.pos) === 25 && q17.offX.otherOf === 'ITA' && !q17.offX.sameAs
       && q17.onI.alParts.map(p => p.t + ':' + p.kind).join(',') === 'QQQM:idx,XLK:bucket',
       '⑰ 同じ扱いの本: NASDAQ100 の区分 40 → ' + r1(q17.onI.pos) + '%（QQQM 10＋XLK 15）・その他（ITA）25 → ' + r1(q17.onT.pos) + '%（XLK を数えない・GRID と GLDM だけ）・設定が無ければ XLK はその他');
    ok(q17.note === '（うち QQQM 10.0%＝同じ指数・XLK 15.0%＝同じ扱い）' && /white-space:nowrap">XLK 15\.0%<\/span>＝同じ扱い/.test(q17.noteNw)
       && q17.noteOld === '（うち QQQM 17.4%＝同じ指数）'
       && q17.lab === '📈 NASDAQ100（iFreeNEXT NASDAQ100・同じ指数の QQQM・同じ扱いの XLK を含む）'
       && q17.labOld === '📈 NASDAQ100（iFreeNEXT NASDAQ100・同じ指数の QQQM を含む）',
       '   表示: 「' + q17.note + '」・区分の名前「' + q17.lab + '」・古い形（alParts なし）は従来の文');
    ok(JSON.stringify(q17.sa.map) === '{"IFREE-NDX":["QQQM","XLK"]}' && q17.sa.kind.QQQM === 'idx' && q17.sa.kind.XLK === 'bucket',
       '   ccfSameAll: 鍵を大文字にそろえる・同じ本を2回数えない（QQQM は同じ指数が先）・配列でない値（note）は読まない');
    // 実データ（state.json＋全パック・正本の portfolio.json）: XLK は NASDAQ100 の区分・その他（ITA）は0%から・注文書の「目標0%」の行は「XLK（NASDAQ100 に数える）」
    const SB = (base.target || {}).ami_same_bucket;
    if (SB && Array.isArray(SB['IFREE-NDX']) && SB['IFREE-NDX'].includes('XLK')) {
      // その他の区分との関係（XLK はその他でなく NASDAQ100 に数える）を見る検査なので、正本に ami_other が無ければ（2026-10-13〜）設定のある形を作る
      const AO17 = base.target.ami_other || { buy: OTHER_BOOK, label: 'その他 ETF・投資信託' };
      const OB = AO17.buy;
      const load17 = async (over) => {
        OVER = over;
        await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
        await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
          localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
        await pg.reload(); await pg.waitForTimeout(1500);
        await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
        await pg.evaluate(() => { localStorage.setItem('pf:monthly_total', '170000'); showPage(5); }); await pg.waitForTimeout(3200);
        return pg.evaluate((OB) => {
          const C = window.__ccfCat || {};
          const ndx = ((document.querySelector('#pg5 .catrow[data-cat="n:IFREE-NDX"]') || {}).innerText || '');
          const txt = ((document.querySelector('#pg5') || {}).innerText || '');
          const z = (txt.match(/[^\n]*目標0%（売らない・新規なし）[^\n]*/) || [''])[0];
          return { ndx: C['n:IFREE-NDX'] || null, oth: C['n:' + OB] || null, ndxRow: ndx, zero: z };
        }, OB);
      };
      const onC = withMode('cat'); onC.target.ami_other = AO17;
      const on = await load17(onC);
      // 2026-11-02 から ami_same_bucket に個別株（MSFT・ASML）も入る——off は XLK だけを外す（個別株の数え方は on/off で同じ＝その他との行き来だけを見る）
      const offC = withMode('cat'); offC.target.ami_other = AO17;
      offC.target.ami_same_bucket = Object.assign({}, offC.target.ami_same_bucket, { 'IFREE-NDX': (offC.target.ami_same_bucket['IFREE-NDX'] || []).filter(t => t !== 'XLK') });
      const off = await load17(offC);
      ok(on.ndx && off.ndx && on.oth && off.oth
         && Math.abs((on.ndx.now - off.ndx.now) - (off.oth.now - on.oth.now)) < 0.05 && (on.ndx.now - off.ndx.now) > 1
         && /同じ指数の QQQM・同じ扱いの XLK(・[A-Z0-9.-]+)* を含む/.test(on.ndxRow) && /XLK（NASDAQ100 に数える）/.test(on.zero) && !/XLK（その他/.test(on.zero)
         && /XLK（その他 ETF・投資信託に数える）/.test(off.zero),
         '⑰ 実データ: NASDAQ100 の区分 ' + (off.ndx ? off.ndx.now.toFixed(1) : '?') + ' → ' + (on.ndx ? on.ndx.now.toFixed(1) : '?') + '%・その他（' + OB + '）' + (off.oth ? off.oth.now.toFixed(1) : '?') + ' → ' + (on.oth ? on.oth.now.toFixed(1) : '?')
         + '%（XLK の分が移る）・表「' + on.ndxRow.split('\n')[0].slice(0, 70) + '」・「' + (on.zero.match(/XLK（[^）]*）/) || [''])[0] + '」');
    } else ok(true, '   （正本に ami_same_bucket の XLK が無いので実データの部分は飛ばす）');
  }

  // ⑱ 持っていない個別株を先に（v9.9.215・2026-10-12 ユーザー明示指示「個別株の持っていない銘柄を優先して」）:
  //   catIn._unownedFirst なら、保有ゼロの個別株を区分の比率より先に1株ずつ（従来の候補の規則・目標の大きい順→安い順・入金で買えるだけ）
  {
    const q18 = await pg.evaluate(() => {
      const TOT = 2000000, mk = (uf) => Object.assign({ tot: TOT, 'n:IFREE-NDX': { t: 42.5, now: 47, nm: 'NASDAQ100', fund: true },
        'n:SMH': { t: 25.5, now: 15, nm: 'SMH' }, 'n:ITA': { t: 17, now: 0, nm: 'ITA' }, c: { t: 15, now: 38, nm: '個別株' } }, uf ? { _unownedFirst: true } : {});
      const items = [
        { k: 'C0', g: 'c', tw: 2.2, pos: 20, jpy: 60000 },     // 持っている（MSFT 型）
        { k: 'C1', g: 'c', tw: 2.2, pos: 0, jpy: 30000 },      // 持っていない・安い
        { k: 'C2', g: 'c', tw: 2.2, pos: 0, jpy: 90000 },      // 持っていない・不足 47,740 ≥ 半株 45,000
        { k: 'C3', g: 'c', tw: 1.3, pos: 0, jpy: 80000 },      // 持っていない・不足 28,210 < 半株 40,000 → 待つ
        { k: 'C4', g: 'c', tw: 5, pos: 0, jpy: 200000 },       // 1株が入金より高い（不足 108,500 ≥ 半株 100,000 なので待つではなく big）
        { k: 'C5', g: 'c', tw: 1.3, pos: 0, jpy: 20000 },      // 持っていない・目標が小さい（2.2 の社の後）
        { k: 'N0', g: 'n:IFREE-NDX', tw: 42.5, pos: 47, jpy: 5.8, frac: true },
        { k: 'N1', g: 'n:SMH', tw: 25.5, pos: 15, jpy: 95000 }, { k: 'N2', g: 'n:ITA', tw: 17, pos: 0, jpy: 32000 }];
      const on = ccfCatSharePlan(items, 170000, TOT, mk(true)), off = ccfCatSharePlan(items, 170000, TOT, mk(false));
      const low = ccfCatSharePlan(items, 100000, TOT, mk(true));
      const sum = P => Object.keys(P.cat).reduce((a, g) => a + P.cat[g].spent, 0) + P.rest;
      return { on, off, low, sOn: sum(on), sOff: sum(off), sLow: sum(low) };
    });
    const { on, off, low } = q18, ks = o => Object.keys(o || {}).sort().join(',');
    ok(ks(on.first) === 'C1,C2,C5' && ['C1', 'C2', 'C5'].every(k => on.buy[k] && on.buy[k].sh === 1) && !on.buy.C0 && !on.buy.C3 && !on.buy.C4
       && on.wait.some(w => w.k === 'C3') && on.big.some(w => w.k === 'C4') && on.cat.c.spent === 140000 && on.cat.c.now === 38
       && Math.abs(on.cat.c.after - (0.38 * 2000000 + 140000) / 2170000 * 100) < 1e-9 && q18.sOn === 170000 && !on.buy.N2 && !on.buy.N1
       && (on.frac.N0 || 0) === 30000,
       '⑱ 持っていない個別株を先に: 入金17万 → C1・C2・C5 を1株ずつ（¥140,000・目標の大きい順→安い順）・C3 は半株に届かず待つ・C4 は1株が入金より高い・残り ¥30,000 を区分の比率で（投資信託へ）・合計 ¥' + q18.sOn.toLocaleString());
    ok(!ks(off.first) && !Object.keys(off.buy).some(k => k[0] === 'C') && off.catfull.some(w => w.k === 'C1') && q18.sOff === 170000 && off.cat.c.spent === 0,
       '   設定が無ければ旧の姿: 個別株の区分が目標超過で個別株は今月なし（C1 も catfull）・ETF へ ¥' + (170000 - off.cat.c.spent).toLocaleString());
    ok(ks(low.first) === 'C1,C5' && low.firstWait.length === 1 && low.firstWait[0].k === 'C2' && q18.sLow === 100000,
       '   入金10万: C1・C5 を買い、C2（¥90,000）は入金が先の銘柄で尽きて来月（firstWait）・合計 ¥' + q18.sLow.toLocaleString());
    // 実データ（正本の保有と全パック・割り方 cat）: v9.9.215 の形（個別株だけ）を検査の中で作って見る——注文書に「持っていない銘柄を先に」の行と
    //   上の1行の注記が出る。正本は 2026-10-13 から unowned_first:'all'（⑳）なので、'castle' と false を明示する（正本は触らない）
    {
      const load18 = async (over) => {
        OVER = over;
        await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
        await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
          localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
        await pg.reload(); await pg.waitForTimeout(1500);
        await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
        await pg.evaluate(() => { localStorage.setItem('pf:monthly_total', '170000'); showPage(5); }); await pg.waitForTimeout(3200);
        return pg.evaluate(() => {
          const pg5 = document.querySelector('#pg5'), txt = (pg5 || {}).innerText || '';
          const tags = [...document.querySelectorAll('#pg5 .first-tag')].map(e => (e.closest('.planrow') || {}).innerText || '').map(t => t.split('\n')[0]);
          const line = [...document.querySelectorAll('#pg5 div')].filter(d => /区分の比率が最優先/.test(d.innerText) && /1株単位/.test(d.innerText) && d.innerText.length < 600).map(d => d.innerText).pop() || '';
          const sum = (txt.match(/合計 約¥([\d,]+)（個別株 ¥([\d,]+)／/) || []);
          return { tags, line, note: !!document.querySelector('#pg5 .first-note'), total: sum[1] || '', castle: sum[2] || '' };
        });
      };
      // 2026-11-02〜: 「個別株の区分が目標超過」の月を見る検査なので、個別株を ETF の区分に数えない形（ownCastle・頭の★）で見る
      const c18 = ownCastle(castleSim(withMode('cat'))); c18.target.unowned_first = 'castle';
      const r1 = await load18(c18);
      const offU = ownCastle(castleSim(withMode('cat'))); offU.target.unowned_first = false; delete offU.target.castle_unowned_first;
      const r0 = await load18(offU);
      ok(r1.tags.length >= 1 && /持っていない個別株を先に/.test(r1.line) && r1.note && r1.castle && r1.castle !== '0'
         && !r0.tags.length && !/持っていない個別株を先に/.test(r0.line) && !r0.note && r0.castle === '0',
         '⑱ 実データ（入金17万）: 先に買う個別株 ' + r1.tags.join('・') + '（個別株 ¥' + r1.castle + '・合計 ¥' + r1.total + '）／ false にすると個別株 ¥' + r0.castle);
    }
  }

  // ⑲ その他の区分をなくした（2026-10-13 ユーザー明示指示「ITAはその他ETF投資信託はなくして」）: 正本に target.ami_other が無ければ、
  //   ITA は SHLD・XLV・FBT と同じく自分だけの区分（名前は ITA）・🛒買付順位のどこにも「その他 ETF・投資信託」が出ない・
  //   XLK は NASDAQ100 に数える（ami_same_bucket）・今の保有（state.json）では区分の外の「その他（目標0%…）」の行も出ない
  if (!(base.target || {}).ami_other) {
    OVER = withMode('cat');
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
      localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
    await pg.reload(); await pg.waitForTimeout(1500);
    await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
    await pg.evaluate(() => { localStorage.setItem('pf:monthly_total', '170000'); showPage(5); }); await pg.waitForTimeout(3200);
    // 見る本は OTHER_BOOK（ITA が目標>0 なら ITA・0%なら正本の目標>0 の ETF＝頭注の★）
    const q19 = await pg.evaluate((OB) => {
      const C = window.__ccfCat || {}, txt = ((document.querySelector('#pg5') || {}).innerText || '');
      const line = [...document.querySelectorAll('#pg5 div')].filter(d => /区分の比率が最優先・1株単位/.test(d.innerText) && d.innerText.length < 600).map(d => d.innerText).pop() || '';
      const itaRow = ((document.querySelector('#pg5 .catrow[data-cat="n:' + OB + '"]') || {}).innerText || '');
      const zeroRow = ((document.querySelector('#pg5 .catrow[data-cat="zero"]') || {}).innerText || '');
      const z = (txt.match(/[^\n]*目標0%（売らない・新規なし）[^\n]*/) || [''])[0];
      return { ita: C['n:' + OB] || null, err: C._otherErr || '', zn: ((C._zero || {}).nm) || [], line, itaRow, zeroRow, z,
        other: /その他 ETF・投資信託/.test(txt), keys: ccfCatKeys(C) };
    }, OTHER_BOOK);
    ok(q19.ita && q19.ita.nm === OTHER_BOOK && !q19.ita.other && !q19.err && new RegExp(' ／ ' + OTHER_BOOK + ' ¥[\\d,]+').test(q19.line) && !/その他/.test(q19.line)
       && new RegExp('^◈ ' + OTHER_BOOK).test(q19.itaRow.trim()) && !/その他/.test(q19.itaRow) && !q19.other && !q19.zeroRow && q19.zn.length === 0
       && (Object.values(base.target.ami_same_bucket || {}).some(v => Array.isArray(v) && v.includes('XLK')) ? /XLK（(NASDAQ100|QQQM) に数える）/.test(q19.z) : (q19.keys.includes('n:XLK') && !/XLK（NASDAQ100 に数える）/.test(q19.z)))  // 2026-12-04〜 XLK は目標10%の自分の区分
       && q19.keys.includes('n:' + OTHER_BOOK),
       '⑲ 正本（その他の区分なし・入金17万）: 区分 ' + q19.keys.join(' / ') + '・表「' + q19.itaRow.split('\n')[0].slice(0, 40) + '」・上の1行「' + q19.line.trim().slice(0, 90)
       + '」・「その他 ETF・投資信託」の文字なし・区分の外の行なし・「' + ((q19.z.match(/XLK（[^）]*）/) || [''])[0]) + '」');
  } else ok(true, '   （正本に ami_other があるので ⑲ は飛ばす）');

  // ⑳ 持っていない本を先に・ETF も（2026-10-13 ユーザー明示指示「個別株優先やめて持ってないやつ優先」）:
  //   catIn._unownedFirst==='all' なら、保有ゼロの ETF・投資信託の1株で買う本も個別株と一緒に区分の比率より先に1株ずつ。
  //   並びは目標の大きい順→1株の安い順（⑱ と同じ）・金額で買う本（frac）と不足が半株に届かない本は候補にしない・true/'castle' は個別株だけ
  {
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    const q20 = await pg.evaluate(() => {
      const TOT = 2000000, mk = (uf) => Object.assign({ tot: TOT, 'n:IFREE-NDX': { t: 40, now: 47, nm: 'NASDAQ100', fund: true },
        'n:SMH': { t: 25, now: 15, nm: 'SMH' }, 'n:XLV': { t: 5, now: 0, nm: 'XLV' }, 'n:SHLD': { t: 5, now: 0, nm: 'SHLD' },
        'n:TINY': { t: 0.2, now: 0, nm: 'TINY' }, c: { t: 24.8, now: 38, nm: '個別株' } }, uf !== undefined ? { _unownedFirst: uf } : {});
      const items = [
        { k: 'C0', g: 'c', tw: 3, pos: 20, jpy: 60000 },        // 持っている個別株
        { k: 'C1', g: 'c', tw: 3, pos: 0, jpy: 8000 },          // 持っていない個別株・ETF のどれより安い
        { k: 'C2', g: 'c', tw: 3, pos: 0, jpy: 50000 },         // 持っていない個別株
        { k: 'N0', g: 'n:IFREE-NDX', tw: 40, pos: 47, jpy: 5.8, frac: true },   // 金額で買う本（候補にしない）
        { k: 'N1', g: 'n:SMH', tw: 25, pos: 15, jpy: 95000 },   // 持っている ETF
        { k: 'N2', g: 'n:XLV', tw: 5, pos: 0, jpy: 27000 },     // 持っていない ETF
        { k: 'N3', g: 'n:SHLD', tw: 5, pos: 0, jpy: 9500 },     // 持っていない ETF・安い
        { k: 'N4', g: 'n:TINY', tw: 0.2, pos: 0, jpy: 50000 }]; // 持っていないが不足（0.2%×210万＝4,200）が半株に届かない
      const run = (uf, T) => { const p = ccfCatSharePlan(items, T, TOT, mk(uf));
        const used = Object.values(p.buy).reduce((a, b) => a + b.cost, 0) + Object.values(p.frac).reduce((a, b) => a + b, 0) + p.rest;
        return { first: Object.keys(p.first), wait: p.firstWait.map(w => w.k), big: p.big.map(w => w.k), buy: Object.keys(p.buy), sh: Object.fromEntries(Object.entries(p.buy).map(([k, b]) => [k, b.sh])),
          used, w4: p.wait.some(w => w.k === 'N4'), cf: Object.fromEntries(Object.entries(p.cat).map(([g, c]) => [g, c.first])) }; };
      return { a: run('all', 80000), b: run('all', 40000), c: run(true, 80000), d: run('castle', 80000), e: run(undefined, 80000), f: run('etf', 80000) };
    });
    const j = a => a.join(',');
    ok(j(q20.a.first) === 'N3,N2,C1' && j(q20.a.wait) === 'C2' && ['N3', 'N2', 'C1'].every(k => q20.a.buy.includes(k)) && q20.a.used === 80000
       && q20.a.cf['n:SHLD'] === 9500 && q20.a.cf['n:XLV'] === 27000 && q20.a.cf.c === 8000,
       '⑳ 持っていない本を先に（all・入金8万）: ' + j(q20.a.first) + ' を1株ずつ（ETF 5% → 個別株 3%・同じ目標なら安い順）・C2 は入金が尽きて来月・区分ごとに先に買った円 SHLD ¥9,500／XLV ¥27,000／個別株 ¥8,000・合計 ¥' + q20.a.used.toLocaleString());
    ok(j(q20.b.first) === 'N3,N2' && j(q20.b.wait) === 'C1' && q20.b.big.includes('C2') && !q20.b.first.includes('C2') && q20.b.used === 40000,
       '   並びは目標の大きい順（入金4万）: ' + j(q20.b.first) + '・個別株の C1（¥8,000＝ETF より安い）は目標3%なので後ろ→今月の入金が尽きて ' + j(q20.b.wait)
       + ' は来月・C2（1株 ¥50,000＞入金）は従来どおり候補にせず「入金の多い月に買う」（big）');
    ok(j(q20.c.first) === 'C1,C2' && j(q20.d.first) === 'C1,C2' && !q20.c.first.some(k => /^N/.test(k)) && !q20.e.first.length
       && [q20.a, q20.b, q20.c, q20.d, q20.e].every(x => !x.first.includes('N0') && !x.first.includes('N1') && !x.first.includes('N4') && !x.first.includes('C0')) && q20.a.w4,
       '   true／castle は個別株だけ（' + j(q20.c.first) + '）・設定なしは先に買わない・金額で買う本（N0）・持っている本（N1・C0）・不足が半株に届かない本（N4）はどの形でも候補にならない');
    // ★2026-10-18「ETF目標値にすることを個別株一株買うことより優先して」: 'etf' は ETF だけ先に・持っていない個別株（C1・C2）は先に買わない
    ok(j(q20.f.first) === 'N3,N2' && !q20.f.first.some(k => /^C/.test(k)) && !q20.f.wait.length && q20.f.used === 80000 && !q20.f.cf.c,
       '   etf（2026-10-18）は ETF だけ先に（' + j(q20.f.first) + '）・持っていない個別株 C1・C2 は先に買わない（個別株の区分は目標超過で今月の先買いなし）・合計 ¥' + q20.f.used.toLocaleString());
    // 実データ（正本の保有と全パック・割り方 cat・入金17万）: 盤に値段の無い本は検査の中で値段を足す（盤にあればそちらを使う）
    const UF20 = (base.target || {}).unowned_first;
    if (UF20 === 'all' || UF20 === 'etf') {
      DASHX = { XLV: { px: 171.99, prev: 171.99, chg: 0, chgPct: 0, src: 'check' }, FBT: { px: 263.90, prev: 263.90, chg: 0, chgPct: 0, src: 'check' },
                SHLD: { px: 59.83, prev: 59.83, chg: 0, chgPct: 0, src: 'check' }, MISL: { px: 41.11, prev: 41.11, chg: 0, chgPct: 0, src: 'check' },
                VBR: { px: 236.48, prev: 236.48, chg: 0, chgPct: 0, src: 'check' },
                AVUV: { px: 119.35, prev: 119.35, chg: 0, chgPct: 0, src: 'check' } };   // VBR は 2026-10-17・AVUV は 2026-12-02 に配分へ（盤に入るのは main の market.yml から・AVUV は 2026-12-01 終値）
      const load20 = async (over) => {
        OVER = over;
        await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
        await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
          localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
        await pg.reload(); await pg.waitForTimeout(1500);
        await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
        await pg.evaluate(() => { localStorage.setItem('pf:monthly_total', '170000'); showPage(5); }); await pg.waitForTimeout(3200);
        return pg.evaluate(() => {
          const pg5 = document.querySelector('#pg5'), txt = (pg5 || {}).innerText || '';
          const tagged = [...document.querySelectorAll('#pg5 .first-tag')].map(e => ((e.closest('.planrow') || {}).innerText || '').split('\n')[0].trim());
          const line = [...document.querySelectorAll('#pg5 div')].filter(d => /区分の比率が最優先/.test(d.innerText) && /1株単位/.test(d.innerText) && d.innerText.length < 600).map(d => d.innerText).pop() || '';
          const note = ((document.querySelector('#pg5 .first-note') || {}).innerText || '');
          const sum = (txt.match(/合計 約¥([\d,]+)（個別株 ¥([\d,]+)／/) || []), rr = txt.match(/残り¥([\d,]+)/);
          return { tagged, line, note, total: +(sum[1] || '0').replace(/,/g, '') + (rr ? +rr[1].replace(/,/g, '') : 0), castle: +(sum[2] || '0').replace(/,/g, '') };
        });
      };
      const r20 = await load20(withMode('cat'));
      const c20 = castleSim(withMode('cat')); c20.target.unowned_first = 'castle';
      const r20c = await load20(c20);
      DASHX = null;
      // 先に買うはずの ETF は正本から読む（目標>0・金額で買う本〔ami_funds〕でない・持っていない本）＝本を入れ替えても検査を書き直さなくてよい
      //   （2026-10-15「SHLDをやめてMISLを5％入れて」までは XLV・FBT・ITA・SHLD を名指ししていた）
      const W20 = base.target.ami_weights || {}, F20 = base.target.ami_funds || {};
      const held20 = new Set(((JSON.parse((ST.data || {})['pf:portfolio'] || '{}').positions) || []).filter(p => (+p.sh || 0) > 0).map(p => p.t));
      const ETF4 = Object.keys(W20).filter(t => (+W20[t] || 0) > 0 && !F20[t] && !held20.has(t) && !/-USD$/.test(t)), has = (L, t) => L.some(x => x.includes(t));
      const lineRe = UF20 === 'etf' ? /持っていない ETF を先に/ : /持っていない本を先に/, noteRe = UF20 === 'etf' ? /持っていない ETF は区分の比率より先に/ : /持っていない本（ETF・個別株）/;
      ok(ETF4.every(t => has(r20.tagged, t)) && lineRe.test(r20.line) && noteRe.test(r20.note)
         && r20.total >= 169000 && r20.total <= 170000 && (UF20 !== 'etf' || r20.castle === 0)
         && !ETF4.some(t => has(r20c.tagged, t)) && r20c.tagged.length >= 1 && /持っていない個別株を先に/.test(r20c.line),
         '⑳ 実データ（' + UF20 + '・入金17万）: 先に買う本 ' + r20.tagged.join('・') + '（個別株 ¥' + r20.castle.toLocaleString() + '・合計 ¥' + r20.total.toLocaleString()
         + '）／ castle なら ' + r20c.tagged.join('・') + '（個別株 ¥' + r20c.castle.toLocaleString() + '）');
    } else ok(true, '   （正本の unowned_first が all・etf でないので ⑳ の実データの部分は飛ばす）');
  }

  // ㉑ 投資信託の区分が2つ（2026-10-14 ユーザー明示指示「SMH15％SOX10に変えてマージして」＝楽天・プラス・SOX を足した）:
  //   ① 区分の比率の計画（ccfCatSharePlan）: 丸株の端数と使い残しは2つの投資信託の区分へ「その月の取り分の比」で分かれ、合計は入金にぴったり
  //   ② 実データ（正本の保有＋全パック・割り方 cat）: NASDAQ100 も目標を下回る形を検査の中で作り、2本ともお金を受ける月は
  //      どちらの行も「残りの円は投資信託へ（2本の取り分の比で分ける）」で、「全部ここへ」とは言わない
  //   ③ 旧の組み方（mkNb・割り方 gap）: 端数は投資信託の行に1回だけ足す（旧は投資信託の行ごとに同じ端数を足し、合計が入金を超えた）
  {
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    const q21 = await pg.evaluate(() => {
      const TOT = 2000000, T = 200000;
      const K = { tot: TOT, 'n:IFREE-NDX': { t: 40, now: 35, nm: 'NASDAQ100', fund: true }, 'n:SMH': { t: 15, now: 12, nm: 'SMH' },
        'n:RPLUS-SOX': { t: 10, now: 5, nm: 'SOX', fund: true }, c: { t: 35, now: 48, nm: '個別株' } };
      const items = [
        { k: 'N0', g: 'n:IFREE-NDX', tw: 40, pos: 35, jpy: 5.8, frac: true },
        { k: 'N1', g: 'n:SMH', tw: 15, pos: 12, jpy: 95000 },     // 取り分が1株の半分に届かない＝取り分は投資信託へ
        { k: 'N2', g: 'n:RPLUS-SOX', tw: 10, pos: 5, jpy: 3.1, frac: true },
        { k: 'C0', g: 'c', tw: 5, pos: 20, jpy: 60000 }];
      const B = ccfCatBudget(Object.assign({}, K), T), p = ccfCatSharePlan(items, T, TOT, K);
      const used = Object.values(p.buy).reduce((a, b) => a + b.cost, 0) + Object.values(p.frac).reduce((a, b) => a + b, 0) + p.rest;
      return { b0: B['n:IFREE-NDX'].b, b2: B['n:RPLUS-SOX'].b, f0: p.frac.N0 || 0, f2: p.frac.N2 || 0, nbuy: Object.keys(p.buy).length, used, rest: p.rest };
    });
    const pool = q21.f0 + q21.f2, want0 = pool * q21.b0 / (q21.b0 + q21.b2);
    ok(q21.f0 > 0 && q21.f2 > 0 && Math.abs(q21.f0 - want0) <= 200 && q21.used === 200000 && q21.nbuy === 0,
       '㉑ 投資信託の区分が2つ（入金20万・SMH は1株の半分に届かない）: 端数と使い残し ¥' + pool.toLocaleString() + ' を取り分の比（¥'
       + Math.round(q21.b0).toLocaleString() + ' : ¥' + Math.round(q21.b2).toLocaleString() + '）で NASDAQ100 ¥' + q21.f0.toLocaleString() + '・SOX ¥' + q21.f2.toLocaleString()
       + 'へ・合計は入金にぴったり（残り ¥' + q21.rest + '）');
    // ★2026-10-16: 正本の投資信託の区分（ami_names にあり ami_weights>0 の ami_funds の本）が2つ以上なら、正本の形のまま見る
    const fund21 = Object.keys(base.target.ami_funds || {}).filter(k => (base.target.ami_names || []).includes(k) && (+(base.target.ami_weights || {})[k] || 0) > 0);
    const has21 = fund21.length >= 2 || ((base.target.ami_funds || {})['RPLUS-SOX'] && (+(base.target.ami_weights || {})['RPLUS-SOX'] || 0) > 0);
    const old21 = (base.target.ami_mix_superseded_2026_10_15d || {})['ami_funds_RPLUS-SOX'];
    // 2026-10-15「SMH1本に変えて」で正本から外した——正本に無ければ旧の設定で2本の形を検査の中で作る（SMH の10を楽天・プラス・SOX へ）
    const withSox = (o) => { if (has21) return o; const T = o.target, W = T.ami_weights, N = T.ami_names;
      T.ami_funds = Object.assign({}, T.ami_funds, { 'RPLUS-SOX': old21 });
      if (!N.includes('RPLUS-SOX')) N.splice(N.indexOf('SMH') + 1, 0, 'RPLUS-SOX');
      const d = Math.min(+W.SMH || 0, 10); W.SMH = (+W.SMH || 0) - d; W['RPLUS-SOX'] = d; return o; };
    if (has21 || old21) {
      if (!has21) DASHX = { 'RPLUS-SOX': { px: 3.0943, prev: 3.0943, chg: 0, chgPct: 0, src: 'check' } };   // 盤に基準価額が無ければ足す（1口あたりの円・2026-10-14）
      // 2026-11-02〜: 正本は MSFT を NASDAQ100 の区分に数える（NASDAQ100 75%）＝「NASDAQ100 も目標を下回る形」を作るため、個別株を ETF の区分に数えない形（ownCastle・頭の★）で見る
      // 2026-12-04〜: 正本は NASDAQ100 を QQQM（株）で買う＝iFreeNEXT は QQQM の区分に数える。投資信託の区分を2つ作るため、検査の中だけ iFreeNEXT を NASDAQ100 の器に戻す（ami_order_vehicle_superseded_2026_12_04 の形）
      const ifreeVehicle = (o) => { const T = o.target, si = T.ami_same_index || {}, W = T.ami_weights;
        if (!(si.QQQM || []).includes('IFREE-NDX')) return o;
        W['IFREE-NDX'] = (+W['IFREE-NDX'] || 0) + (+W.QQQM || 0); W.QQQM = 0;
        T.ami_same_index = Object.assign({}, si, { 'IFREE-NDX': ['QQQM'].concat(si.QQQM.filter(x => x !== 'IFREE-NDX')) }); delete T.ami_same_index.QQQM;
        if (T.ami_same_bucket) T.ami_same_bucket = {};   // XLK（ETF の中の約48%）を NASDAQ100 に数えると区分が目標を超え、投資信託の区分が2つとも受け取る形にならない＝検査の中だけ数えない
        for (const k of ['ideco', 'kodomo_nisa']) if (T[k] && T[k].bucket === 'QQQM') T[k] = Object.assign({}, T[k], { bucket: 'IFREE-NDX' });
        return o; };
      const two = (m) => { const o = ifreeVehicle(ownCastle(withSox(withMode(m)))), W = o.target.ami_weights;   // NASDAQ100 も目標を下回る形（合計は ami_net_pct のまま）
        const d = Math.min(+W.SMH || 0, 15); W['IFREE-NDX'] = (+W['IFREE-NDX'] || 0) + d; W.SMH = (+W.SMH || 0) - d; return o; };
      const load21 = async (over, amt) => {
        OVER = over;
        await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
        await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
          localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
        await pg.reload(); await pg.waitForTimeout(1500);
        await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
        await pg.evaluate(a => { localStorage.setItem('pf:monthly_total', String(a)); showPage(5); }, amt); await pg.waitForTimeout(3200);
        return pg.evaluate(() => {
          const fr = [...document.querySelectorAll('#pg5 div.planrow')].map(e => e.innerText).filter(x => /金額で買う/.test(x));
          const txt = (document.querySelector('#pg5') || {}).innerText || '';
          const tot = (txt.match(/合計 約?¥([\d,]+)/) || [0, '0'])[1];
          return { fr, tot: +String(tot).replace(/,/g, '') };
        });
      };
      const r21 = await load21(two('cat'), 1000000);
      const both = r21.fr.filter(x => /残りの円は投資信託へ/.test(x) && /[2-9]本の取り分の比で分ける/.test(x));
      if (process.env.CSS_DEBUG21) console.log('DEBUG21', JSON.stringify(r21.fr));
      ok(r21.fr.length >= 2 && both.length >= 2 && !r21.fr.some(x => /残りの円は全部ここへ/.test(x)) && r21.tot <= 1000000,
         '㉑ 実データ（' + (fund21.length >= 2 ? '正本の投資信託 ' + fund21.join('・') + '・' : has21 ? '' : '正本に無いので楽天・プラス・SOX 10 を検査の中で足し、') + 'SMH の15を NASDAQ100 へ移した形・入金100万）: 金額で買う行 ' + r21.fr.length + '本のうち ' + both.length + '本が「残りの円は投資信託へ（N本の取り分の比で分ける）」・「全部ここへ」は無し・合計 ¥' + r21.tot.toLocaleString());
      const r21g = await load21(two('gap'), 1000000);
      const abs = r21g.fr.filter(x => /＋端数/.test(x));
      ok(r21g.fr.length >= 2 && abs.length <= 1 && r21g.tot > 0 && r21g.tot <= 1000000,
         '㉑ 旧の組み方（割り方 gap・同じ形）: 投資信託の行 ' + r21g.fr.length + '本・「＋端数」は ' + abs.length + '本だけ・合計 ¥' + r21g.tot.toLocaleString() + '（入金を超えない）');
      DASHX = null;
    } else ok(true, '   （正本にも旧の設定にも楽天・プラス・SOX が無いので ㉑ の実データの部分は飛ばす）');
  }

  ok(errs.length === 0, 'pageerror 0件' + (errs.length ? '（' + errs[0].slice(0, 120) + '）' : ''));
  // ㉒ 買付を口座 A・B に分ける（2026-10-27 ユーザー明示指示「買付を口座a.bに分けるようにして」）:
  //   ① 純関数 ccfAcctSplit: 株は1株単位のまま・投資信託は合計がそろうように埋める・名義ごとの合計の和＝注文書の合計
  //   ② 実データ（正本・割り方 cat・入金20万）: 注文書の合計は分ける前と同じ・各行の「口座：」の株数／円の和＝その行の株数／円・
  //      名義ごとの「✓ 保有へ」の欄に data-who/data-acct・👥口座ごとの箱の2人の合計の和＝注文書の合計
  //   ③ target.nisa.order_split=false なら分けない（従来の1つの欄）
  {
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    const u = await pg.evaluate(() => {
      const L = [{ k: 'a', unit: 'sh', n: 3, price: 30000, t: 'XLV' }, { k: 'b', unit: 'sh', n: 1, price: 90000, t: 'SMH' },
                 { k: 'c', unit: 'jpy', y: 41300, t: 'IFREE-NDX', fund: { account: 'つみたて' } }];
      const S = ccfAcctSplit(L, ['A', 'B']);
      return { per: S.per, tot: S.tot };
    });
    const sh = u.per.a.A + u.per.a.B, fy = u.per.c.A + u.per.c.B, sum = u.tot.A + u.tot.B;
    ok(sh === 3 && u.per.b.A + u.per.b.B === 1 && fy === 41300 && sum === 3 * 30000 + 90000 + 41300 && Math.abs(u.tot.A - u.tot.B) <= 30000,
       '㉒ ccfAcctSplit（XLV 3株・SMH 1株・投資信託 ¥41,300）: A ¥' + u.tot.A.toLocaleString() + '・B ¥' + u.tot.B.toLocaleString()
       + '（株数・円の合計は不変・差は1株以内）');
    const load22 = async (over, amt) => {
      OVER = over;
      await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
      await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
        localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
      await pg.reload(); await pg.waitForTimeout(1500);
      await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
      await pg.evaluate(a => { localStorage.setItem('pf:monthly_total', String(a)); showPage(5); }, amt); await pg.waitForTimeout(3200);
      return pg.evaluate(() => {
        const txt = (document.querySelector('#pg5') || {}).innerText || '';
        const tot = +((txt.match(/合計 約?¥([\d,]+)/) || [0, '0'])[1]).replace(/,/g, '');
        const S = window.__ccfAcctSplit, rows = [];
        if (S) for (const k in S.lines) { const L = S.lines[k], d = S.per[k];
          rows.push({ t: L.t, unit: L.unit, want: L.unit === 'jpy' ? L.y : L.n, got: S.holders.reduce((a, w) => a + (+d[w] || 0), 0) }); }
        const recs = [...document.querySelectorAll('#pg5 .acct-rec input')].map(i => ({ who: i.dataset.who, acct: i.dataset.acct, v: +i.value }));
        const boxTot = [...document.querySelectorAll('#pg5 .acct-tot b:last-child')].map(e => +e.textContent.replace(/[^\d]/g, ''));
        return { tot, rows, recs, boxTot, has: !!document.querySelector('#pg5 .acct-box'), holders: S ? S.holders : null };
      });
    };
    const r22 = await load22(withMode('cat'), 200000);
    const rowOk = r22.rows.length > 0 && r22.rows.every(x => x.want === x.got);
    const bsum = r22.boxTot.reduce((a, x) => a + x, 0);
    ok(r22.has && rowOk && Math.abs(bsum - r22.tot) <= 2 * r22.boxTot.length && r22.recs.length >= r22.rows.length
       && r22.recs.every(x => (x.who === 'A' || x.who === 'B') && /^[gts]$/.test(x.acct) && x.v > 0),
       '㉒ 実データ（正本・cat・入金20万）: ' + r22.rows.map(x => x.t + ' ' + x.got + (x.unit === 'jpy' ? '円' : '株')).join('・')
       + ' を名義ごとに（欄 ' + r22.recs.length + '・' + [...new Set(r22.recs.map(x => x.who + '/' + x.acct))].join('・') + '）・2人の合計 ¥'
       + bsum.toLocaleString() + ' ＝ 注文書の合計 ¥' + r22.tot.toLocaleString());
    const off = withMode('cat'); off.target.nisa = Object.assign({}, off.target.nisa, { order_split: false });
    const r22o = await load22(off, 200000);
    ok(!r22o.has && r22o.recs.length === 0 && r22o.tot === r22.tot, '㉒ order_split=false: 口座の箱と名義ごとの欄が出ない・合計は同じ ¥' + r22o.tot.toLocaleString());
    OVER = null;
  }
  // ㉓ 個別株の保有を ETF の区分に数える（2026-11-02 ユーザー明示指示「ASMLはSMHに入れて」）
  {
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    const q23 = await pg.evaluate(() => {
      localStorage.clear();
      const mk = (sb) => ({ asof: '2026-11-02', positions: [
          { ticker: 'IFREE-NDX', value_jpy: 300000, sleeve: '網' }, { ticker: 'XLK', value_jpy: 150000, sleeve: '網' },
          { ticker: 'SMH', value_jpy: 150000, sleeve: '網' }, { ticker: 'MSFT', value_jpy: 200000, sleeve: '城' },
          { ticker: 'ASML', value_jpy: 100000, sleeve: '城' }],
        target: { ami_net_pct: 100, ami_names: ['IFREE-NDX', 'XLK', 'SMH'], ami_weights: { 'IFREE-NDX': 80, XLK: 0, SMH: 20 },
          ...(sb ? { ami_same_bucket: sb } : {}) } });
      const on = ccfNetRows(null, mk({ 'IFREE-NDX': ['XLK'], SMH: ['ASML'] })), off = ccfNetRows(null, mk({ 'IFREE-NDX': ['XLK'] }));
      const x = (r, t) => r.rows.find(y => y.t === t), S = x(on, 'SMH');
      const lab = ccfCatLabel({ 'n:SMH': { t: 20, nm: 'SMH', alParts: S.alParts } }, 'n:SMH', { full: true });
      const labP = ccfCatLabel({ 'n:SMH': { t: 20, nm: 'SMH', alParts: S.alParts } }, 'n:SMH', { plain: true });
      return { onS: S.pos, offS: x(off, 'SMH').pos, onI: x(on, 'IFREE-NDX').pos, parts: S.alParts.map(p => p.t + ':' + p.kind),
        onC: on.live.c, offC: off.live.c, onN: on.live.n, cin: on.live.cin, asCin: on.live.byT.ASML.cin || null, offCin: off.live.byT.ASML.cin || null,
        net: on.live.net, drop: on.drop.map(d => d.t), note: ccfAliasNote(S), lab, labP };
    });
    const r1 = v => Math.round(v * 100) / 100;
    ok(r1(q23.onS) === 27.78 && r1(q23.offS) === 16.67 && r1(q23.onI) === 50 && q23.parts.join(',') === 'ASML:bucket'
       && r1(q23.onC) === 22.22 && r1(q23.offC) === 33.33 && r1(q23.onN) === 77.78 && r1(q23.cin) === 11.11
       && q23.asCin === 'SMH' && q23.offCin === null && !q23.net.includes('ASML') && !q23.drop.includes('ASML'),
       '㉓ 合成: SMH の区分 ' + r1(q23.offS) + ' → ' + r1(q23.onS) + '%（ASML 11.11 を足す）・個別株 ' + r1(q23.offC) + ' → ' + r1(q23.onC)
       + '%・ETF 側 ' + r1(q23.onN) + '%・ETF の名前の一覧に ASML を入れない・設定が無ければ ASML は個別株のまま');
    ok(q23.note === '（うち ASML 11.1%＝同じ扱い）' && q23.lab === '◈ SMH（同じ扱いの ASML を含む）' && q23.labP === 'SMH',
       '   表示: 「' + q23.note + '」・区分の名前「' + q23.lab + '」（文の中では「' + q23.labP + '」）');
    const SB = (base.target || {}).ami_same_bucket;
    if (SB && Array.isArray(SB.SMH) && SB.SMH.includes('ASML')) {
      const load23 = async (over) => {
        OVER = over;
        await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
        await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
          localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
        await pg.reload(); await pg.waitForTimeout(1500);
        await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
        await pg.evaluate(() => { localStorage.setItem('pf:monthly_total', '200000'); showPage(5); }); await pg.waitForTimeout(3200);
        return pg.evaluate(() => {
          const C = window.__ccfCat || {}, txt = ((document.querySelector('#pg5') || {}).innerText || '');
          const smhRow = ((document.querySelector('#pg5 .catrow[data-cat="n:SMH"]') || {}).innerText || '');
          return { smh: C['n:SMH'] ? C['n:SMH'].now : null, c: C.c ? C.c.now : null, carry: (window.__ccfCarry || []).map(x => x.t),
            smhRow, chip: (txt.match(/◆保有\d+%・SMH に数える/) || [''])[0], tot: +((txt.match(/合計 約?¥([\d,]+)/) || [0, '0'])[1]).replace(/,/g, '') };
        });
      };
      const on = await load23(withMode('cat'));
      const offC = withMode('cat'); offC.target.ami_same_bucket = Object.assign({}, offC.target.ami_same_bucket); delete offC.target.ami_same_bucket.SMH;
      const off = await load23(offC);
      const dS = (on.smh - off.smh), dC = (off.c - on.c);
      ok(on.smh != null && off.smh != null && dS > 1 && Math.abs(dS - dC) < 0.05 && !on.carry.includes('ASML') && off.carry.includes('ASML')
         && /同じ扱いの ASML を含む/.test(on.smhRow) && !/ASML/.test(off.smhRow) && !!on.chip && on.tot > 0 && off.tot > 0,
         '㉓ 実データ（正本・cat・入金20万）: SMH の区分 ' + (off.smh != null ? off.smh.toFixed(1) : '?') + ' → ' + (on.smh != null ? on.smh.toFixed(1) : '?')
         + '%・個別株 ' + (off.c != null ? off.c.toFixed(1) : '?') + ' → ' + (on.c != null ? on.c.toFixed(1) : '?') + '%（ASML ' + dS.toFixed(1) + '% が移る）・引き継ぎ ' + (on.carry.join('・') || 'なし')
         + '（外すと ' + off.carry.join('・') + '）・印「' + on.chip + '」・表「' + on.smhRow.split('\n')[0].slice(0, 40) + '」');
      OVER = null;
    } else ok(true, '   （正本に ami_same_bucket の SMH:[ASML] が無いので ㉓ の実データの部分は飛ばす）');
  }
  // ㉔ 個別株の MSFT を NASDAQ100 の区分に数える（2026-11-02 ユーザー明示指示「MSFTはNASDAQ100に入れて」・v9.9.222）
  {
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    const q24 = await pg.evaluate(() => {
      localStorage.clear();
      const mk = (sb) => ({ asof: '2026-11-02', positions: [
          { ticker: 'IFREE-NDX', value_jpy: 300000, sleeve: '網' }, { ticker: 'XLK', value_jpy: 150000, sleeve: '網' },
          { ticker: 'SMH', value_jpy: 150000, sleeve: '網' }, { ticker: 'MSFT', value_jpy: 200000, sleeve: '城' },
          { ticker: 'ASML', value_jpy: 100000, sleeve: '城' }],
        target: { ami_net_pct: 100, ami_names: ['IFREE-NDX', 'XLK', 'SMH'], ami_weights: { 'IFREE-NDX': 80, XLK: 0, SMH: 20 },
          ami_funds: { 'IFREE-NDX': { name: 'iFreeNEXT NASDAQ100インデックス', short: 'iFreeNEXT NASDAQ100', index: 'NASDAQ100' } },
          ...(sb ? { ami_same_bucket: sb } : {}) } });
      const on = ccfNetRows(null, mk({ 'IFREE-NDX': ['XLK', 'MSFT'], SMH: ['ASML'] }));
      const I = on.rows.find(y => y.t === 'IFREE-NDX');
      // 席の入れ替わりの帯（純関数に近い: 覚えた席を置いてから呼ぶ）
      localStorage.setItem('ccf:seats', JSON.stringify({ seats: ['CW', 'MSFT', 'LRCX'], at: '2026-11-01T00:00:00Z' }));
      const banOn = ccfSeatBannerHTML(['CW', 'LRCX', 'KLAC'], { pos: { MSFT: 28.4 }, castlePct: 0, cin: { MSFT: 'NASDAQ100' } });
      const banOff = ccfSeatBannerHTML(['CW', 'LRCX', 'KLAC'], { pos: { MSFT: 28.4 }, castlePct: 0 });
      const txt = h => { const d = document.createElement('div'); d.innerHTML = h; return d.innerText || d.textContent; };
      localStorage.removeItem('ccf:seats');
      return { nI: I.pos, c: on.live.c, msCin: on.live.byT.MSFT.cin || null, msNm: on.live.byT.MSFT.cinNm || null, asNm: on.live.byT.ASML.cinNm || null,
        parts: I.alParts.map(p => p.t + ':' + p.kind), net: on.live.net, note: ccfAliasNote(I), banOn: txt(banOn), banOff: txt(banOff) };
    });
    const r1 = v => Math.round(v * 100) / 100;
    ok(r1(q24.nI) === 72.22 && r1(q24.c) === 0 && q24.msCin === 'IFREE-NDX' && q24.msNm === 'NASDAQ100' && q24.asNm === 'SMH'
       && q24.parts.join(',') === 'XLK:bucket,MSFT:bucket' && !q24.net.includes('MSFT') && q24.note === '（うち XLK 16.7%・MSFT 22.2%＝同じ扱い）',
       '㉔ 合成: NASDAQ100 の区分 ' + r1(q24.nI) + '%（iFreeNEXT 33.3＋XLK 16.7＋MSFT 22.2）・個別株 ' + r1(q24.c) + '%・数える先の表示名 MSFT→' + q24.msNm
       + '（鍵 ' + q24.msCin + '）・ASML→' + q24.asNm + '・「' + q24.note + '」');
    ok(/出 MSFT（保有 28\.4%→売らずに持ち続ける・NASDAQ100 の区分に数える）/.test(q24.banOn) && !/MSFT（保有 28\.4%→売らずに引き継ぐ/.test(q24.banOn)
       && /保有を ETF の区分に数える社〔MSFT→NASDAQ100〕はその区分に数えたまま/.test(q24.banOn)
       && /出 MSFT（保有 28\.4%→売らずに引き継ぐ）/.test(q24.banOff) && !/ETF の区分に数える社/.test(q24.banOff),
       '   席の入れ替わりの帯: 区分に数える社は「' + ((q24.banOn.match(/出 MSFT（[^）]*）/) || [''])[0]) + '」（数えない社は「' + ((q24.banOff.match(/出 MSFT（[^）]*）/) || [''])[0]) + '」のまま）');
    const SB = (base.target || {}).ami_same_bucket;
    if (SB && Array.isArray(SB['IFREE-NDX']) && SB['IFREE-NDX'].includes('MSFT')) {
      const load24 = async (over) => {
        OVER = over;
        await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
        await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
          localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
        await pg.reload(); await pg.waitForTimeout(1500);
        await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
        await pg.evaluate(() => { localStorage.setItem('pf:monthly_total', '200000'); showPage(5); }); await pg.waitForTimeout(3200);
        const a = await pg.evaluate(() => {
          const C = window.__ccfCat || {}, txt = ((document.querySelector('#pg5') || {}).innerText || '');
          const ndxRow = ((document.querySelector('#pg5 .catrow[data-cat="n:IFREE-NDX"]') || {}).innerText || '');
          return { ndx: C['n:IFREE-NDX'] ? C['n:IFREE-NDX'].now : null, c: C.c ? C.c.now : null, carry: (window.__ccfCarry || []).map(x => x.t),
            ndxRow, chip: (txt.match(/◆保有\d+%・NASDAQ100 に数える/) || [''])[0], bad: /IFREE-NDX に数える|IFREE-NDX の区分に数える/.test(txt),
            tot: +((txt.match(/合計 約?¥([\d,]+)/) || [0, '0'])[1]).replace(/,/g, '') };
        });
        await pg.evaluate(() => showPage(6)); await pg.waitForTimeout(3000);
        const b6 = await pg.evaluate(() => { const e = document.querySelector('#pftCard [data-k="c:MSFT"]'); const t6 = ((document.querySelector('#pg6') || {}).innerText || '');
          return { pft: e ? e.innerText : '', bad6: /IFREE-NDX に数える|IFREE-NDX の区分に数える/.test(t6) }; });
        return Object.assign(a, b6);
      };
      const on = await load24(withMode('cat'));
      const offC = withMode('cat');
      offC.target.ami_same_bucket = Object.assign({}, offC.target.ami_same_bucket, { 'IFREE-NDX': (offC.target.ami_same_bucket['IFREE-NDX'] || []).filter(t => t !== 'MSFT') });
      const off = await load24(offC);
      const dN = (on.ndx - off.ndx), dC = (off.c - on.c);
      ok(on.ndx != null && off.ndx != null && dN > 1 && Math.abs(dN - dC) < 0.05 && Math.abs(on.c) < 0.05 && !on.carry.includes('MSFT') && off.carry.includes('MSFT')
         && /同じ扱いの [^）]*MSFT/.test(on.ndxRow) && !/MSFT/.test(off.ndxRow) && !!on.chip && !on.bad && !on.bad6
         && /NASDAQ100 に数える/.test(on.pft) && !/引き継ぎ|多い/.test(on.pft) && on.tot > 0 && off.tot > 0,
         '㉔ 実データ（正本・cat・入金20万）: NASDAQ100 の区分 ' + (off.ndx != null ? off.ndx.toFixed(1) : '?') + ' → ' + (on.ndx != null ? on.ndx.toFixed(1) : '?')
         + '%・個別株 ' + (off.c != null ? off.c.toFixed(1) : '?') + ' → ' + (on.c != null ? on.c.toFixed(1) : '?') + '%（MSFT ' + dN.toFixed(1) + '% が移る）・引き継ぎ ' + (on.carry.join('・') || 'なし')
         + '（外すと ' + off.carry.join('・') + '）・印「' + on.chip + '」・目標ポートフォリオの MSFT「' + on.pft.replace(/\s+/g, ' ').slice(-24) + '」・画面に「IFREE-NDX に数える」は無い');
      OVER = null;
    } else ok(true, '   （正本に ami_same_bucket の IFREE-NDX:[MSFT] が無いので ㉔ の実データの部分は飛ばす）');
  }
  // ㉕ 別枠＝比率の計算に入れない（2026-11-15 ユーザー明示指示「マイクロソフトとASMLはもう別枠として計算して」→ 選択「比率の計算から外す」・v9.9.223）
  {
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    const q25 = await pg.evaluate(() => {
      localStorage.clear();
      const mk = (ro, sb) => ({ asof: '2026-11-15', positions: [
          { ticker: 'IFREE-NDX', value_jpy: 300000, sleeve: '網' }, { ticker: 'XLK', value_jpy: 150000, sleeve: '網' },
          { ticker: 'SMH', value_jpy: 150000, sleeve: '網' }, { ticker: 'MSFT', value_jpy: 200000, sleeve: '城' },
          { ticker: 'ASML', value_jpy: 100000, sleeve: '城' }],
        target: { ami_net_pct: 100, ami_names: ['IFREE-NDX', 'XLK', 'SMH'], ami_weights: { 'IFREE-NDX': 80, XLK: 0, SMH: 20 },
          ami_funds: { 'IFREE-NDX': { name: 'iFreeNEXT NASDAQ100インデックス', short: 'iFreeNEXT NASDAQ100', index: 'NASDAQ100' } },
          ami_same_bucket: sb || { 'IFREE-NDX': ['XLK'] }, ...(ro ? { ratio_outside: ro } : {}) } });
      // 別枠が先: 区分に数える設定（MSFT→NASDAQ100・ASML→SMH）があっても数えない。小文字の名前も読む
      const on = ccfNetRows(null, mk(['msft', 'ASML'], { 'IFREE-NDX': ['XLK', 'MSFT'], SMH: ['ASML'] }));
      const off = ccfNetRows(null, mk(null));
      const I = on.rows.find(y => y.t === 'IFREE-NDX'), S = on.rows.find(y => y.t === 'SMH'), Io = off.rows.find(y => y.t === 'IFREE-NDX');
      const K = { tot: on.live.total, 'n:IFREE-NDX': { t: 80, now: I.pos }, 'n:SMH': { t: 20, now: S.pos }, c: { t: 0, now: on.live.c } };
      const cb = ccfCatBudget(K, 300000);
      localStorage.setItem('ccf:seats', JSON.stringify({ seats: ['CW', 'MSFT', 'LRCX'], at: '2026-11-01T00:00:00Z' }));
      const ban = ccfSeatBannerHTML(['CW', 'LRCX', 'KLAC'], { pos: { MSFT: 22.2 }, castlePct: 0, out: { MSFT: true } });
      localStorage.removeItem('ccf:seats');
      const txt = h => { const d = document.createElement('div'); d.innerHTML = h; return d.innerText || d.textContent; };
      return { tot: on.live.total, totAll: on.live.totalAll, out: on.live.out, outW: on.live.outW, c: on.live.c, n: on.live.n,
        nI: I.pos, nS: S.pos, parts: I.alParts.map(p => p.t), msOut: !!on.live.byT.MSFT.out, msW: on.live.byT.MSFT.w,
        msCin: on.live.byT.MSFT.cin || null, asCin: on.live.byT.ASML.cin || null,
        offTot: off.live.total, offTotAll: off.live.totalAll, offOut: off.live.out, offC: off.live.c, offI: Io.pos,
        bI: cb['n:IFREE-NDX'].b, bS: cb['n:SMH'].b, bC: cb.c.b, ban: txt(ban) };
    });
    const r1 = v => Math.round(v * 100) / 100;
    ok(q25.tot === 600000 && q25.totAll === 900000 && q25.out.join(',') === 'MSFT,ASML' && r1(q25.outW) === 33.33 && r1(q25.c) === 0 && r1(q25.n) === 100
       && r1(q25.nI) === 75 && r1(q25.nS) === 25 && q25.parts.join(',') === 'XLK' && q25.msOut && r1(q25.msW) === 22.22 && !q25.msCin && !q25.asCin,
       '㉕ 合成: 別枠（MSFT・ASML）を除いた合計 ' + q25.tot + '（総資産 ' + q25.totAll + '）・NASDAQ100 ' + r1(q25.nI) + '%・SMH ' + r1(q25.nS) + '%・個別株 ' + r1(q25.c)
       + '%・MSFT は総資産の ' + r1(q25.msW) + '%・区分に数える設定（MSFT→NASDAQ100・ASML→SMH）があっても数えない');
    ok(q25.offTot === 900000 && q25.offTotAll === 900000 && q25.offOut.length === 0 && r1(q25.offC) === 33.33 && r1(q25.offI) === 50,
       '   設定が無ければ従来どおり（合計 ' + q25.offTot + '・個別株 ' + r1(q25.offC) + '%・NASDAQ100 ' + r1(q25.offI) + '%）');
    // 入金30万: 分母は別枠を除いた 60万＋30万＝90万 → NASDAQ100 目標72万−今45万＝27万・SMH 18万−15万＝3万（合計＝入金ちょうど）
    ok(q25.bI === 270000 && q25.bS === 30000 && q25.bC === 0, `   区分の取り分（入金30万）: NASDAQ100 ¥${q25.bI}・SMH ¥${q25.bS}・個別株 ¥${q25.bC}＝別枠を除いた合計で割る`);
    ok(/出 MSFT（総資産の 22\.2%→売らずに持ち続ける・別枠＝比率の計算に入れない）/.test(q25.ban) && /別枠の社〔MSFT〕は比率の計算に入れないまま/.test(q25.ban) && !/MSFT（保有 22\.2%→売らずに引き継ぐ/.test(q25.ban),
       '   席の入れ替わりの帯: 別枠の社は「' + ((q25.ban.match(/出 MSFT（[^）]*）/) || [''])[0]) + '」');
    const RO = (base.target || {}).ratio_outside;
    if (Array.isArray(RO) && RO.length) {
      const ROU = RO.map(t => String(t).toUpperCase());
      const load25 = async (over) => {
        OVER = over;
        await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
        await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
          localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
        await pg.reload(); await pg.waitForTimeout(1500);
        await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
        await pg.evaluate(() => { localStorage.setItem('pf:monthly_total', '200000'); showPage(5); }); await pg.waitForTimeout(3200);
        const a = await pg.evaluate((K) => {
          const C = window.__ccfCat || {}, txt = ((document.querySelector('#pg5') || {}).innerText || '');
          const orow = ((document.querySelector('#pg5 .catrow[data-cat="outside"]') || {}).innerText || '');
          return { ndx: C[K] ? C[K].now : null, smh: C['n:SMH'] ? C['n:SMH'].now : null, c: C.c ? C.c.now : null,
            sum: (window.ccfCatKeys ? window.ccfCatKeys(C) : []).reduce((s, k) => s + (+C[k].now || 0), 0),
            carry: (window.__ccfCarry || []).map(x => x.t), outs: (window.__ccfOutside || []).map(x => x.t), outW: C._out ? C._out.now : null,
            orow, sec: /⊘ 別枠（比率の計算に入れない・売らずに持ち続ける）/.test(txt), note: /区分の「今」は別枠を除いた合計に対する%/.test(txt),
            chip: (txt.match(/◆保有\d+%・別枠/g) || []).length, cinChip: /◆保有\d+%・(NASDAQ100|SMH) に数える/.test(txt),
            tot: +((txt.match(/合計 約?¥([\d,]+)/) || [0, '0'])[1]).replace(/,/g, '') };
        }, NDXK);
        await pg.evaluate(() => showPage(6)); await pg.waitForTimeout(3000);
        const b6 = await pg.evaluate(ts => { const g = t => { const e = document.querySelector('#pftCard [data-k="c:' + t + '"]'); return e ? e.innerText.replace(/\s+/g, ' ') : ''; };
          const n = document.querySelector('#pftCard .pft-outnote'); return { pft: ts.map(g), note: n ? n.innerText : '' }; }, ROU);
        return Object.assign(a, b6);
      };
      const on = await load25(withMode('cat'));
      const offC = withMode('cat'); delete offC.target.ratio_outside;
      const off = await load25(offC);
      ok(on.ndx != null && off.ndx != null && on.ndx > off.ndx && Math.abs(on.c) < 0.05 && off.c > 1 && Math.abs(on.sum - 100) < 0.05 && Math.abs(off.sum - 100) < 0.05
         && Math.abs(off.c - on.outW) < 0.05 && ROU.every(t => on.outs.includes(t) && !on.carry.includes(t) && off.carry.includes(t)) && !off.outs.length,
         '㉕ 実データ（正本・cat・入金20万）: NASDAQ100 の区分 ' + (off.ndx != null ? off.ndx.toFixed(1) : '?') + ' → ' + (on.ndx != null ? on.ndx.toFixed(1) : '?')
         + '%・SMH ' + (off.smh != null ? off.smh.toFixed(1) : '?') + ' → ' + (on.smh != null ? on.smh.toFixed(1) : '?') + '%・個別株 ' + (off.c != null ? off.c.toFixed(1) : '?') + ' → ' + (on.c != null ? on.c.toFixed(1) : '?')
         + '%（区分の合計はどちらも100%）・別枠 ' + on.outs.join('・') + ' は総資産の ' + (on.outW != null ? on.outW.toFixed(1) : '?') + '%（外すと引き継ぎ ' + off.carry.join('・') + '）');
      ok(ROU.every(t => on.orow.includes(t)) && /総資産の[\d.]+%・売らない・新規なし/.test(on.orow) && on.sec && on.note && on.chip >= 1 && !on.cinChip
         && on.pft.every(x => /別枠/.test(x) && /総資産の [\d.]+%/.test(x) && !/引き継ぎ|多い|あと/.test(x)) && ROU.every(t => on.note.includes(t))
         && !off.orow && !off.sec && !off.note && on.tot > 0 && off.tot > 0,
         '   表示: 区分の表「' + on.orow.replace(/\s+/g, ' ') + '」・個別株の節の「⊘ 別枠」・印「・別枠」' + on.chip + '件・目標ポートフォリオ「' + (on.pft[0] || '').slice(-26) + '」・設定を外すと出ない');
      OVER = null;
    } else ok(true, '   （正本に target.ratio_outside が無いので ㉕ の実データの部分は飛ばす）');
  }
  await pg.evaluate(() => localStorage.removeItem('pf:monthly_total'));
  // ㉕ 実データ（2027-01-01 ユーザー明示指示「子供NISAとIDECOは…別にして」→「比率のみいれるに変更して」）:
  //   auto_separate_deposit＝true なら、入金額を全部注文書で配り、iDeCo・こどもNISA は区分の比率にだけ数える
  if (base.target && base.target.ideco && base.target.kodomo_nisa) {
    const sepO = withMode('cat', true); sepO.target.ideco.start = '2000-01'; sepO.target.kodomo_nisa.start = '2000-01'; if (sepO.target.nisa) sepO.target.nisa.monthly_from = '2000-01';
    OVER = sepO;
    await pg.goto('http://localhost:' + PORT + '/index.html'); await pg.waitForTimeout(600);
    await pg.evaluate(stt => { localStorage.clear(); for (const k in stt.data) localStorage.setItem(k, stt.data[k]);
      localStorage.setItem('ccf:stateSavedAt', stt.savedAt); }, ST);
    await pg.reload(); await pg.waitForTimeout(1500);
    await pg.evaluate(() => ccfImportAllPacks()); await pg.waitForTimeout(1800);
    await pg.evaluate(() => { localStorage.setItem('pf:monthly_total', '500000'); showPage(5); }); await pg.waitForTimeout(3200);
    const rs = await pg.evaluate(() => {
      const box = [...document.querySelectorAll('#pg5 div')].find(d => /📋 今月の注文書/.test(d.innerText) && /合計 約/.test(d.innerText) && d.innerText.length < 8000);
      const t = box ? box.innerText : '', m = t.match(/合計 約¥([\d,]+)/), rr = t.match(/残り¥([\d,]+)/);
      const C = window.__ccfCat || null, pl = C ? ccfPreList(C.pre) : [];
      return { tot: m ? +m[1].replace(/,/g, '') : null, rest: rr ? +rr[1].replace(/,/g, '') : 0, pre: pl.reduce((a, x) => a + (+x.jpy), 0),
        oa: ccfOrderAmt(), note: [...document.querySelectorAll('#pg5 .auto-note')].map(e => e.innerText).join(' ／ ') };
    });
    const IAs = (base.target.ideco.members || []).reduce((a, x) => a + (+x.jpy || 0), 0), KAs = base.target.kodomo_nisa.bucket ? (base.target.kodomo_nisa.members || []).reduce((a, x) => a + (+x.jpy || 0), 0) : 0;
    ok(rs.oa === 500000 && rs.tot != null && rs.tot + rs.rest <= 500000 && rs.tot + rs.rest >= 500000 - 300 && rs.pre === IAs + KAs && /入金額とは別/.test(rs.note),
       '㉕ 実データ・入金額とは別: 入金 ¥500,000 → 注文書の合計 ¥' + (rs.tot || 0).toLocaleString() + '（入金額から引かない）・区分に数えた分 ¥' + rs.pre.toLocaleString() + '（iDeCo＋こどもNISA）・案内「入金額とは別」');
    OVER = null;
  }
  await b.close(); srv.close();
  console.log(ng ? '\n✗ ' + ng + '件 失敗' : '\n✓ 全項目 通過');
  process.exit(ng ? 1 : 0);
})();
