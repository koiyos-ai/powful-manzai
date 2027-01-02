/* 表情とポーズ決め(face-editor.html): 台本 → ページ(台詞1つ=1ページ)。
   選択肢・抽選・条件の先もたどって、各ページの立ち絵の並びと背景を出す(js/scenario.js と同じ流れ)。
   編集ページと、下書きを作る・調べる道具(node)の両方から使う。

   ページの番号(key)。記録は「台本ID|key」で引く。台本の step の番号は変えずに、間を足せる
     12      step 12 の台詞          12t0    step 12 の then の0番目の台詞
     12b     step 12 の前に足した間   12a     step 12 の直後に足した間(12t0b・12t0a も同じ) */
"use strict";
(function(root){
const KEY = /^(\d+)(?:t(\d+))?([ab])?$/;
const MA_TEXT = {1:"《・・・》", 2:"《・・・・・・》"};   // 間の長さ(1文字0.3秒。1=台本の【間】と同じ)

// 続きの場面の台本(頭に場所と立ち絵が無い)は、前の台本が終わったときの場面から始める。
// ゲームでは playStory の2本目から前の場面を引き継ぐ(S-10の締め・S-14の各ルート)か、1本につないで流す(S-23/S-25/S-26 ほか)
function contOf(id){
  if(id==="S-10-win" || id==="S-10-lose") return "S-10-J-ann";
  if(id==="S-10-J-ann" || id==="S-10-J-lose") return "S-10-J";
  if(id==="S-10-end") return "S-10-win";
  if(id==="S-28-win" || id==="S-28-lose") return "S-28";
  if(/^日-47-/.test(id)) return "日-47";
  if(id==="12-ren") return "12-2";
  if(id==="S-29-C-call" || id==="S-29-C-end") return "S-29-C";
  if(/^S-14-/.test(id)) return "S-14";
  if(id==="S-06C") return "S-06A";
  if(/^S-23-(J|3)-/.test(id) || id==="S-23-4") return "S-23-1";
  if(/^S-23-R-[34]/.test(id)) return "S-23-R-1";
  if(/^S-25-duo-/.test(id)) return "S-25-1";
  if(id==="S-25-2") return "S-25-duo-new";
  if(/^S-25-(read|r[23])-/.test(id)) return "S-25-2";
  if(/^S-26-(pass|fail|r[23])/.test(id)) return "S-26-2";
  return null;
}
const clone = o => JSON.parse(JSON.stringify(o));
const drop = (vis, id) => Object.keys(vis).forEach(p => { if(vis[p].id===id) delete vis[p]; });
const put = (vis, id, face, pos) => { drop(vis, id); vis[pos||"C"] = {id, face:face||"base"}; };

// then(台詞の直後に続く小さな step)と、記録で足した間を、1本の並びに開く
function flat(steps, rec){
  const out = [], ma = (key, step) => { const r = rec && rec(key); if(r && r.ma) out.push({key, s:{say:"", text:MA_TEXT[r.ma]||MA_TEXT[1]}, ma:r.ma, step}); };
  const one = (s, key, step) => {
    if(s.say!==undefined) ma(key+"b", step);
    out.push({key, s, step});
    if(s.say!==undefined) ma(key+"a", step);
    (s.then||[]).forEach((t,k) => one(t, key+"t"+k, step));
  };
  steps.forEach((s,i) => one(s, String(i), i));
  return out;
}
// 1つの step を画面の状態に当てる(台詞の前に起きることも)
function apply(st, s){
  if(s.scene){
    if(s.scene.bg) st.bg = s.scene.bg;
    [].concat(s.scene.hide||[]).forEach(h => { if(h==="all") st.vis = {}; else drop(st.vis, h); });
    (s.scene.show||[]).forEach(x => put(st.vis, x[0], x[2], x[1]));
  }
  if(s.panel!==undefined) st.panel = s.panel;
  if(s.phone!==undefined){
    if(st.phone) drop(st.vis, st.phone.chara);
    st.phone = s.phone;
    if(s.phone) put(st.vis, s.phone.chara, s.phone.face, "R");
  }
  if(s.bg!==undefined) st.bg = s.bg;
  else if(s.chara!==undefined) put(st.vis, s.chara, s.face, s.pos);
  else if(s.hide!==undefined){ if(s.hide==="all") st.vis = {}; else drop(st.vis, s.hide); }
  if(s.faces) Object.values(st.vis).forEach(v => { if(s.faces[v.id]!==undefined) v.face = s.faces[v.id]||"base"; });   // ゲームの onFaces と同じ(次の記録まで続く)
}
// 記録した背景と配置を画面の状態に当てる(ゲームの stageExtras・onPlace と同じ)。配置(人 → 横位置%)は、次に動かすか、人が出入りするまで続く。「このページだけ」の背景(bg1)は状態に残さない
const sigOf = vis => Object.keys(vis).sort().map(p => p+":"+vis[p].id).join();
function look(st, r){
  if(st.place && st.place.sig!==sigOf(st.vis)) st.place = null;
  const before = st.place ? st.place.map : null;
  if(r && r.bg && !r.bg1) st.bg = r.bg;
  if(r && r.place) st.place = Object.keys(r.place).length ? {map:r.place, sig:sigOf(st.vis)} : null;
  return before;
}
const START = () => ({vis:{}, bg:null, phone:null, panel:null, place:null});
function endState(scripts, id, rec){
  const par = contOf(id), st = par && scripts[par] ? endState(scripts, par, rec) : START(), mine = k => rec ? rec(k, id) : null;
  flat(scripts[id].steps||[], mine).forEach(x => { apply(st, x.s); if(x.s.say!==undefined) look(st, mine(x.key)); });
  st.phone = null; st.panel = null;
  return st;
}
/* rec(key, 台本ID) = そのページの記録(確定した表情・背景・間・キャラOFF・配置)。台本IDが無ければ id の台本。背景は、記録で変えたところから、次に台本か記録で変わるまで続く。
   ページ = {key, step, vis, bg(出る背景), sbg(台本の背景), own(このページで変えた背景), bg1(背景はこのページだけ), off(キャラOFF), place(人 → 横位置%)・place0(前から続いている配置)・ownPlace(このページで決めた配置), say, text, fx, pose, faces, phone, panel, who, ma, via(選択肢など), from(1つ前に出るページの key), n(台本の台詞の番号。間は「間」), sprites, pick(表情か腕を選べる人の数)} */
function pagesOf(scripts, chars, id, rec){
  const seq = flat(scripts[id].steps||[], rec), lab = {};
  seq.forEach((x,i) => { if(x.s.label!==undefined) lab[x.s.label] = i; });
  const par = contOf(id), init = par && scripts[par] ? endState(scripts, par, rec) : START();
  init.sbg = init.bg;
  const out = new Map(), stack = [{pc:0, st:init, via:""}];
  while(stack.length){
    let {pc, st, via} = stack.pop(); st = clone(st);
    let guard = 0;
    while(pc<seq.length && guard++<5000){
      const x = seq[pc], s = x.s, go = (t, v) => { if(lab[t]!==undefined) stack.push({pc:lab[t], st:clone(st), via:v}); };
      if(s.label!==undefined){ pc++; continue; }
      if(s.jump!==undefined){ if(lab[s.jump]===undefined) pc++; else pc = lab[s.jump]; continue; }
      if(s.roll!==undefined){ s.roll.slice().reverse().forEach((o,k) => go(o.goto, "くじの結果 "+(s.roll.length-k))); break; }
      if(s.choice!==undefined){ s.choice.slice().reverse().forEach(o => go(o.goto, "選択「"+o.label+"」")); break; }
      if(s.when!==undefined){ go(s.goto, "条件つき"); pc++; continue; }
      const b0 = st.bg; let sb = st.sbg;
      apply(st, s);
      if(s.bg!==undefined || (s.scene && s.scene.bg)) sb = st.sbg = st.bg;
      if(s.say!==undefined){
        if(out.has(pc)) break;
        const r = rec && rec(x.key), under = st.bg;   // under = このページで何もしないときの背景
        const place0 = look(st, r);
        out.set(pc, {key:x.key, step:x.step, vis:clone(st.vis), bg:(r&&r.bg)||st.bg, under, sbg:sb, own:(r&&r.bg)||"", bg1:!!(r&&r.bg&&r.bg1), off:!!(r&&r.off),
          place0, place:st.place?st.place.map:null, ownPlace:(r&&r.place)||null, say:s.say, text:s.text||"", fx:!!s.fx,
          pose:s.pose||{}, faces:s.faces||null, phone:st.phone, panel:st.panel, who:s.who||null, ma:x.ma||0, via, from:st.last||""});
        via = ""; st.last = x.key;
      }
      pc++;
    }
  }
  const pages = [...out.keys()].sort((a,b) => a-b).map(k => out.get(k));
  let n = 0;
  pages.forEach(p => {
    p.n = p.ma ? "間" : ++n;
    const sp = Object.values(p.vis).map(v => chars[v.id] && chars[v.id].sprite).filter(Boolean);
    p.sprites = sp.length;
    p.pick = sp.filter(s => (s.faces||[]).length || (s.poses||[]).length).length;   // 表情か腕を選べる人の数
  });
  return pages;
}
// 記録の保存名(データベースの文書の名前に使える文字だけ)
const docId = (sid, key) => "p-"+Array.from(new TextEncoder().encode(sid)).map(b => b.toString(16).padStart(2,"0")).join("")+"-"+key;
const isKey = k => KEY.test(k);
// {特殊能力} など、ゲームが中身を入れるだけの行(表情は前のページのまま)
const isAuto = p => /^\{[^}]+\}(が消えた!)?$/.test(p.text);
const api = {pagesOf, contOf, endState, docId, isKey, isAuto, MA_TEXT};
if(typeof module!=="undefined" && module.exports) module.exports = api; else root.FacePages = api;
})(typeof window!=="undefined" ? window : globalThis);
