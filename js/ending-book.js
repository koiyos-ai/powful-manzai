/* =========================================================================
   漫才の頂き ─ エンディング図鑑(04_STORY §3.1・2026-12-26ユーザー決定)
   セピアの一枚絵で流すエンディング12本の一覧。見たもの(pm_meta.endings)は、タップで絵と文章を見返せる。
   まだのものは「???」だけで、ヒントは出さない(コンボ図鑑と同じ決まり)。美咲との正史エンドは入れない。
   絵と文章は、ゲームで流すものと同じ台本(data/scripts.json の 終-xx の still と steps)から出す。

   EndingBook.count()        {got, all}
   EndingBook.open()         図鑑を今の画面の上に重ねて出す     … タイトル画面の「システム」・ステータス・結果画面
   EndingBook.pics(ids, 新)  絵と名前を横に並べたHTML(新=はじめて見たID。「NEW」を付ける)  … 結果画面
   ========================================================================= */
(function(root){
  "use strict";
  // 図鑑に並ぶ順 [台本ID, 名前]。中身と条件の正本は 04 §3.4。絵は台本の still から取るので、ここには書かない
  const LIST = [
    ["終-01", "引退"], ["終-06", "大物MC"], ["終-07", "唯一無二"], ["終-08", "二刀流"], ["終-04", "王道スター"], ["終-09", "名脇役"],
    ["終-10", "養成所講師"], ["終-11", "カルト人気"], ["終-05", "バラエティ"], ["終-02", "小倉"], ["終-03", "新橋"], ["終-12", "解散"],
  ];
  const read = k => { try{ return JSON.parse(localStorage.getItem(k) || "null") || {}; }catch(e){ return {}; } };
  const seen = () => read("pm_meta").endings || {};
  const nameOf = id => (LIST.find(x => x[0] === id) || [])[1] || "";
  function count(){ const s = seen(); return {got: LIST.filter(x => s[x[0]]).length, all: LIST.length}; }

  // 台本のデータ: 育成の画面では読み込み済みのものを使い、タイトル画面では図鑑を開いたときに読む
  let loading = null;
  const loaded = () => typeof SCRIPTS_DATA !== "undefined" ? SCRIPTS_DATA : null;
  const scripts = () => loaded() ? Promise.resolve(loaded()) : (loading = loading || fetch("data/scripts.json").then(r => r.json()).catch(() => { loading = null; return {}; }));

  const CSS = `
  #ending-book,#ending-view{font-family:'DotGothic16',"Hiragino Maru Gothic ProN","Yu Gothic UI",sans-serif;font-weight:400;}
  #ending-book{position:fixed;inset:0;z-index:60;background:rgba(8,12,34,.74);display:flex;align-items:center;justify-content:center;padding:20px;color:#16234f;}
  #ending-book .eb-box{zoom:var(--z,1);width:100%;max-width:360px;max-height:calc(88vh / var(--z,1));max-height:calc(88dvh / var(--z,1));display:flex;flex-direction:column;background:#fff8e6;border:5px solid #16234f;border-radius:22px;
    box-shadow:0 8px 0 #16234f,0 12px 22px rgba(0,0,0,.45);padding:16px 14px 18px;text-align:center;}
  #ending-book h2{font-size:21px;margin:0 0 2px;color:#16234f;}
  #ending-book .eb-num{font-size:13px;margin:0 0 8px;}
  #ending-book .eb-list{flex:1 1 auto;min-height:0;overflow-y:auto;-webkit-overflow-scrolling:touch;display:grid;grid-template-columns:1fr 1fr;gap:9px 10px;padding:0 3px 3px;}
  .eb-c{position:relative;display:block;min-width:0;padding:0;border:0;background:none;font:inherit;font-size:13px;line-height:1.5;color:#16234f;text-align:center;}
  #ending-book button.eb-c{cursor:pointer;}
  #ending-book button.eb-c:active .eb-p{transform:translateY(2px);box-shadow:none;}
  .eb-p{display:flex;align-items:center;justify-content:center;aspect-ratio:316/178;background:#3a2a1c center/100% 100% no-repeat;border:2.5px solid #16234f;border-radius:7px;
    box-shadow:0 2px 0 #16234f;image-rendering:pixelated;margin-bottom:3px;color:#8f7657;font-size:22px;}
  .eb-c.q .eb-p{box-shadow:none;}
  .eb-new{position:absolute;top:-6px;left:-5px;z-index:1;background:#ff5252;color:#fff;font-size:10px;line-height:1.5;border:2px solid #16234f;border-radius:6px;padding:0 5px;transform:rotate(-8deg);}
  .eb-row{display:flex;justify-content:center;gap:8px;}
  .eb-row .eb-c{width:31.5%;font-size:12px;}
  .eb-row .eb-p{border-width:2px;border-radius:6px;}
  .eb-close{flex:none;align-self:center;font-family:inherit;font-weight:900;font-size:17px;color:#fff;background:linear-gradient(180deg,#ff8a7a,#ff4d4d);
    border:4px solid #16234f;border-radius:999px;padding:9px 34px;margin-top:12px;box-shadow:0 5px 0 #16234f;cursor:pointer;}
  .eb-close:active{transform:translateY(4px);box-shadow:0 1px 0 #16234f;}
  /* 見返し: 流れたときと同じ並び(上にセピアの絵・下に文章)。文章は最初から全部出す */
  #ending-view{position:fixed;inset:0;z-index:61;background:#0b0705;display:flex;flex-direction:column;align-items:center;box-sizing:border-box;
    padding:max(4dvh,env(safe-area-inset-top)) 0 calc(16px + env(safe-area-inset-bottom));}
  #ending-view .ev-img{flex:none;width:min(100%,82dvh);aspect-ratio:316/178;background:center/100% 100% no-repeat;image-rendering:pixelated;}
  #ending-view .ev-log{flex:1;min-height:0;width:min(100%,82dvh);box-sizing:border-box;overflow-y:auto;-webkit-overflow-scrolling:touch;padding:calc(16*var(--k,1px)) calc(18*var(--k,1px)) calc(10*var(--k,1px));
    font-weight:800;font-size:calc(13*var(--k,1px));line-height:1.6;color:#f3e2c4;text-align:left;}
  #ending-view .ev-log p{margin:0 0 calc(7*var(--k,1px));}
  #ending-view .ev-log b{color:#e9a95c;font-weight:inherit;}
  #ending-view .ev-log i{font-style:normal;white-space:nowrap;}`;
  function addCss(){ if(document.getElementById("ending-book-css")) return; const st = document.createElement("style"); st.id = "ending-book-css"; st.textContent = CSS; document.head.appendChild(st); }

  const esc = t => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  // 台本の文章。主人公の名前と、その台本で話す人の名前に色を付け、「MIグランプリ」の「MI」は途中で折り返さない(流れたときと同じ)
  function lines(steps){
    const me = esc((read("pm_flags").vars || {}).playerName || "主人公");
    const say = steps.filter(x => typeof x.text === "string"), who = [...new Set(["{player}", ...say.map(x => x.say).filter(Boolean)])];
    const re = new RegExp(who.map(n => n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + "|MI(?=グランプリ)", "g");
    const deco = t => esc(t.replace(/[《》]/g, "")).replace(re, m => m === "MI" ? "<i>MI</i>" : `<b>${m === "{player}" ? me : m}</b>`);
    return say.map(x => `<p>${x.say ? deco(x.say) : ""}${deco(x.text)}</p>`).join("");
  }
  const cell = (id, tag, isNew) => `<${tag} class="eb-c" data-id="${id}">${isNew ? '<span class="eb-new">NEW</span>' : ""}<span class="eb-p"></span>${nameOf(id)}</${tag}>`;
  // 絵を入れる(データが届いてから)
  function paint(box, data){ box.querySelectorAll(".eb-c[data-id]").forEach(c => { const s = data[c.dataset.id]; if(s && s.still) c.querySelector(".eb-p").style.backgroundImage = `url("${s.still}")`; }); }

  function pics(ids, fresh){
    addCss();
    const d = document.createElement("div");
    d.innerHTML = `<div class="eb-row">${ids.map(id => cell(id, "span", (fresh || []).includes(id))).join("")}</div>`;
    paint(d, loaded() || {});
    return d.innerHTML;
  }
  function view(id){
    scripts().then(data => {
      const s = data[id]; if(!s || document.getElementById("ending-view")) return;
      const v = document.createElement("div"); v.id = "ending-view";
      v.innerHTML = `<div class="ev-img"></div><div class="ev-log">${lines(s.steps || [])}</div><button type="button" class="eb-close">とじる</button>`;
      if(s.still) v.querySelector(".ev-img").style.backgroundImage = `url("${s.still}")`;
      v.querySelector("button").addEventListener("click", () => v.remove());
      document.body.appendChild(v);
    });
  }
  function open(){
    if(document.getElementById("ending-book")) return;
    addCss();
    const s = seen(), c = count(), d = document.createElement("div"); d.id = "ending-book";
    d.innerHTML = `<div class="eb-box"><h2>エンディング図鑑</h2><p class="eb-num">見たエンディング <b>${c.got} / ${c.all}</b></p>
      <div class="eb-list">${LIST.map(x => s[x[0]] ? cell(x[0], "button") : `<div class="eb-c q"><span class="eb-p">???</span>&nbsp;</div>`).join("")}</div>
      <button type="button" class="eb-close">とじる</button></div>`;
    d.addEventListener("click", e => {
      const b = e.target.closest("button"); if(!b) return;
      if(b.dataset.id) view(b.dataset.id); else d.remove();
    });
    document.body.appendChild(d);
    if(c.got) scripts().then(data => paint(d, data));
  }

  root.EndingBook = {LIST, count, open, pics};
})(window);
