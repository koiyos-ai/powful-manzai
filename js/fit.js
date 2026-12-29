/* 漫才プレイ(manzai-play.html と manzai2/)の画面の大きさ(DESIGN.md「Layout」)。
   枠の幅は育成画面と同じ(スマホ=画面の幅 / 広い画面=430px と、高さの54%の大きいほう)。
   中身は幅430までのスマホの大きさのまま作り、それより広い枠では画面ごと z 倍に拡大する。札の大きさ・進む距離・速さの釣り合いは、どの画面でもスマホと同じになる。
   CSS へは --fit(倍率)と --fit-t(拡大の指定。スマホでは none のまま=何も変わらない)で渡す。最初の絵が出る前に読み込む */
const Fit={ z:1, set(){
  const z=Fit.z=Math.max(1, Math.min(innerWidth, Math.max(430, innerHeight*.54))/430), s=document.documentElement.style;
  s.setProperty("--fit",z); s.setProperty("--fit-t", z>1?`scale(${z})`:"none");
} };
Fit.set(); addEventListener("resize",Fit.set);
