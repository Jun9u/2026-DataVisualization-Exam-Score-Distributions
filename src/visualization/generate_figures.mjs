// Deterministic, dependency-free SVG charts. Node.js 20+.
import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),"../..");
const paths={
  "da": "results/distributions/annual.csv",
  "ab": "results/distributions/annual_bins.csv",
  "bins": "results/distributions/period_bins.csv",
  "tvd": "results/distributions/period_tvd.csv",
  "dh": "results/distributions/history.csv",
  "sa": "results/summary/annual.csv",
  "sh": "results/summary/history.csv",
  "diet": "results/summary/dietitian_rounds.csv",
  "rec": "results/stability/recent_changes.csv",
  "shape": "results/stability/distribution_stability.csv",
  "atvd": "results/distributions/annual_tvd.csv"
};
const C={"ink":"#253547","muted":"#586a7c","grid":"#e1e7ed","past":"#a0a9b4","recent":"#3e4b5a","light":"#f0f3f6","dec":"#326aab","inc":"#b88624","neutral":"#8795a3","bar":"#d8e2ea","white":"#ffffff","line":"#b8c4d0","partial":"#a8d0d3","none":"#edf0f3"};
const examOrder=["수능 본시험","수능 표준점수","공인회계사 1차","고3 7월 학력평가","LEET","세무사 1차","세무사 2차","관세사 1차","관세사 2차","주택관리사보 1차","주택관리사보 2차","TOEIC L&R","영양사"];
function parse(s){s=s.replace(/^\uFEFF/,"");let a=[],r=[],v="",q=false;for(let i=0;i<s.length;i++){let c=s[i];if(c==='"'){if(q&&s[i+1]==='"'){v+='"';i++}else q=!q}else if(c===","&&!q){r.push(v);v=""}else if(c==="\n"&&!q){r.push(v.replace(/\r$/,""));a.push(r);r=[];v=""}else v+=c}if(v||r.length){r.push(v);a.push(r)}const h=a.shift();if(q||a.some(r=>r.length!==h.length))throw Error("CSV shape");return a.map(r=>Object.fromEntries(h.map((k,i)=>[k,r[i]])))}

function ok(x,msg){if(!x)throw Error(msg)}

function esc(x){return String(x??"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;")}

function n(x){ok(Number.isFinite(x),"coordinate");return Math.round(x*1000)/1000}

function f(x,k=2){return (+x).toFixed(k).replace(/^-0\.0+$/,"0."+"0".repeat(k))}

function sign(x,k=2){return (+x>0?"+":"")+f(x,k)}

function t(x,y,s,z=16,o={}){return `<text x="${n(x)}" y="${n(y)}" font-size="${z}" fill="${o.c??C.ink}" font-weight="${o.b?650:400}" text-anchor="${o.a??"start"}">${esc(s)}</text>`}

function rect(x,y,w,h,c,stroke="none",rx=0){return `<rect x="${n(x)}" y="${n(y)}" width="${n(Math.max(0,w))}" height="${n(Math.max(0,h))}" rx="${rx}" fill="${c}" stroke="${stroke}"/>`}

function l(x,y,X,Y,c=C.grid,w=1,dash=""){return `<line x1="${n(x)}" y1="${n(y)}" x2="${n(X)}" y2="${n(Y)}" stroke="${c}" stroke-width="${w}"${dash?` stroke-dasharray="${dash}"`:""}/>`}

function dot(x,y,r,c,stroke="none",sw=1){return `<circle cx="${n(x)}" cy="${n(y)}" r="${r}" fill="${c}" stroke="${stroke}" stroke-width="${sw}"/>`}

function svg(h,title,sub,b,src,notes=[]){let y=h-23-20*notes.length;return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 ${h}" width="1200" height="${h}" role="img" aria-label="${esc(title)}"><title>${esc(title)}</title><rect width="100%" height="100%" fill="white"/><g font-family="Noto Sans KR, Malgun Gothic, Apple SD Gothic Neo, Arial, sans-serif">${t(36,44,title,29,{b:true})}${t(36,75,sub,16,{c:C.muted})}${b}${l(36,y-19,1164,y-19)}${t(36,y,src,12,{c:C.muted})}${notes.map((s,i)=>t(36,y+20*(i+1),s,12,{c:C.muted})).join("")}</g></svg>\n`}

function uniq(a){return [...new Set(a)]}

function key(r){return [r["시험"],r["과목"],r["지표"]].join("|")}

function match(r,ex,s,m){return r["시험"]===ex&&r["과목"]===s&&(m===undefined||r["지표"]===m)}

function primary(r){return r["판정"]==="저변동 후보"}

// Color expresses observed score direction, not numerical sign or causal evidence.
function scoreDirection(r){
  const ex=r["시험"],m=r["지표"];
  if(["수능 표준점수","LEET"].includes(ex)||["표준편차","4–6등급","40점 이상 80점 미만"].includes(m))return 0;
  if(["과락률","40점 미만","7–9등급"].includes(m))return -1;
  if(m==="평균"||/^\d(?:[–-]\d)?등급$/.test(m)||/^\d+점 이상$/.test(m))return 1;
  throw Error("Unclassified score direction: "+key(r));
}
function directionColor(r,v){
  const q=scoreDirection(r)*Math.sign(v);
  return q>0?C.inc:q<0?C.dec:C.neutral;
}
function binDirection(mode,bin){
  // Use the already defined upper/middle/lower bands; middle-band changes have no single direction.
  return mode==="grade"?(bin<=3?1:bin>=7?-1:0):(bin>=80?1:bin<40?-1:0);
}
function verifyColorRules(){
  const r=(ex,m)=>({"시험":ex,"과목":"test","지표":m});
  ok(directionColor(r("세무사 1차","평균"),1)===C.inc,"mean up");
  ok(directionColor(r("세무사 1차","과락률"),1)===C.dec,"failure up");
  ok(directionColor(r("세무사 1차","과락률"),-1)===C.inc,"failure down");
  ok(directionColor(r("수능 본시험","7–9등급"),-1)===C.inc,"lower grade down");
  ok(directionColor(r("수능 본시험","1등급"),-1)===C.dec,"upper grade down");
  ok(directionColor(r("수능 본시험","4–6등급"),1)===C.neutral,"middle neutral");
  ok(directionColor(r("공인회계사 1차","40점 미만"),1)===C.dec,"low score up");
  ok(directionColor(r("수능 표준점수","120점 이상"),1)===C.neutral,"standard score neutral");
  ok(directionColor(r("LEET","60점 이상"),1)===C.neutral,"LEET neutral");
  ok(directionColor(r("영양사","표준편차"),-1)===C.neutral,"spread neutral");
  ok(binDirection("grade",1)===1&&binDirection("grade",9)===-1&&binDirection("grade",5)===0,"grade direction");
  ok(binDirection("cpa",80)===1&&binDirection("cpa",30)===-1&&binDirection("cpa",50)===0,"CPA direction");
}

function short(ex){return ex==="수능 본시험"?"수능":ex==="수능 표준점수"?"수능 표준점수":ex==="TOEIC L&R"?"TOEIC":ex}

function full(r){return `${short(r["시험"])}${["TOEIC L&R","영양사"].includes(r["시험"])?"":" "+r["과목"]} · ${r["지표"]}`}

function coverage(d){const a=[...d.da.filter(r=>r["수준"]!=="별도"),...d.sa.filter(r=>r["자료범위"]==="기본"),...d.diet.map(r=>({...r,시험:"영양사",과목:"전체"}))];let b="",x0=342,cw=79;const groups=examOrder.flatMap(ex=>ex==="수능 본시험"?[["수능 영어",a.filter(r=>r["시험"]===ex&&r["과목"]==="영어")],["수능 한국사",a.filter(r=>r["시험"]===ex&&r["과목"]==="한국사")]]:[[ex==="수능 표준점수"?"수능 국어·수학":short(ex),a.filter(r=>r["시험"]===ex)]]);b+=rect(x0,105,7*cw,29,"#f3f5f7")+rect(x0+7*cw,105,3*cw,29,"#edf6f9")+t(x0+3.5*cw,125,"과거",15,{a:"middle",b:true})+t(x0+8.5*cw,125,"최근",15,{a:"middle",b:true,c:"#246a86"});for(let yr=2016;yr<=2025;yr++)b+=t(x0+(yr-2016+.5)*cw,153,yr,14,{a:"middle",c:C.muted});groups.forEach(([lab,rs],i)=>{let y=168+39*i,all=uniq(rs.map(r=>r["과목"]+"|"+r["지표"]));ok(all.length,"coverage "+lab);b+=t(36,y+22,lab,16,{b:true});for(let yr=2016;yr<=2025;yr++){let k=uniq(rs.filter(r=>+r["시행연도"]===yr).map(r=>r["과목"]+"|"+r["지표"])).length,x=x0+(yr-2016)*cw;b+=rect(x+3,y,cw-6,30,k===all.length?"#246a86":k?C.partial:C.none,"white",4);if(k===all.length)b+=t(x+cw/2,y+21,"✓",16,{a:"middle",c:"white",b:true});else if(k)b+=t(x+cw/2,y+21,"일부",12,{a:"middle",c:C.ink});}});let end=168+39*groups.length;b+=l(x0+7*cw,136,x0+7*cw,end,"#246a86",2,"4 4");[["비교 자료 확보","#246a86"],["일부 지표만 확보",C.partial],["미확보·비교 제외",C.none]].forEach(([s,c],i)=>{b+=rect(36+320*i,end+13,18,18,c)+t(64+320*i,end+27,s,15)});return svg(end+110,"어느 시험의 어느 연도 자료를 사용했나?","2016–2025년 · 분석에 사용한 자료의 시행연도",b,"출처: results/distributions/annual.csv · results/summary/annual.csv · dietitian_rounds.csv",["개편 전후 비교가 불가능한 회계사 2025년과 LEET 2018년은 비교 대상에서 제외. 영양사 2017년은 2회 시행."])}

function series(d,r){let ex=r["시험"],s=r["과목"],m=r["지표"],a;if(ex==="영양사")return d.diet.filter(x=>x["지표"]===m).map(x=>({yr:+x["시행연도"],i:+x["회차"],v:+x["값"]}));if(m==="평균"||m==="과락률"){a=d.sa.filter(x=>match(x,ex,s,m)&&x["자료범위"]==="기본");return a.map(x=>({yr:+x["시행연도"],v:+x["값"]}));}a=d.da.filter(x=>match(x,ex,s,m)&&x["수준"]!=="별도");if(a.length)return a.map(x=>({yr:+x["시행연도"],v:+x["비율_pct"]}));const g=d.ab.filter(x=>match(x,ex,s)&&x["수준"]!=="별도"),ys=uniq(g.map(x=>x["시행연도"]));ok(ys.length,"derived indicator "+key(r));let pred;if(m==="1–3등급")pred=x=>parseInt(x["구간"])<=3;else if(m==="4–6등급")pred=x=>parseInt(x["구간"])>=4&&parseInt(x["구간"])<=6;else if(m==="7–9등급")pred=x=>parseInt(x["구간"])>=7;else if(m==="40점 미만")pred=x=>+x["하한"]<40;else if(m==="40점 이상 80점 미만")pred=x=>+x["하한"]>=40&&+x["하한"]<80;else throw Error("unknown indicator "+key(r));return ys.map(y=>{let a=g.filter(x=>x["시행연도"]===y),den=+a[0]["분모"];ok(a.reduce((z,x)=>z+ +x["인원"],0)===den,"bin denominator");return {yr:+y,v:100*a.filter(pred).reduce((z,x)=>z+ +x["인원"],0)/den}})}

function mean(a){return a.reduce((s,x)=>s+x,0)/a.length}

function panel(d,r,x,y,w,h){let a=series(d,r).sort((a,b)=>a.yr-b.yr||(a.i??0)-(b.i??0)),ex=r["시험"],m=r["지표"],isDiet=ex==="영양사",sd=m==="표준편차",u=r["차이단위"]==="%p"?"%":"점";ok(a.length>1&&a.every(x=>Number.isFinite(x.v)),"series "+key(r));let past=a.filter(x=>x.yr<=2022),recent=a.filter(x=>x.yr>=2023),pm=mean(past.map(x=>x.v)),rm=mean(recent.map(x=>x.v));if(!sd)ok(Math.abs(pm-+r["과거평균"])<.000002&&Math.abs(rm-+r["최근평균"])<.000002,"annual mean mismatch "+key(r));let v=a.map(x=>x.v),min=Math.min(...v),max=Math.max(...v),span=Math.max(max-min,u==="%"?1:1),pad=span*.16,lo=Math.max(0,min-pad),hi=u==="%"?Math.min(100,max+pad):max+pad;let px=x+61,py=y+92,pw=w-88,ph=h-147,xx=yr=>px+(yr-2016)/9*pw,yy=v=>py+(hi-v)/(hi-lo)*ph,cut=xx(2022.5),b=rect(x,y,w,h,C.white,C.grid,7);
let title=full(r);if(ex==="TOEIC L&R")title="TOEIC · 평균 환산점수";if(isDiet)title=`영양사 · ${sd?"점수 표준편차":"평균 점수"}`;b+=t(x+16,y+26,title,16,{b:true});
if(!sd)b+=t(x+16,y+51,`과거 ${f(pm,1)}${u} → 최근 ${f(rm,1)}${u} (${sign(r["차이"])}${r["차이단위"]})`,15,{b:true,c:directionColor(r,+r["차이"])});else b+=t(x+16,y+51,`과거 ${f(Math.min(...past.map(x=>x.v)),1)}–${f(Math.max(...past.map(x=>x.v)),1)}점 · 최근 ${f(Math.min(...recent.map(x=>x.v)),1)}–${f(Math.max(...recent.map(x=>x.v)),1)}점`,14,{b:true});
b+=rect(cut,py,px+pw-cut,ph,C.light)+t(px,py-10,`과거 (${past[0].yr}–${past.at(-1).yr})`,11,{c:C.muted})+t(px+pw,py-10,`최근 (${recent[0].yr}–${recent.at(-1).yr})`,11,{a:"end",c:C.recent,b:true});
for(let j=0;j<=3;j++){let val=lo+(hi-lo)*j/3;b+=l(px,yy(val),px+pw,yy(val))+t(px-8,yy(val)+4,f(val,1),11,{a:"end",c:C.muted})}b+=l(cut,py,cut,py+ph,C.recent,1.3,"4 4");if(!sd&&!isDiet)b+=l(xx(past[0].yr),yy(pm),xx(past.at(-1).yr),yy(pm),C.past,1.8,"6 4")+l(xx(recent[0].yr),yy(rm),xx(recent.at(-1).yr),yy(rm),C.recent,1.8,"6 4");
for(let i=0;i<a.length;i++){let z=a[i],p=a[i-1],c=z.yr>=2023?C.recent:C.past,shift=isDiet&&z.yr===2017?(z.i===40?-5:5):0;if(!isDiet&&i&&z.yr===p.yr+1)b+=l(xx(p.yr),yy(p.v),xx(z.yr),yy(z.v),c,2.1);b+=dot(xx(z.yr)+shift,yy(z.v),4,c,C.white,.8)}
for(let yr=2016;yr<=2025;yr++)if(yr%2===0||yr===2025)b+=t(xx(yr),py+ph+19,yr,11,{a:"middle",c:C.muted});b+=t(x+16,y+h-11,`${u} · ${r["수준"]}${primary(r)?" · 중심 지표":" · 보조 지표"}${isDiet?" · 2017년 두 관측":""}`,12,{c:C.muted});return b}

function trends(d,rows,title,sub){let b="";rows.forEach((r,i)=>b+=panel(d,r,36+i%2*574,106+Math.floor(i/2)*296,554,280));return svg(106+Math.ceil(rows.length/2)*296+115,title,sub,b,"출처: results/distributions/annual.csv · annual_bins.csv · results/summary/annual.csv · dietitian_rounds.csv",["연한 회색: 과거 · 짙은 회색: 최근 · 가로 점선: 기간 평균. 각 패널의 세로축 범위는 다름.","변화량 글자색: 황금색은 성적 상승 방향, 파랑은 하락 방향, 회색은 방향 판단 유보. 색은 변화 방향만 의미.","결측 연도는 연결하지 않음. 영양사는 2017년 두 관측을 별도 점으로 표시하며 표준편차는 합산하지 않음."])}

function choose(d,spec,use){return spec.map(([ex,s,m])=>{let r=d.rec.find(x=>match(x,ex,s,m));ok(r,"missing trend "+ex+s+m);ok(primary(r)===use,"wrong trend group "+key(r));return r})}

function markLegend(){return dot(43,104,6,C.inc)+t(56,109,"성적 상승 방향 (가설과 같은 방향)",14)+dot(420,104,6,C.dec)+t(433,109,"성적 하락 방향 (반대 방향)",14)+dot(818,104,6,C.neutral)+t(831,109,"방향 판단 유보 / 변화 없음",14)+dot(43,130,6,C.neutral)+t(56,135,"채운 원: 중심 지표",14)+dot(290,130,6,"white",C.neutral,2)+t(303,135,"빈 원: 보조 지표",14)+l(540,130,578,130,C.line,3)+t(590,135,"한 관측 제외 시 차이 범위",14)}

function changePanel(a,y,title,scale,unit){ok(a.length,"empty change panel");let max=Math.max(1,...a.flatMap(r=>[Math.abs(+r["차이"]),Math.abs(+(r["관측하나제외최소차"]||0)),Math.abs(+(r["관측하나제외최대차"]||0))])),step=max>35?10:max>12?5:max>5?2:max>2?1:.5,lim=Math.ceil(max/step)*step,x0=424,pw=588,xx=v=>x0+pw*(v+lim)/(2*lim),b=t(36,y,title,19,{b:true})+t(1164,y,scale,14,{a:"end",c:C.muted});let start=y+65,cur=start,items=[],prev="";for(let r of a){if(r["시험"]!==prev){items.push({h:short(r["시험"]),y:cur});cur+=26;prev=r["시험"]}items.push({r,y:cur});cur+=30;}
for(let i=-lim;i<=lim+.000001;i+=step){let v=Math.abs(i)<1e-8?0:i;b+=l(xx(v),y+42,xx(v),cur-10,v===0?C.neutral:C.grid,v===0?1.6:1)+t(xx(v),y+35,String(+v.toFixed(2)),12,{a:"middle",c:C.muted})}b+=t(1164,y+35,`차이 (${unit})`,13,{a:"end",b:true});for(let item of items){let yy=item.y;if(item.h){b+=rect(36,yy-17,1128,23,"#f3f6f8")+t(44,yy,item.h,14,{b:true});continue;}let r=item.r,val=+r["차이"],col=directionColor(r,val),label=["영양사","TOEIC L&R"].includes(r["시험"])?"평균 점수":`${r["과목"]} · ${r["지표"]}`;b+=t(44,yy+5,label,14,{b:primary(r)})+t(405,yy+4,r["수준"],12,{a:"end",c:C.muted});if(r["관측하나제외최소차"]!==""&&r["관측하나제외최대차"]!==""){let x=xx(+r["관측하나제외최소차"]),X=xx(+r["관측하나제외최대차"]);b+=l(x,yy,X,yy,C.line,3)+l(x,yy-5,x,yy+5,C.line)+l(X,yy-5,X,yy+5,C.line)}b+=dot(xx(val),yy,5.8,primary(r)?col:"white",col,2)+t(1164,yy+5,sign(val),15,{a:"end",b:primary(r),c:col})}return {b,end:cur+20}}

function changes(groups,title,sub){let b=markLegend(),y=168;for(let [a,name,scale,u] of groups){if(!a.length)continue;let p=changePanel(a,y,name,scale,u);b+=p.b;y=p.end+20}return svg(y+95,title,sub,b,"출처: results/stability/recent_changes.csv",["수치와 좌우 위치는 최근 − 과거의 실제 차이. 과락률·하위권 비율의 감소가 성적 상승 방향임.","회색 선: 관측 하나 제외 시 최소–최대 차이(신뢰구간 아님). 점 크기는 동일.","색은 관측된 성적 방향만 표시하며 AI 사용이나 부정행위의 증거·효과를 의미하지 않음."])}

function heatColor(v,m,direction){let a=Math.min(1,Math.abs(v)/m),q=Math.sign(v)*direction,target=q<0?[50,106,171]:q>0?[184,134,36]:[135,149,163];return "#"+[249,250,252].map((x,i)=>Math.round(x+(target[i]-x)*a).toString(16).padStart(2,"0")).join("")}

function heats(d,mode,use){let a=d.bins.filter(r=>r["비교"]==="공통2024"&&r["차이_pp"]!==""&&(mode==="grade"?r["구간체계"]==="9등급":r["시험"]==="공인회계사 1차"));let k=uniq(a.map(r=>r["시험"]+"|"+r["과목"])).filter(k=>{let [ex,s]=k.split("|"),z=d.shape.find(r=>r["시험"]===ex&&r["과목"]===s&&r["구간체계"]===(mode==="grade"?"9등급":"10점"));ok(z,"missing distribution classification "+k);return primary(z)===use});a=a.filter(r=>k.includes(r["시험"]+"|"+r["과목"]));let bins=mode==="grade"?Array.from({length:9},(_,i)=>9-i):Array.from({length:10},(_,i)=>10*i),m=Math.ceil(Math.max(...d.bins.filter(r=>r["비교"]==="공통2024"&&r["차이_pp"]!==""&&(mode==="grade"?r["구간체계"]==="9등급":r["시험"]==="공인회계사 1차")).map(r=>Math.abs(+r["차이_pp"]))))||1,x0=260,cw=80,rh=60,b="";b+=t(x0,108,"낮은 성적",13,{c:C.muted})+t(x0+bins.length*cw,108,"높은 성적",13,{a:"end",c:C.muted});bins.forEach((z,i)=>b+=t(x0+(i+.5)*cw,134,mode==="grade"?`${z}등급`:`${z}–${z+10}`,13,{a:"middle",c:C.muted}));b+=t(1164,134,"전체 변화량",13,{a:"end",c:C.muted});k.forEach((x,i)=>{let [ex,s]=x.split("|"),rs=a.filter(r=>r["시험"]===ex&&r["과목"]===s),y=148+i*rh;ok(rs.length===bins.length,"heat bins "+x);b+=t(36,y+28,mode==="grade"?`${ex==="수능 본시험"?"수능":"고3 7월"} ${s}`:s,16,{b:true});bins.forEach((bin,j)=>{let r=rs.find(r=>parseInt(r["구간"])===bin);ok(r,"bin "+bin);let v=+r["차이_pp"];b+=rect(x0+j*cw+2,y,cw-4,rh-5,heatColor(v,m,binDirection(mode,bin)),"white",3)+t(x0+(j+.5)*cw,y+32,sign(v,1),15,{a:"middle",b:true,c:Math.abs(v)/m>.85&&Math.sign(v)*binDirection(mode,bin)<0?"white":C.ink})});let tv=d.tvd.find(r=>r["시험"]===ex&&r["과목"]===s&&r["비교"]==="공통2024"&&r["구간체계"]===(mode==="grade"?"9등급":"10점"));ok(tv&&Math.abs(rs.reduce((v,r)=>v+Math.abs(+r["차이_pp"]),0)/2-+tv["TVD_pp"])<1e-6,"TVD "+x);b+=t(1164,y+32,f(tv["TVD_pp"],1)+"%p",15,{a:"end",b:true})});let y=164+k.length*rh+15;b+=rect(36,y,18,18,C.inc)+t(62,y+14,"성적 상승 방향",14)+rect(270,y,18,18,C.dec)+t(296,y+14,"성적 하락 방향",14)+rect(504,y,18,18,C.neutral)+t(530,y+14,"중위권: 방향 판단 유보",14)+t(1164,y+14,`진할수록 변화가 큼 (최대 눈금 ${m}%p)`,13,{a:"end",c:C.muted});return svg(y+130,mode==="grade"?"어느 등급의 응시자 비중이 늘거나 줄었나?":"회계사 성적이 어느 점수대에서 달라졌나?",`${use?"중심 분포":"보조 분포"} · 2020–2022년 대비 2023–2024년 · 최근 − 과거 (%p)`,b,"출처: results/distributions/period_bins.csv · period_tvd.csv · results/stability/distribution_stability.csv",["숫자는 실제 비율 차이(+ 증가, − 감소). 전체 변화량(TVD)은 구간별 차이 절댓값 합의 절반.",mode==="grade"?"1–3등급 증가와 7–9등급 감소는 황금색, 그 반대는 파랑. 4–6등급은 회색.":"80점 이상 증가와 40점 미만 감소는 황금색, 그 반대는 파랑. 40–80점 미만은 회색.","색은 성적 변화 방향만 나타냄. 시험 난도 및 응시자 구성의 차이는 통제되지 않음."])}

function standard(d){const spec=[["수능 표준점수","국어","10점","전체과거2025"],["수능 표준점수","수학","10점","전체과거2025"],["LEET","언어이해","5점","공통2024"],["LEET","추리논증","5점","공통2024"]];let b=l(36,108,76,108,C.past,3,"5 4")+dot(56,108,4,C.past)+t(87,113,"과거 평균 분포",15)+l(272,108,312,108,C.recent,3)+dot(292,108,4,C.recent)+t(323,113,"최근 평균 분포",15);spec.forEach(([ex,s,g,p],i)=>{let all=d.bins.filter(r=>r["시험"]===ex&&r["과목"]===s&&r["구간체계"]===g&&r["비교"]===p).sort((a,b)=>parseInt(a["구간"])-parseInt(b["구간"])),tv=d.tvd.find(r=>r["시험"]===ex&&r["과목"]===s&&r["구간체계"]===g&&r["비교"]===p);ok(all.length&&tv&&Math.abs(all.reduce((z,r)=>z+Math.abs(+r["차이_pp"]),0)/2-+tv["TVD_pp"])<1e-6,"standard TVD");let ix=all.map((r,i)=>+r["과거평균_pct"]>0||+r["최근평균_pct"]>0?i:-1).filter(i=>i>=0);let a=all.slice(Math.max(0,ix[0]-1),Math.min(all.length,ix.at(-1)+2));let x=36+i%2*574,y=140+Math.floor(i/2)*310,px=x+55,py=y+77,pw=474,ph=158,max=Math.max(...a.flatMap(r=>[+r["과거평균_pct"],+r["최근평균_pct"]])),hi=Math.ceil(max/5)*5||5,xx=j=>px+(j+.5)/a.length*pw,yy=v=>py+(hi-v)/hi*ph;let top=a.reduce((z,r)=>+r["차이_pp"]>+z["차이_pp"]?r:z,a[0]);b+=rect(x,y,554,291,"white",C.grid,6)+t(x+15,y+26,`${ex==="수능 표준점수"?"수능":ex} ${s} · ${g} 구간`,18,{b:true})+t(x+15,y+48,ex==="LEET"?"2020–2022년 vs 2023–2024년":"2021–2022년 vs 2023–2025년",13,{c:C.muted});for(let j=0;j<=4;j++){let v=hi*j/4;b+=l(px,yy(v),px+pw,yy(v))+t(px-8,yy(v)+4,f(v,1)+"%",11,{a:"end",c:C.muted})}for(let [field,c] of [["과거평균_pct",C.past],["최근평균_pct",C.recent]])a.forEach((r,j)=>{if(j)b+=l(xx(j-1),yy(+a[j-1][field]),xx(j),yy(+r[field]),c,2.4,field==="과거평균_pct"?"5 4":"");b+=dot(xx(j),yy(+r[field]),3,c)});a.forEach((r,j)=>{if(j%Math.max(1,Math.ceil(a.length/7))===0||j===a.length-1)b+=t(xx(j),py+ph+18,parseInt(r["구간"]),11,{a:"middle",c:C.muted})});b+=t(x+15,y+275,`전체 분포 차이 ${f(tv["TVD_pp"],1)}%p · 가장 많이 증가한 구간 ${parseInt(top["구간"])}점대`,13,{b:true,c:C.muted});});return svg(855,"표준점수대별 응시자 비중은 어떻게 달라졌나?","보조 분석(L2) · 차이만 표시하지 않고 과거와 최근의 실제 분포를 비교",b,"출처: results/distributions/period_bins.csv · period_tvd.csv",["가로축: 표준점수 구간 하한(낮은 점수 → 높은 점수). 세로축: 해당 구간 응시자 비율(%).","연도별 표준화 이후 분포를 비교한 것으로 원점수 상승·하락을 뜻하지 않음."])}

function annualMagnitude(d,q){
  const a=series(d,q).sort((a,b)=>a.yr-b.yr);
  const deltas=a.slice(1).flatMap((r,i)=>r.yr===a[i].yr+1?[{year:r.yr,value:r.v-a[i].v}]:[]);
  const old=deltas.filter(r=>r.year<=2022),recent=deltas.filter(r=>r.year>=2023);
  ok(q["수준"]==="L1"&&old.length>=4&&recent.length>=2,"history window "+key(q));
  const max=Math.max(...old.map(r=>Math.abs(r.value)));
  const over=recent.filter(r=>Math.abs(r.value)>max+1e-7);
  return {q,max,recent,over};
}
function magnitudeSummary(d,use){
  const a=d.rec.filter(r=>r["수준"]==="L1"&&primary(r)===use).map(r=>annualMagnitude(d,r));
  const over=a.flatMap(r=>r.over.map(v=>({direction:Math.sign(v.value)*scoreDirection(r.q)})));
  return {total:a.length,indicators:a.filter(r=>r.over.length).length,events:over.length,
          up:over.filter(r=>r.direction>0).length,down:over.filter(r=>r.direction<0).length,
          neutral:over.filter(r=>r.direction===0).length};
}
function magnitudePanel(d,q,x,y,w,h){
  const a=annualMagnitude(d,q),u=q["차이단위"],mx=Math.max(a.max,...a.recent.map(r=>Math.abs(r.value)));
  const limit=Math.max(mx*1.12,0.01),px=x+112,pw=w-215,py=y+89,row=35,xx=v=>px+v/limit*pw;
  let b=rect(x,y,w,h,C.white,C.grid,7)+t(x+15,y+24,full(q),16,{b:true});
  const exceeds=a.over.length;
  b+=t(x+15,y+48,exceeds?("최근 "+exceeds+"회가 과거 최대 변동 초과"):"최근 모든 연간 변화가 과거 최대 변동 이내",13,{b:true,c:exceeds?C.ink:C.muted});
  const cutoff=xx(a.max);
  b+=l(cutoff,py-14,cutoff,py+row*a.recent.length+18,C.ink,1.2,"4 4");
  b+=t(x+15,py+5,"과거 최대",13,{b:true})+rect(px,py-9,xx(a.max)-px,17,C.bar,"none",2)+t(x+w-12,py+5,f(a.max)+" "+u,13,{a:"end",b:true});
  for(let i=0;i<a.recent.length;i++){
    const r=a.recent[i],yy=py+(i+1)*row,v=r.value,exceed=Math.abs(v)>a.max+1e-7,col=directionColor(q,v);
    b+=t(x+15,yy+5,r.year+"년",13,{b:exceed});
    b+=rect(px,yy-9,xx(Math.abs(v))-px,17,col,exceed?C.ink:"none",2);
    b+=t(x+w-12,yy+5,sign(v)+" "+u+(exceed?" *":""),13,{a:"end",b:exceed,c:col});
  }
  b+=t(x+15,y+h-10,"막대 길이: 변화량의 절댓값 · 숫자: 실제 부호",11,{c:C.muted});
  return b;
}
function history(d,groups,use){
  const all=magnitudeSummary(d,use);
  const headline="과거 최대 연간 변동을 넘은 지표: "+all.indicators+" / "+all.total+"개";
  const detail="초과 "+all.events+"건 중 상승 방향 "+all.up+"건 · 하락 방향 "+all.down+"건 · 판단 유보 "+all.neutral+"건";
  let b=rect(36,96,1128,76,"#f3f6f8","none",6)+t(54,124,headline,21,{b:true})+t(54,151,detail,15,{c:C.muted});
  b+=rect(36,188,18,14,C.bar)+t(63,201,"과거 최대 변동",14)+rect(278,188,18,14,C.inc)+t(305,201,"가설과 같은 성적 상승 방향",14)+rect(605,188,18,14,C.dec)+t(632,201,"성적 하락 방향",14)+rect(850,188,18,14,C.neutral)+t(877,201,"방향 유보",14);
  b+=t(36,231,"읽는 법: 최근 막대가 과거 최대 변동 점선보다 길면 과거 관측 범위를 초과 (*).",15,{b:true});
  let y=261;
  for(const [spec,title,u] of groups){
    const a=spec.map(([k,ex,sub,m])=>{let q=d.rec.find(r=>match(r,ex,sub,m));ok(q&&primary(q)===use,"history group "+ex+sub+m);return q});
    b+=t(36,y,title+" ("+u+")",18,{b:true});y+=15;
    a.forEach((q,i)=>{b+=magnitudePanel(d,q,36+i%2*574,y+Math.floor(i/2)*254,554,238);});
    y+=Math.ceil(a.length/2)*254+18;
  }
  return svg(y+89,"최근 한 해의 성적 변화가 과거 최대 변동보다 컸나?",(use?"중심 지표":"보조 L1 지표")+" · 대표 사례의 연간 변화 크기를 비교",b,"출처: results/distributions/annual.csv · annual_bins.csv · results/summary/annual.csv · results/stability/recent_changes.csv",["과거 최대 = 2022년까지 실제 전년 대비 변화의 절댓값 최댓값. 최근 연도별 막대는 전년 대비 변화의 절댓값.","상단 집계는 해당 분류의 모든 L1 지표(파생 지표 포함). 막대는 대표 사례. 지표·연도는 서로 독립된 증거가 아님.","과거보다 큰 변화가 관찰됐다는 기술적 비교이며 통계적 유의성, 난도 보정 또는 AI 효과를 의미하지 않음."]);
}
function generate(d){verifyColorRules();let out={};ok(d.rec.length===107&&d.rec.filter(primary).length===33,"primary count");let a=d.rec.filter(r=>r["차이"]!==""),tracked=[];out["main/01_coverage.svg"]=coverage(d);out["main/02_annual_distributions.svg"]=trends(d,choose(d,[["수능 본시험","영어","1등급"],["공인회계사 1차","세법개론","40점 미만"],["공인회계사 1차","회계학","40점 미만"],["고3 7월 학력평가","영어","1등급"]],true),"고득점·저득점자 비율은 해마다 어떻게 변했나?","중심 분석 대표 지표 · 과거 평균, 최근 평균, 차이를 직접 표시");
out["main/03_annual_summary.svg"]=trends(d,choose(d,[["세무사 1차","세법학개론","평균"],["세무사 1차","민법","과락률"],["관세사 1차","무역영어","평균"],["관세사 1차","무역영어","과락률"],["주택관리사보 1차","민법","과락률"],["TOEIC L&R","국내 정기시험 연간","평균"]],true),"평균 점수와 과락률은 해마다 어떻게 변했나?","중심 분석 대표 지표 · 과거 평균, 최근 평균, 차이를 직접 표시");
for(let use of [true,false]){let dir=use?"main/":"appendix/",group=a.filter(r=>primary(r)===use),rate=group.filter(r=>r["차이단위"]==="%p"&&r["지표"]!=="과락률"),failure=group.filter(r=>r["지표"]==="과락률"),avg=group.filter(r=>r["지표"]==="평균"),grade=rate.filter(r=>["수능 본시험","고3 7월 학력평가"].includes(r["시험"])),cpa=rate.filter(r=>r["시험"]==="공인회계사 1차"),st=rate.filter(r=>["수능 표준점수","LEET"].includes(r["시험"]));let label=use?"중심 지표":"보조 지표";if(grade.length)out[dir+"04_grade_changes.svg"]=changes([[grade,"등급별 인원 비율","비율 변화: %p","%p"]],"2023년 이후 등급별 비중은 얼마나 달라졌나?",`${label} · 수능 영어·한국사와 고3 7월 학력평가 중 해당 지표`);if(cpa.length)out[dir+"05_cpa_changes.svg"]=changes([[cpa,"고득점·저득점 구간 비율","2016–2022년 vs 2023–2024년","%p"]],"회계사 고득점·저득점 비율은 얼마나 달라졌나?",`${label} · 개편 전 100점 기준 구간 비율`);if(st.length)out[dir+"06_standard_changes.svg"]=changes([[st,"표준점수 기준 비율","L2 · 원점수와 구분","%p"]],"표준점수 기준별 비율은 얼마나 달라졌나?",`${label} · 수능 국어·수학 및 LEET`);if(failure.length)out[dir+"07_failure_changes.svg"]=changes([[failure,"과목별 과락률","비율 증가가 과락자 비중 증가를 의미","%p"]],"2023년 이후 과락자 비율은 얼마나 달라졌나?",`${label} · 전문자격시험`);if(avg.length)out[dir+"08_mean_changes.svg"]=changes([[avg.filter(r=>!["TOEIC L&R","영양사"].includes(r["시험"])),"전문자격시험 평균","100점 척도","점"],[avg.filter(r=>r["시험"]==="TOEIC L&R"),"TOEIC 평균","10–990점 환산점수 · 별도 축","점"],[avg.filter(r=>r["시험"]==="영양사"),"영양사 평균","220점 척도 · 회차 동일 가중 · 별도 축","점"]],"2023년 이후 평균 점수는 얼마나 달라졌나?",`${label} · 점수 체계가 다른 시험은 별도 축으로 구분`);tracked.push(...grade,...cpa,...st,...failure,...avg);out[dir+"09_grade_heatmap.svg"]=heats(d,"grade",use);out[dir+"10_cpa_heatmap.svg"]=heats(d,"cpa",use);}
ok(tracked.length===106&&uniq(tracked.map(key)).length===106&&a.every(r=>tracked.some(q=>key(q)===key(r))),"coverage 106");
out["main/11_history.svg"]=history(d,[[[["dh","수능 본시험","영어","1등급"],["dh","공인회계사 1차","회계학","40점 미만"],["dh","고3 7월 학력평가","영어","1등급"],["sh","세무사 1차","민법","과락률"],["sh","관세사 1차","무역영어","과락률"]],"비율 변화","%p"],[[["sh","세무사 1차","세법학개론","평균"],["sh","관세사 1차","무역영어","평균"]],"평균 점수 변화","점"]],true);
out["appendix/02_annual_distributions.svg"]=trends(d,choose(d,[["수능 본시험","한국사","1등급"],["수능 표준점수","국어","120점 이상"],["수능 표준점수","수학","120점 이상"],["공인회계사 1차","회계학","80점 이상"],["LEET","언어이해","60점 이상"],["LEET","추리논증","80점 이상"]],false),"나머지 분포 지표의 연도별 변화","보조 분석 대표 지표 · 중심 분석에는 사용하지 않음");
out["appendix/03_annual_summary.svg"]=trends(d,choose(d,[["세무사 2차","회계학1부","평균"],["관세사 2차","무역실무","평균"],["주택관리사보 1차","회계원리","평균"],["주택관리사보 2차","공동주택관리실무","평균"],["영양사","전체","평균"],["영양사","전체","표준편차"]],false),"나머지 평균 점수와 성적 산포의 연도별 변화","보조 분석 대표 지표 · 영양사는 시행연도별 관측 점");
out["appendix/11_history.svg"]=history(d,[[[["dh","수능 본시험","한국사","1등급"],["dh","공인회계사 1차","회계학","80점 이상"],["sh","세무사 1차","세법학개론","과락률"]],"비율 변화","%p"],[[["sh","세무사 2차","회계학1부","평균"],["sh","관세사 2차","무역실무","평균"],["sh","주택관리사보 1차","회계원리","평균"]],"평균 점수 변화","점"]],false);
out["appendix/12_standard_distribution.svg"]=standard(d);for(let [p,s] of Object.entries(out))ok(s.startsWith("<svg")&&s.endsWith("</svg>\n")&&!/NaN|undefined|Infinity/.test(s),"SVG "+p);return out}
function robust(r){return r["비교기간방향유지"]==="유지"&&r["관측하나제외방향유지"]==="유지"}

function observedDirection(r,v=+r["차이"]){return Math.sign(v)*scoreDirection(r)}

function ratioData(d){
  const a=d.rec.filter(primary).map(r=>{
    const q=+r["과거중앙변동대비"];
    ok(r["차이"]!==""&&r["과거중앙변동대비"]!==""&&Number.isFinite(q)&&q>=0,"ratio "+key(r));
    return {r,ratio:q,dir:observedDirection(r),robust:robust(r)};
  });
  ok(a.length===33,"center ratio count");return a;
}

function synthesis(d){
  const a=ratioData(d),groups=[{dir:1,label:"가설과 같은 방향",color:C.inc},{dir:-1,label:"가설과 반대 방향",color:C.dec},{dir:0,label:"방향 판단 유보",color:C.neutral}];
  let b="";
  groups.forEach((g,i)=>{
    const rows=a.filter(r=>r.dir===g.dir),x=36+i*382,w=364;
    b+=rect(x,100,w,100,"#f5f7f9","none",6)+t(x+16,126,g.label,16,{b:true,c:g.color})+t(x+16,161,rows.length+"개",30,{b:true,c:g.color});
    const message=g.dir===0?"중위권 등 방향 판단 불가":`기간·관측 제외에도 방향 유지 ${rows.filter(r=>r.robust).length}/${rows.length}개`;
    b+=t(x+16,185,message,13,{c:C.muted});
  });
  const px=278,pw=850,lim=Math.max(5,Math.ceil(Math.max(...a.map(r=>r.ratio)))),xx=v=>px+v/lim*pw;
  b+=dot(44,228,5.5,C.neutral)+t(57,233,"방향 변경 가능",14)+rect(235,222,12,12,C.neutral)+t(255,233,"두 민감도 조건에서 방향 유지",14)+dot(566,228,5.5,C.white,C.neutral,1.5)+t(580,233,"방향 유보",14);
  b+=t(px,264,"전후 평균 차이의 크기 / 과거 연간 절대변동 중앙값 (배)",16,{b:true});
  let y=298;
  for(const g of groups){
    const rows=a.filter(r=>r.dir===g.dir).sort((a,b)=>a.ratio-b.ratio);
    const slots=[];
    let points=rows.map(r=>{const x=xx(r.ratio);let lane=0;while(slots[lane]!==undefined&&x-slots[lane]<16)lane++;slots[lane]=x;return {...r,x,lane}});
    const h=Math.max(80,slots.length*19+32);
    b+=rect(36,y,1128,h,"#f5f7f9","none",5)+t(49,y+28,g.label,16,{b:true,c:g.color})+t(49,y+51,rows.length+"개",14,{c:C.muted});
    for(let j=0;j<=lim;j++)b+=l(xx(j),y+6,xx(j),y+h-6,j===1?C.ink:C.grid,j===1?1.5:1,j===1?"5 4":"");
    for(const p of points){
      const yy=y+19+p.lane*19;
      if(g.dir===0)b+=dot(p.x,yy,6,C.white,g.color,1.6);
      else if(p.robust)b+=rect(p.x-5.5,yy-5.5,11,11,g.color,"none",1);
      else b+=dot(p.x,yy,5.7,g.color,C.white,.7);
    }
    y+=h+9;
  }
  for(let j=0;j<=lim;j++)b+=t(xx(j),y+17,j+"배",13,{a:"middle",c:C.muted});
  b+=t(xx(1),y+41,"과거 일반적 연간 변동과 같은 크기",12,{a:"middle",c:C.muted});
  b+=t(36,y+73,`33개 중 ${a.filter(r=>r.ratio>1).length}개가 1배 초과. 그러나 가설과 같은 방향 ${a.filter(r=>r.dir===1).length}개 중 방향이 유지된 지표는 ${a.filter(r=>r.dir===1&&r.robust).length}개.`,16,{b:true});
  return svg(y+205,"가설 방향의 변화는 얼마나 크고 일관됐나?","중심 지표 33개 · 확보 전체 기간 전후 평균 차이와 과거 변동성 비교",b,"출처: results/stability/recent_changes.csv",["한 점은 한 지표. 세로 위치는 겹침 방지용으로 수치 의미 없음. 사각형은 비교 기간 변경과 관측 하나 제외 모두에서 방향 유지.","배율은 서로 다른 단위의 상대적 크기를 비교하는 기술적 지표이며 1배는 유의성 기준이 아님.","중첩된 점수 기준을 포함하므로 독립 시험 수·부정행위 증거의 수가 아님."]);
}

function tvdData(d){
  return d.shape.filter(primary).map(r=>{
    const a=d.atvd.filter(x=>x["시험"]===r["시험"]&&x["과목"]===r["과목"]&&x["구간체계"]===r["구간체계"]&&x["수준"]==="L1");
    const past=a.filter(x=>+x["시행연도"]<=2022),recent=a.filter(x=>+x["시행연도"]>=2023).map(x=>({year:+x["시행연도"],value:+x["TVD_pp"]})).sort((a,b)=>a.year-b.year);
    const max=Math.max(...past.map(x=>+x["TVD_pp"]));
    ok(past.length>=4&&recent.length>=2&&Math.abs(max-+r["연간TVD최대_pp"])<.000001,"TVD peak");
    return {r,max,recent};
  });
}

function tvdFigure(d){
  const a=tvdData(d);
  const count=a.filter(q=>q.recent.some(v=>v.value>q.max+1e-8)).length;
  let b=rect(36,99,1128,52,"#f3f6f8","none",5)+t(52,131,`중심 분포 ${a.length}개 중 ${count}개만 최근에 과거 최대 분포 변화량을 초과`,21,{b:true});
  b+=rect(36,169,15,14,C.bar)+t(59,181,"과거 최대",14)+rect(232,169,15,14,C.recent)+t(255,181,"최근 연간 분포 변화",14)+t(566,181,"* 과거 최대 초과 · TVD에는 성적 상승·하락 방향이 없음",14,{c:C.muted});
  a.forEach((q,i)=>{
    const x=36+i%2*574,y=205+Math.floor(i/2)*249,w=554,h=233,px=x+104,pw=w-198,py=y+78,scale=Math.max(q.max,...q.recent.map(v=>v.value))*1.12,xx=v=>px+pw*v/scale;
    b+=rect(x,y,w,h,C.white,C.grid,6)+t(x+15,y+26,short(q.r["시험"])+" "+q.r["과목"],18,{b:true})+t(x+15,y+48,q.r["구간체계"]+" 구간 · "+(q.recent.some(v=>v.value>q.max)?"과거 최대 초과":"과거 최대 이내"),13,{b:true,c:C.muted});
    b+=l(xx(q.max),py-15,xx(q.max),py+3*33+19,C.ink,1.4,"4 4")+t(x+15,py+4,"과거 최대",13,{b:true})+rect(px,py-10,xx(q.max)-px,18,C.bar,"none",2)+t(x+w-12,py+4,f(q.max)+"%p",13,{a:"end",b:true});
    for(let j=0;j<3;j++){
      const yr=2023+j,v=q.recent.find(v=>v.year===yr),yy=py+(j+1)*33;
      b+=t(x+15,yy+4,yr+"년",13);
      if(!v){b+=t(px,yy+4,"비교 제외",12,{c:C.muted});continue;}
      const ex=v.value>q.max+1e-8;
      b+=rect(px,yy-10,xx(v.value)-px,18,C.recent,ex?C.ink:"none",2)+t(x+w-12,yy+4,f(v.value)+"%p"+(ex?" *":""),13,{a:"end",b:ex});
    }
    b+=t(x+15,y+h-11,"막대는 같은 시험 안에서 비교",11,{c:C.muted});
  });
  return svg(806,"전체 성적분포도 과거보다 크게 바뀌었나?","TVD(총변동거리): 점수 구간별 비율 차이 절댓값 합의 절반",b,"출처: results/distributions/annual_tvd.csv · results/stability/distribution_stability.csv",["회색은 2022년까지 관측한 최대 전년 대비 TVD. 최근 막대는 각 연도의 전년 대비 TVD.","TVD가 클수록 분포 모양의 차이가 크며 성적의 상승·하락을 뜻하지 않음. 다른 구간 폭·시험의 절대 크기를 순위화하지 않음.","회계사 2025년은 시험체계 개편으로 비교 제외. 과거 최대 초과는 통계적 유의성 검정이 아님."]);
}

function matchedData(d){
  const all=[];
  for(const [pre,post] of [[3,2],[2,2]])for(const q of d.rec.filter(primary)){
    const a=series(d,q),m=new Map(a.map(r=>[r.yr,r.v]));
    function change(start){
      const l=Array.from({length:pre},(_,i)=>m.get(start+i)),r=Array.from({length:post},(_,i)=>m.get(start+pre+i));
      if(![...l,...r].every(Number.isFinite))return null;
      return mean(r)-mean(l);
    }
    const hist=[];
    for(let start=2016;start+pre+post-1<=2022;start++){
      const v=change(start);if(v!==null)hist.push({start,end:start+pre+post-1,boundary:start+pre,value:v});
    }
    const actual=change(2023-pre);
    ok(actual!==null&&hist.length>=2,"matched windows "+key(q));
    const max=Math.max(...hist.map(r=>Math.abs(r.value)));
    all.push({q,pre,post,hist,actual,max,over:Math.abs(actual)>max+1e-7,dir:observedDirection(q,actual)});
  }
  ok(all.length===66,"matched comparison count");
  return all;
}

function matchedFigure(d){
  const all=matchedData(d);let b=t(36,112,"2023년 경계와 과거의 가상 경계를 같은 길이로 비교",18,{b:true});
  const palette=[C.inc,C.dec,C.neutral,"#e2e7ec"];
  for(let i=0;i<2;i++){
    const pre=i===0?3:2,a=all.filter(r=>r.pre===pre),over=a.filter(r=>r.over),counts=[over.filter(r=>r.dir===1).length,over.filter(r=>r.dir===-1).length,over.filter(r=>r.dir===0).length,a.length-over.length];
    const x=36+i*574,w=554,y=130;
    b+=rect(x,y,w,186,C.white,C.grid,6)+t(x+15,y+25,pre+"년 대 2년",18,{b:true})+t(x+15,y+50,(pre===3?"2020–2022년":"2021–2022년")+" vs 2023–2024년",14,{c:C.muted})+t(x+15,y+80,`과거 최대 초과 ${over.length} / ${a.length}개`,22,{b:true});
    let lx=x+15;counts.forEach((v,j)=>{const bw=(w-30)*v/a.length;b+=rect(lx,y+96,bw,25,palette[j]);if(bw>21)b+=t(lx+bw/2,y+113,v,13,{a:"middle",b:true,c:j===1?"white":C.ink});lx+=bw;});
    b+=t(x+15,y+143,`상승 ${counts[0]} · 하락 ${counts[1]} · 유보 ${counts[2]} · 미초과 ${counts[3]}`,14,{b:true})+t(x+15,y+168,`과거 비교 가능 구간 ${Math.min(...a.map(r=>r.hist.length))}–${Math.max(...a.map(r=>r.hist.length))}개`,13,{c:C.muted});
  }
  b+=t(36,352,"대표 사례: 3년 대 2년 비교",18,{b:true})+rect(556,340,15,14,C.bar)+t(580,352,"과거 같은 길이 비교의 최대 차이",14)+rect(850,340,9,14,C.inc)+rect(859,340,9,14,C.dec)+t(876,352,"2023년 전후 차이",14);
  const spec=[["수능 본시험","영어","1등급"],["고3 7월 학력평가","영어","1등급"],["세무사 1차","세법학개론","평균"],["TOEIC L&R","국내 정기시험 연간","평균"]];
  spec.forEach(([ex,s,m],i)=>{
    const q=all.find(r=>r.pre===3&&match(r.q,ex,s,m));ok(q,"matched example");
    const y=377+i*77,px=437,pw=542,lim=Math.max(q.max,Math.abs(q.actual),.01)*1.07,xx=v=>px+pw*v/lim;
    const col=directionColor(q.q,q.actual),u=q.q["차이단위"];
    b+=t(36,y+15,full(q.q),15,{b:true})+t(36,y+38,`과거 비교 ${q.hist.length}개 구간`,12,{c:C.muted});
    b+=rect(px,y,xx(q.max)-px,19,C.bar,"none",2)+t(1164,y+15,f(q.max)+" "+u,14,{a:"end"});
    b+=rect(px,y+25,xx(Math.abs(q.actual))-px,19,col,q.over?C.ink:"none",2)+t(1164,y+40,sign(q.actual)+" "+u+(q.over?" *":""),14,{a:"end",b:true,c:col});
    b+=l(xx(q.max),y-4,xx(q.max),y+46,C.ink,1,"4 4");
  });
  return svg(790,"같은 길이로 비교해도 최근 성적 변화가 이례적인가?","과거 관측 구간 안에서 같은 방식으로 전후 평균 차이를 반복 계산",b,"출처: results/distributions/annual.csv · annual_bins.csv · results/summary/annual.csv",["회색: 과거 동일 길이 비교의 최대 절대차이. 색 막대: 실제 전후 차이의 크기, 숫자는 부호 유지. 별표는 과거 최대 초과.","각 비교는 2022년까지 연속 연도가 모두 있는 구간만 사용. 2025년은 길이를 맞추기 위해 제외.","과거 구간 수가 2–4개이고 서로 중첩됨. 탐색적 비교이며 가설 검정 또는 인과효과 추정이 아님."]);
}

function tailData(d){
  const a=[];
  for(const lo of d.rec.filter(r=>["7–9등급","40점 미만"].includes(r["지표"])&&r["과목"]!=="전과목 평균")){
    const hi=d.rec.find(r=>match(r,lo["시험"],lo["과목"],lo["지표"]==="7–9등급"?"1–3등급":"80점 이상"));
    ok(hi&&lo["과거시행연도"]===hi["과거시행연도"]&&lo["최근시행연도"]===hi["최근시행연도"],"tail pair "+key(lo));
    const shape=d.shape.find(r=>r["시험"]===lo["시험"]&&r["과목"]===lo["과목"]&&r["구간체계"]===(lo["지표"]==="7–9등급"?"9등급":"10점"));
    ok(shape,"tail shape");
    a.push({lo,hi,shape,x:+lo["차이"],y:+hi["차이"],central:primary(shape),kind:lo["지표"]==="7–9등급"?"grade":"cpa"});
  }
  ok(a.length===9&&a.filter(r=>r.central).length===4,"tail count");return a;
}

function tailColor(q){return q.x<0&&q.y>0?C.inc:q.x>0&&q.y<0?C.dec:C.neutral}

function tailPanel(a,x,y,kind){
  const w=554,h=490,px=x+78,py=y+68,pw=420,ph=260,lim=Math.max(5,Math.ceil(Math.max(...a.flatMap(q=>[Math.abs(q.x),Math.abs(q.y)]))/5)*5);
  const xx=v=>px+pw*(v+lim)/(2*lim),yy=v=>py+ph*(lim-v)/(2*lim);
  let b=rect(x,y,w,h,C.white,C.grid,6)+t(x+15,y+25,kind==="grade"?"수능·학력평가":"공인회계사 1차",18,{b:true})+t(x+15,y+47,kind==="grade"?"하위 7–9등급 / 상위 1–3등급":"하위 40점 미만 / 상위 80점 이상",13,{c:C.muted});
  b+=rect(px,py,pw/2,ph/2,"#f9f3e5")+rect(xx(0),yy(0),pw/2,ph/2,"#eaf1f8");
  for(let v of [-lim,-lim/2,0,lim/2,lim]){
    b+=l(xx(v),py,xx(v),py+ph,v===0?C.ink:C.grid,v===0?1.5:1)+t(xx(v),py+ph+17,String(v),11,{a:"middle",c:C.muted});
    b+=l(px,yy(v),px+pw,yy(v),v===0?C.ink:C.grid,v===0?1.5:1)+t(px-7,yy(v)+4,String(v),11,{a:"end",c:C.muted});
  }
  b+=t(px+8,py+17,"상위 증가·하위 감소",12,{b:true,c:C.inc})+t(px+pw-8,py+17,"양쪽 증가",12,{a:"end",c:C.muted})+t(px+8,py+ph-8,"양쪽 감소",12,{c:C.muted})+t(px+pw-8,py+ph-8,"상위 감소·하위 증가",12,{a:"end",b:true,c:C.dec});
  b+=t(px+pw/2,py+ph+36,"하위권 비율 변화 (%p)",13,{a:"middle",b:true})+t(px,py-9,"상위권 비율 변화 (%p)",12,{b:true});
  a.forEach((q,i)=>{
    const X=xx(q.x),Y=yy(q.y);b+=dot(X,Y,9,tailColor(q),C.white,1.2)+t(X,Y+4,i+1,10,{a:"middle",b:true,c:"white"});
    const label=kind==="grade"?short(q.lo["시험"])+" "+q.lo["과목"]:q.lo["과목"];
    b+=dot(x+24,y+376+i*22,7,tailColor(q))+t(x+24,y+379+i*22,i+1,9,{a:"middle",c:"white",b:true})+t(x+37,y+380+i*22,label,13,{b:true})+t(x+w-14,y+380+i*22,`하위 ${sign(q.x)} / 상위 ${sign(q.y)} %p`,13,{a:"end"});
  });
  return b;
}

function tailsFigure(d,use){
  const a=tailData(d).filter(r=>r.central===use),grade=a.filter(r=>r.kind==="grade"),cpa=a.filter(r=>r.kind==="cpa");
  let b=rect(36,100,1128,48,"#f3f6f8","none",5)+t(52,130,`상·하위권이 모두 증가한 경우: ${a.filter(q=>q.x>0&&q.y>0).length}/${a.length}개 시험·과목`,19,{b:true});
  b+=tailPanel(grade,36,167,"grade")+tailPanel(cpa,610,167,"cpa");
  return svg(750,"상위권과 하위권 비중이 동시에 늘었나?",(use?"중심 분포 4개":"보조 분포 5개")+" · 확보 전체 과거와 최근 기간의 비율 차이",b,"출처: results/stability/recent_changes.csv · distribution_stability.csv",["각 점은 시험·과목의 두 비율 변화. 기존 중심 분포 분류에 따라 본문/부록을 나눔(개별 기준점의 안정성 판정과 별개).","황금색은 상위 증가·하위 감소, 파랑은 상위 감소·하위 증가, 양쪽 증가/감소는 회색.","상·하위권 동반 증가만으로 성적 양극화나 부정행위의 원인을 판단하지 않음."]);
}

function pairData(d){
  const a=[];
  for(const m of d.rec.filter(r=>r["지표"]==="평균")){
    const f=d.rec.find(r=>match(r,m["시험"],m["과목"],"과락률"));
    if(!f||m["과거시행연도"]!==f["과거시행연도"]||m["최근시행연도"]!==f["최근시행연도"])continue;
    a.push({m,f,x:+m["차이"],y:+f["차이"],central:primary(m)&&primary(f)});
  }
  ok(a.length===22&&a.filter(r=>r.central).length===5,"paired count");
  return a;
}

function pairColor(q){return q.x>0&&q.y<0?C.inc:q.x<0&&q.y>0?C.dec:C.neutral}

function pairedFigure(d){
  const a=pairData(d),lim=25,px=180,py=185,pw=800,ph=350,xx=v=>px+(v+10)/20*pw,yy=v=>py+(lim-v)/(2*lim)*ph;
  ok(a.every(r=>Math.abs(r.x)<=10&&Math.abs(r.y)<=lim),"pair axis range");
  let b=rect(36,100,1128,48,"#f3f6f8","none",5)+t(52,130,`22과목: 평균 하락·과락률 증가 ${a.filter(r=>r.x<0&&r.y>0).length}개 · 반대 ${a.filter(r=>r.x>0&&r.y<0).length}개 · 상충 ${a.filter(r=>r.x*r.y>=0).length}개`,19,{b:true});
  b+=rect(px,py,pw/2,ph/2,"#eaf1f8")+rect(xx(0),yy(0),pw/2,ph/2,"#f9f3e5");
  for(let v=-10;v<=10;v+=5)b+=l(xx(v),py,xx(v),py+ph,v===0?C.ink:C.grid,v===0?1.5:1)+t(xx(v),py+ph+21,v,12,{a:"middle",c:C.muted});
  for(let v=-20;v<=20;v+=10)b+=l(px,yy(v),px+pw,yy(v),v===0?C.ink:C.grid,v===0?1.5:1)+t(px-10,yy(v)+4,v,12,{a:"end",c:C.muted});
  b+=t(px,py-12,"과락률 변화 (%p)",14,{b:true})+t(px+pw/2,py+ph+43,"평균 점수 변화 (점)",15,{a:"middle",b:true});
  b+=t(px+12,py+23,"평균 하락 · 과락률 증가",14,{b:true,c:C.dec})+t(px+pw-12,py+23,"상충",13,{a:"end",c:C.muted})+t(px+12,py+ph-12,"상충",13,{c:C.muted})+t(px+pw-12,py+ph-12,"평균 상승 · 과락률 감소",14,{a:"end",b:true,c:C.inc});
  a.forEach(q=>{let X=xx(q.x),Y=yy(q.y),c=pairColor(q);b+=q.central?dot(X,Y,7.5,c,C.ink,1.4):dot(X,Y,5.5,C.white,c,1.8);});
  b+=dot(36,597,7,C.dec,C.ink,1.2)+t(50,602,"두 지표 모두 중심",14)+dot(304,597,5.5,C.white,C.neutral,1.5)+t(317,602,"한쪽 이상 보조",14)+t(1164,602,"두 지표 모두 중심인 5과목은 모두 평균 하락·과락률 증가",14,{a:"end",b:true});
  return svg(703,"평균 점수와 과락률은 함께 어떻게 변했나?","보조 다변량 분석 · 두 지표의 실제 비교 연도가 같은 과목만 사용",b,"출처: results/stability/recent_changes.csv",["가로축 평균 점수 변화, 세로축 과락률 변화. 과락률은 축을 반전하지 않음.","평균과 과락률은 같은 성적 분포에서 나온 연관 지표이며 두 개의 독립적인 증거로 합산할 수 없음."]);
}

function periodData(d){
  const a=d.rec.filter(primary).map(q=>{
    const vals=series(d,q),m=new Map(vals.map(r=>[r.yr,r.v]));
    const old=[...m.keys()].filter(y=>y<=2022).sort((a,b)=>a-b);
    const windows=[[[2020,2021,2022],[2023,2024]],[[2020,2021,2022],[2023,2024,2025]],[old,[2023,2024]],[old,[2023,2024,2025]]];
    const result=windows.map(([l,r])=>[...l,...r].every(y=>m.has(y))?mean(r.map(y=>m.get(y)))-mean(l.map(y=>m.get(y))):null);
    ok(result.some(v=>v!==null)&&Math.abs(result[result[3]===null?2:3]-+q["차이"])<.000002,"sensitivity full "+key(q));return {q,result};
  });
  return a;
}

function sensitivityFigure(d){
  const a=periodData(d),x0=462,cw=158,rh=29;
  let b=t(36,107,"색: 성적 방향 · 칸의 수치: 실제 차이(점 또는 %p) · 대시: 비교 불가",15,{c:C.muted});
  ["공통·2024","공통·2025","전체·2024","전체·2025"].forEach((s,i)=>b+=t(x0+(i+.5)*cw,145,s,14,{a:"middle",b:true}));
  b+=t(36,145,"시험 · 과목 · 지표",14,{b:true})+t(1164,145,"방향 유지",13,{a:"end",b:true});
  a.forEach((r,i)=>{
    const y=158+i*rh;b+=t(36,y+19,full(r.q),13,{b:i===0})+t(435,y+19,r.q["차이단위"],12,{a:"end",c:C.muted});
    r.result.forEach((v,j)=>{
      const color=v===null?"#eef1f4":directionColor(r.q,v),x=x0+j*cw;
      b+=rect(x+2,y,cw-4,rh-3,color,"none",3);
      b+=t(x+cw/2,y+18,v===null?"—":sign(v),13,{a:"middle",b:true,c:v===null?C.muted:color===C.dec?"white":C.ink});
    });
    b+=t(1164,y+19,scoreDirection(r.q)===0?"유보":robust(r.q)?"유지":"변경 가능",12,{a:"end",b:robust(r.q),c:C.muted});
  });
  return svg(158+a.length*rh+105,"비교 기간을 바꾸면 성적 변화의 방향도 바뀌나?","중심 지표 33개 · 고정 과거 2020–2022년 / 전체 확보 과거와 최근 2025년 포함 여부",b,"출처: results/distributions/annual.csv · annual_bins.csv · results/summary/annual.csv · results/stability/recent_changes.csv",["오른쪽의 유지 판정은 비교 기간 변경과 관측 하나 제외 모두에서 방향 유지. 중위권 등은 방향 유보.","회계사 2025년은 개편으로 비교 불가. 색은 가설 방향만 표현하며 인과 추론에 사용하지 않음."]);
}

function csvOutput(header,rows){
  const quote=v=>{const s=v===null||v===undefined?"":String(v);return /[",\r\n]/.test(s)?'"'+s.replaceAll('"','""')+'"':s};
  return [header,...rows].map(row=>row.map(quote).join(",")).join("\n")+"\n";
}

function newFigures(d){
  return {"main/12_synthesis.svg":synthesis(d),"main/13_tvd_history.svg":tvdFigure(d),"main/14_matched_periods.svg":matchedFigure(d),"main/15_tails.svg":tailsFigure(d,true),"appendix/15_tails.svg":tailsFigure(d,false),"appendix/16_mean_failure_scatter.svg":pairedFigure(d),"appendix/17_period_sensitivity.svg":sensitivityFigure(d)};
}

function supportingTables(d){
  const meta=r=>[r["시험"],r["과목"],r["지표"],r["차이단위"]];
  return {
    "support/relative_change.csv":csvOutput(["시험","과목","지표","차이단위","전후차이","과거중앙변동대비","성적방향","기간및관측제외방향유지"],ratioData(d).map(x=>[...meta(x.r),x.r["차이"],x.ratio,x.dir===1?"상승":x.dir===-1?"하락":"유보",x.dir===0?"유보":x.robust?"유지":"변경 가능"])),
    "support/matched_periods.csv":csvOutput(["시험","과목","지표","차이단위","과거기간길이","최근기간길이","실제과거기간","실제최근기간","과거비교구간수","과거구간별변화","과거최대절대차이","실제전후차이","최대초과","성적방향"],matchedData(d).map(x=>[...meta(x.q),x.pre,x.post,`${2023-x.pre}–2022`,"2023–2024",x.hist.length,x.hist.map(r=>`${r.start}–${r.end}:${f(r.value,6)}`).join(" | "),f(x.max,6),f(x.actual,6),x.over?"초과":"이내",x.dir===1?"상승":x.dir===-1?"하락":"유보"])),
    "support/tvd_history.csv":csvOutput(["시험","과목","구간체계","과거최대_TVD_pp","최근연도","연간TVD_pp","과거최대초과"],tvdData(d).flatMap(x=>x.recent.map(r=>[x.r["시험"],x.r["과목"],x.r["구간체계"],f(x.max,8),r.year,f(r.value,8),r.value>x.max?"초과":"이내"]))),
    "support/tails.csv":csvOutput(["시험","과목","분포분류","하위지표","상위지표","과거관측","최근관측","하위차이_pp","상위차이_pp","하위지표판정","상위지표판정"],tailData(d).map(x=>[x.lo["시험"],x.lo["과목"],x.shape["판정"],x.lo["지표"],x.hi["지표"],x.lo["과거시행연도"],x.lo["최근시행연도"],x.x,x.y,x.lo["판정"],x.hi["판정"]])),
    "support/mean_failure_pairs.csv":csvOutput(["시험","과목","과거관측","최근관측","평균차이_점","과락률차이_pp","평균판정","과락률판정"],pairData(d).map(x=>[x.m["시험"],x.m["과목"],x.m["과거시행연도"],x.m["최근시행연도"],x.x,x.y,x.m["판정"],x.f["판정"]])),
    "support/period_sensitivity.csv":csvOutput(["시험","과목","지표","차이단위","공통2024","공통2025","전체과거2024","전체과거2025","비교기간방향유지","관측하나제외방향유지"],periodData(d).map(x=>[...meta(x.q),...x.result.map(v=>v===null?"":f(v,6)),x.q["비교기간방향유지"],x.q["관측하나제외방향유지"]]))
  };
}

const D=Object.fromEntries(Object.entries(paths).map(([k,p])=>[k,parse(fs.readFileSync(path.join(ROOT,p),"utf8"))]));
const figures={...generate(D),...newFigures(D),...supportingTables(D)},out=path.join(ROOT,"results/figures");
if(process.argv.includes("--check")){for(const [p,s] of Object.entries(figures))if(fs.readFileSync(path.join(out,p),"utf8")!==s)throw Error("Figure differs: "+p);console.log("Verified "+Object.keys(figures).length+" generated SVG/CSV files");}else{for(const [p,s] of Object.entries(figures)){const dest=path.join(out,p);fs.mkdirSync(path.dirname(dest),{recursive:true});fs.writeFileSync(dest,s,"utf8");}console.log("Generated "+Object.keys(figures).length+" SVG/CSV files");}
