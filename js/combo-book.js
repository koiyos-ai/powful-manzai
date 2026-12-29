/* =========================================================================
   パワフル漫才 ─ コンボ図鑑(03_NETA §3.6・2026-12-24ユーザー決定)
   名前が開いているかどうか(pm_meta.combos)を見て、未発見は「???」にする。判定と加点(js/combos.js)には関わらない。
   名前を開くのは育成側の発見イベントだけ(js/story.js の comboFind)。

   ComboBook.label(名前)   表示する名前(未発見は「???」)     … ネタ構成のチップ・舞台のバナー・舞台の結果
   ComboBook.open()        図鑑を今の画面の上に重ねて出す        … ネタ構成・ステータス
   ComboBook.count()       {got, all}
   ComboBook.sort(名前たち) 難しい順(役満→中→小)に並べる
   ComboBook.feel(名前)    発見イベントの言い回し(「教科書みたい」「ど真ん中って感じ」)
   ========================================================================= */
(function(root){
  "use strict";
  // [段, 名前, 組み方]。組み方の {種別:性質} は色つきの札、ほかはそのままの文字(条件の正本は 03 §3.5.3〜3.5.5)
  const LIST = [
    ["小", "あるあるネタ", "{フリ:日常}→{ボケ:あるある}"],
    ["小", "熱弁", "{フリ:持論}→{ボケ:誇張}"],
    ["小", "肩透かし", "{フリ:説明}→{ボケ:裏切り}"],
    ["小", "ど真ん中", "{ボケ:あるある}→{ツッコミ:直球}"],
    ["小", "一刀両断", "{ボケ:誇張}→{ツッコミ:直球}"],
    ["小", "柳に風", "{ボケ:裏切り}→{ツッコミ:スカシ}"],
    ["小", "言い得て妙", "{ボケ:誇張}→{ツッコミ:例え}"],
    ["小", "あるあるノリ", "{ボケ:あるある}→{ツッコミ:ノリ}"],
    ["小", "悪乗り", "{ボケ:動き}→{ツッコミ:ノリ}"],
    ["小", "天丼", "威力も性質も同じ{ボケ:}2つ"],
    ["小", "先手必勝", "{ツカミ:ギャグ}→{ボケ:}"],
    ["小", "伏線回収", "{フリ:説明}＋{オチ:回収}"],
    ["小", "二段オチ", "{ボケ:裏切り}＋{オチ:裏切り}"],
    ["小", "緩急", "{フリ:}→{ボケ:}威力の差が5以上"],
    ["中", "教科書", "{フリ:日常}→{ボケ:あるある}→{ツッコミ:直球}"],
    ["中", "起承転結", "{フリ:説明}＋{ボケ:}＋{ボケ:裏切り}＋{オチ:回収}この順番で"],
    ["中", "波状攻撃", "{ボケ:誇張}→{ツッコミ:直球}を2組"],
    ["中", "マシンガン", "{ボケ:}→{ボケ:}→{ボケ:}→{ボケ:}"],
    ["中", "熱演", "コントで{ボケ:動き}2つ＋{ツッコミ:ノリ}2つ"],
    ["中", "伏線過多", "{フリ:説明}2つ＋{オチ:回収}"],
    ["中", "名人芸", "しゃべくりで{ツッコミ:例え}＋{ツッコミ:スカシ}"],
    ["中", "掛け合い", "{ボケ:}と{ツッコミ:}を交互に4つ続ける"],
    ["中", "七変化", "性質のちがう{ボケ:}4種類"],
    ["役満", "尻上がり", "1番から9番まで、威力がずっと上がっていく"],
    ["役満", "本格しゃべくり", "しゃべくりで、2〜8番を{フリ:日常}{フリ:説明}{ボケ:あるある}{ボケ:誇張}{ツッコミ:直球}{ツッコミ:ノリ}だけで組む(トークB以上)"],
    ["役満", "演技派コント", "コントで、2〜8番を{フリ:説明}{フリ:持論}{ボケ:動き}{ボケ:あるある}{ツッコミ:ノリ}{ツッコミ:スカシ}だけで組む(演技B以上)"],
    ["役満", "奇想天外", "2〜8番を{フリ:妄想}{フリ:持論}{ボケ:ひねり}{ボケ:裏切り}{ツッコミ:例え}{ツッコミ:スカシ}だけで組む(大喜利B以上)"],
  ];
  // 発見イベントで「◯◯みたい」と言う名前。ほかは「◯◯って感じ」(2026-12-24ユーザー指示: 教科書=みたい / ど真ん中=って感じ)
  const MITAI = ["天丼", "教科書", "波状攻撃", "マシンガン", "名人芸", "七変化"];
  const TIERS = ["役満", "中", "小"];
  const COLOR = {"ツカミ": "#8e4fd0", "フリ": "#1f7fc0", "ボケ": "#c98a00", "ツッコミ": "#c0392b", "オチ": "#2a8f4a"};

  // まだ名前の開いていないコンボ。k は段(小・中・役満)かコンボの名前
  function hidden(k){ const m = known(); return LIST.filter(c => (c[0] === k || c[1] === k) && !m[c[1]]).map(c => c[1]); }
  function known(){ try{ const m = JSON.parse(localStorage.getItem("pm_meta") || "null"); return (m && m.combos) || {}; }catch(e){ return {}; } }
  const label = name => known()[name] ? name : "???";
  const at = name => LIST.findIndex(x => x[1] === name);
  const feel = name => name + (MITAI.includes(name) ? "みたい" : "って感じ");
  const sort = names => names.filter(n => at(n) >= 0).sort((a, b) => TIERS.indexOf(LIST[at(a)][0]) - TIERS.indexOf(LIST[at(b)][0]) || at(a) - at(b));
  function count(){ const k = known(); return {got: LIST.filter(x => k[x[1]]).length, all: LIST.length}; }

  const CSS = `
  #combo-book{position:fixed;inset:0;z-index:60;background:rgba(8,12,34,.74);display:flex;align-items:center;justify-content:center;padding:20px;
    font-family:'DotGothic16',"Hiragino Maru Gothic ProN","Yu Gothic UI",sans-serif;color:#16234f;}
  #combo-book .cb-box{zoom:var(--z,1);width:100%;max-width:360px;max-height:calc(88vh / var(--z,1));max-height:calc(88dvh / var(--z,1));display:flex;flex-direction:column;background:#fff8e6;border:5px solid #16234f;border-radius:22px;
    box-shadow:0 8px 0 #16234f,0 12px 22px rgba(0,0,0,.45);padding:16px 14px 18px;text-align:center;}
  #combo-book h2{font-size:21px;margin:0 0 2px;color:#16234f;}
  #combo-book .cb-num{font-size:13px;margin:0;}
  #combo-book .cb-note{font-size:11px;color:#5a6aa8;margin:3px 0 6px;}
  #combo-book .cb-list{flex:1 1 auto;min-height:0;overflow-y:auto;-webkit-overflow-scrolling:touch;text-align:left;padding-right:4px;}
  #combo-book h3{font-size:12px;color:#fff;border-radius:6px;padding:3px 10px;margin:8px 0 3px;display:flex;justify-content:space-between;}
  #combo-book .cb-r{padding:5px 2px;border-bottom:2px dotted #cbd3ea;}
  #combo-book .cb-n{font-size:15px;}
  #combo-book .cb-r.q .cb-n{color:#a3abcb;}
  #combo-book .cb-h{font-size:11px;color:#5a6aa8;line-height:1.9;margin-top:1px;}
  #combo-book .cb-t{color:#fff;border-radius:4px;padding:1px 6px;margin:0 2px;white-space:nowrap;}
  #combo-book button{flex:none;align-self:center;font-family:inherit;font-weight:900;font-size:17px;color:#fff;background:linear-gradient(180deg,#ff8a7a,#ff4d4d);
    border:4px solid #16234f;border-radius:999px;padding:9px 34px;margin-top:12px;box-shadow:0 5px 0 #16234f;cursor:pointer;}
  #combo-book button:active{transform:translateY(4px);box-shadow:0 1px 0 #16234f;}`;
  const how = s => s.replace(/\{([^:{}]+):([^{}]*)\}/g, (m, k, t) => `<span class="cb-t" style="background:${COLOR[k]}">${t}${k}</span>`);

  function open(){
    if(document.getElementById("combo-book")) return;
    if(!document.getElementById("combo-book-css")){ const st = document.createElement("style"); st.id = "combo-book-css"; st.textContent = CSS; document.head.appendChild(st); }
    const k = known(), c = count(), BG = {"小": "#4f9a1f", "中": "#d99400", "役満": "#e85a1c"};
    const list = ["小", "中", "役満"].map(t => {
      const rows = LIST.filter(x => x[0] === t);
      return `<h3 style="background:${BG[t]}"><span>${t === "役満" ? t : t + "コンボ"}</span><span>${rows.filter(x => k[x[1]]).length} / ${rows.length}</span></h3>` +
        rows.map(x => k[x[1]] ? `<div class="cb-r"><div class="cb-n">${x[1]}</div><div class="cb-h">${how(x[2])}</div></div>`
                              : `<div class="cb-r q"><div class="cb-n">???</div></div>`).join("");
    }).join("");
    const d = document.createElement("div"); d.id = "combo-book";
    d.innerHTML = `<div class="cb-box"><h2>コンボ図鑑</h2><p class="cb-num">見つけたコンボ <b>${c.got} / ${c.all}</b></p>
      ${c.got ? `<p class="cb-note">→ は続けて並べる　＋ は離れていてもよい</p>` : ""}<div class="cb-list">${list}</div><button type="button">とじる</button></div>`;
    d.querySelector("button").addEventListener("click", () => d.remove());
    document.body.appendChild(d);
  }

  const api = {LIST, hidden, label, feel, sort, count, open, MITAI};
  root.ComboBook = api;
  if(typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
