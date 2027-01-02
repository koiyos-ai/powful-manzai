/* =========================================================================
   漫才の頂き ─ ヘルプ「遊び方」(01_SUCCESS §5.1.3・2027-01-02ユーザー決定)
   見出しを6つ並べ、タップするとその下に説明が開く。文章の正本は 01 §5.1.3(直すときは両方)。
   HowTo.open()  今の画面の上に重ねて出す … タイトル画面の「システム」・ステータス
   ========================================================================= */
(function(root){
  "use strict";
  // [見出し, [文 または [名前, 説明], …]]
  const PAGES = [
    ["目標", ["3年間でコンビを育て、MIグランプリの優勝を目指します。", "毎週、行動を1つ選びます。"]],
    ["週の行動", [
      ["ネタ合わせ", "相方との信頼度が上がり、発想力を得られます。"],
      ["インプット", "発想力を得られます。疲れていると、スランプになることがあります。"],
      ["バイト", "資金を得ます。毎月の第1週に、家賃15,000円が引き落とされます。"],
      ["遊び", "体力が少し回復します。いいことがあるかもしれません。"],
      ["休む", "体力が大きく回復します。"]]],
    ["いつでもできること", [
      ["ネタ作り", "発想力を使って、ネタのパーツを作ります。"],
      ["ネタ構成", "パーツを並べて、舞台でやるネタを組みます。"],
      ["腕を磨く", "発想力を使って、基礎能力を上げます。"],
      ["ミキサー", "使わないパーツ3枚を、新しい1枚に作り替えます。"]]],
    ["ネタの組み方", ["パーツの数字(威力)が大きいほどウケやすく、叩くのは難しくなります。", "並び方がかみ合うと、コンボになります。見つけたコンボは図鑑に残ります。"]],
    ["本番", ["札が丸に重なったときに、画面を叩きます。どこを叩いても大丈夫です。", "うまく叩くと会場が温まり、もっとウケやすくなります。",
      "札ごとの叩き方は、本番前の「叩き方」で見られます。音が合わないときは「音ズレ調整」を使ってください。"]],
    ["出番と賞レース", ["劇場の出番は、およそ8週ごとです。ウケると、人気・発想力・出演料が増えます。", "人気が高いほど、会場が温まった状態で始まります。", "MIグランプリは9月末に始まり、決勝は12月24日です。"]],
  ];
  const CSS = `
  #howto{position:fixed;inset:0;z-index:60;background:rgba(8,12,34,.74);display:flex;align-items:center;justify-content:center;padding:20px;color:#16234f;
    font-family:'DotGothic16',"Hiragino Maru Gothic ProN","Yu Gothic UI",sans-serif;font-weight:400;}
  #howto .ht-box{zoom:var(--z,1);width:100%;max-width:360px;max-height:calc(88vh / var(--z,1));max-height:calc(88dvh / var(--z,1));display:flex;flex-direction:column;background:#fff8e6;border:5px solid #16234f;border-radius:22px;
    box-shadow:0 8px 0 #16234f,0 12px 22px rgba(0,0,0,.45);padding:16px 14px 18px;}
  #howto h2{flex:none;font-size:21px;margin:0 0 10px;color:#16234f;text-align:center;}
  #howto .ht-list{flex:0 1 auto;min-height:0;overflow-y:auto;-webkit-overflow-scrolling:touch;display:flex;flex-direction:column;gap:8px;padding:0 3px 4px;}
  #howto section{flex:none;background:#fff;border:3px solid #16234f;border-radius:12px;box-shadow:0 3px 0 #16234f;overflow:hidden;}
  #howto .ht-h{display:flex;justify-content:space-between;align-items:center;width:100%;min-height:44px;padding:8px 12px;border:0;background:#fff;font:inherit;font-size:16px;color:#16234f;text-align:left;cursor:pointer;}
  #howto .ht-h::after{content:"";flex:none;width:9px;height:9px;margin:-5px 3px 0 8px;border:solid #16234f;border-width:0 3px 3px 0;transform:rotate(45deg);}
  #howto .on .ht-h{background:#ffce2b;border-bottom:3px solid #16234f;}
  #howto .on .ht-h::after{margin-top:5px;transform:rotate(225deg);}
  #howto .ht-b{display:none;padding:9px 12px 10px;font-size:14px;line-height:1.65;text-align:left;word-break:auto-phrase;text-wrap:pretty;}   /* 文字1つだけの行を作らない */
  #howto .on .ht-b{display:block;}
  #howto .ht-b p{margin:0;}
  #howto .ht-b p+p{margin-top:7px;}
  #howto .ht-b b{display:block;font-weight:inherit;color:#d9362f;}
  #howto .ht-close{flex:none;align-self:center;font-family:inherit;font-weight:900;font-size:17px;color:#fff;background:linear-gradient(180deg,#ff8a7a,#ff4d4d);
    border:4px solid #16234f;border-radius:999px;padding:9px 34px;margin-top:12px;box-shadow:0 5px 0 #16234f;cursor:pointer;}
  #howto .ht-close:active{transform:translateY(4px);box-shadow:0 1px 0 #16234f;}`;

  function open(){
    if(document.getElementById("howto")) return;
    if(!document.getElementById("howto-css")){ const st = document.createElement("style"); st.id = "howto-css"; st.textContent = CSS; document.head.appendChild(st); }
    const d = document.createElement("div"); d.id = "howto";
    d.innerHTML = `<div class="ht-box"><h2>遊び方</h2><div class="ht-list">${PAGES.map(([h, rows]) => `<section><button type="button" class="ht-h" aria-expanded="false">${h}</button>
      <div class="ht-b">${rows.map(r => typeof r === "string" ? `<p>${r}</p>` : `<p><b>${r[0]}</b>${r[1]}</p>`).join("")}</div></section>`).join("")}</div>
      <button type="button" class="ht-close">とじる</button></div>`;
    d.addEventListener("click", e => {
      const b = e.target.closest("button"); if(!b) return;
      if(b.className === "ht-close") return d.remove();
      const me = b.parentNode, on = !me.classList.contains("on");          // 開くのは1つだけ。もう一度タップすると閉じる
      d.querySelectorAll("section").forEach(s => { const o = on && s === me; s.classList.toggle("on", o); s.firstChild.setAttribute("aria-expanded", o); });
      if(on) me.scrollIntoView({block: me.offsetHeight > me.parentNode.clientHeight ? "start" : "nearest"});   // 長い項目は見出しを上にそろえる
    });
    document.body.appendChild(d);
  }
  root.HowTo = {open};
})(window);
