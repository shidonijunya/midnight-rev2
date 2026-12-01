/* Extra games; uses the existing canvas, audio, and open-table transport. */
const EXTRA={
 bow:['Arco e flecha','Aponte com o mouse ou toque e solte a flecha enquanto o alvo oscila. 5 disparos por lado; até 10 pontos por flecha.'],
 forge:['Ferraria','Escolha o ponto brilhante da lâmina e martele no momento correto. Cinco golpes por lado, até 100 pontos por golpe.'],
 poker:['Pôquer de dados','Cinco d6. Marque os dados que deseja rerrolar uma vez ou mantenha a mão. Primeiro a ganhar duas mãos vence.'],
 drink:['Competição de bebida','Disputa fictícia: d20 contra dificuldade crescente. Ao fim de cada rodada, quem tiver pelo menos duas falhas e mais falhas que o outro perde.'],
 strength:['Teste de força','Trave a potência e depois a precisão (centro da segunda barra). Três golpes por jogador; vale o maior resultado. Empate: morte súbita.']
};
const extraFresh=()=>({turn:0,round:1,winner:null,log:[],scores:[0,0],shots:[[],[]],hands:[[],[]],stage:'first',wins:[0,0],fails:[0,0]});
let extraAim={x:.5,y:.5}, extraClock=performance.now(), strengthPower=null, selectedDice=new Set();
const extraLimits={bow:5,forge:5,strength:3},handNames=['Carta alta','Par','Dois pares','Trinca','Sequência','Full house','Quadra','Cinco iguais'];
function extraPhase(){return ((performance.now()-extraClock)/1800)%1}
function triangle(p){return 1-Math.abs(2*p-1)}
function bowTarget(n,i,p){const w=[-.09,.07,.12,-.08,.04][n%5]*(i===0?1:-1);return [.5+.13*Math.sin(p*Math.PI*2)+w,.5+.09*Math.cos(p*Math.PI*2)]}
function handRank(h){const m={};h.forEach(v=>m[v]=(m[v]||0)+1);const a=Object.entries(m).map(([v,n])=>[n,+v]).sort((a,b)=>b[0]-a[0]||b[1]-a[1]);const ns=a.map(x=>x[0]).join(','), seq=Object.keys(m).map(Number).sort((a,b)=>a-b).join(',');const straight=seq==='1,2,3,4,5'||seq==='2,3,4,5,6';const cat=ns==='5'?7:ns==='4,1'?6:ns==='3,2'?5:straight?4:ns==='3,1,1'?3:ns==='2,2,1'?2:ns==='2,1,1,1'?1:0;return [cat,...(straight?[Math.max(...h)]:a.map(x=>x[1]))]}
function cmpRank(a,b){for(let i=0;i<Math.max(a.length,b.length);i++){let d=(a[i]||0)-(b[i]||0);if(d)return Math.sign(d)}return 0}
function resetExtraInput(){extraClock=performance.now();strengthPower=null;selectedDice.clear()}
function extraControl(kind,extra={}){
 if(busy||states[game].winner!==null)return;
 const i=states[game].turn;
 if(sync){send(kind,i,extra);return}
 localExtra(kind,extra);
}
function extraSkill(){
 const p=extraPhase(),v=triangle(p);
 if(game==='bow')extraControl('skill',{x:extraAim.x,y:extraAim.y,phase:p});
 else if(game==='forge')extraControl('skill',{x:extraAim.x,power:v});
 else if(strengthPower===null){strengthPower=v;extraClock=performance.now();refresh()}
 else{extraControl('skill',{power:strengthPower,precision:v})}
}
function extraRefresh(){
 const s=states[game], i=s.turn,n=names(),done=s.winner!==null;
 $('round').textContent=game==='poker'||game==='drink'?'Rodada '+s.round:'Tentativas: '+s.shots[0].length+' / '+s.shots[1].length;
 $('diceWrap').hidden=!['poker','drink'].includes(game);
 $('extraControls').hidden=false;
 const box=$('extraControls');box.replaceChildren();
 if(game==='poker'){
   if(s.stage==='second'&&!done){let label=document.createElement('p');label.textContent='Selecione os dados para trocar:';box.append(label);let row=document.createElement('div');row.className='controls';s.hands[i].forEach((v,j)=>{let b=document.createElement('button');b.textContent='⚄ '+v;b.className=selectedDice.has(j)?'primary':'';b.disabled=busy;b.onclick=()=>{selectedDice.has(j)?selectedDice.delete(j):selectedDice.add(j);refresh()};row.append(b)});box.append(row)}
   if(s.stage==='done')btn('Próxima mão',()=>extraControl('next'),true,busy||done);
   else if(s.stage==='first')btn('Rolar 5d6 · '+n[i],()=>extraControl('roll'),true,busy||done);
   else btn(selectedDice.size?'Rerrolar '+selectedDice.size+' dado(s)':'Manter mão',()=>extraControl('reroll',{indices:[...selectedDice].sort()}),true,busy||done);
 }else if(game==='drink'){btn('Rolar d20 · '+n[i],()=>extraControl('roll'),true,busy||done);box.textContent='CD atual: '+Math.min(19,7+2*(s.round-1))+' · Falhas: '+s.fails.join(' / ')}
 else{
   let instructions=document.createElement('p');instructions.id='skillHint';instructions.textContent=game==='bow'?'Mire no alvo com mouse/toque.':game==='forge'?'Clique na região brilhante da lâmina; acerte a faixa quente.':strengthPower===null?'Trave a maior potência.':'Acerte o centro da precisão.';box.append(instructions);
   if(game!=='bow'){let meter=document.createElement('div');meter.className='meter power';let mark=document.createElement('i');mark.id='extraMarker';if(game==='forge'||strengthPower!==null){let target=document.createElement('span');let center=game==='forge'?[.62,.56,.67,.60,.53][s.shots[i].length%5]:.5;target.style.cssText='position:absolute;top:0;bottom:0;left:'+((center-.04)*100)+'%;width:8%;border:2px solid #fff2ad;background:#fff2ad33;border-radius:4px';meter.append(target)}meter.append(mark);box.append(meter)}
   btn(game==='bow'?'Disparar · '+n[i]:game==='forge'?'Martelar · '+n[i]:strengthPower===null?'Travar potência · '+n[i]:'Golpear · '+n[i],extraSkill,true,busy||done);
 }
 for(let j=0;j<2;j++){let e=$('score'+j);e.querySelector('span').textContent=n[j];e.querySelector('strong').textContent=game==='drink'?s.scores[j]+' ✓':s.scores[j];e.classList.toggle('turn',j===i&&!done)}
 setStatus(done?n[s.winner]+' venceu!':busy?'Jogada em andamento…':'Vez de '+n[i]+'.');
 $('history').replaceChildren(...s.log.map(x=>{let li=document.createElement('li');li.textContent=x;return li}));
}
function drawExtra(){
 const s=states[game],i=s.turn,n=s.shots[i].length,p=extraPhase(),v=triangle(p);
 bg(game==='bow'||game==='strength');
 if(game==='bow'){
   let [tx,ty]=s.flight?[s.flight.tx,s.flight.ty]:bowTarget(n,i,p);let x=tx*1000,y=ty*490;
   for(let r of [166,132,98,64,30])ellipse(x,y,r,r*.49,['#a98752','#ded3ad','#527a9c','#a74135','#d5b358'][[166,132,98,64,30].indexOf(r)],'#342b22',2);
   for(let sh of s.shots.flat()){let a=(tx+sh.x-sh.tx)*1000,b=(ty+sh.y-sh.ty)*490;line(a-18,b+12,a,b,colors[sh.player],4)}
   let ax=extraAim.x*1000,ay=extraAim.y*490;line(ax-15,ay,ax+15,ay,'#fff',2);line(ax,ay-15,ax,ay+15,'#fff',2);
   if(s.flight){let f=s.flight,t=f.t;line(lerp(100,f.x*1000,t)-45,lerp(425,f.y*490,t),lerp(100,f.x*1000,t),lerp(425,f.y*490,t),colors[f.player],5)}
 }else if(game==='forge'){
   poly([[205,340],[795,340],[730,385],[270,385]],'#545654','#242522',5);poly([[395,380],[605,380],[640,445],[360,445]],'#424443');
   let grad=ctx.createLinearGradient(230,0,760,0);grad.addColorStop(0,'#ad482a');grad.addColorStop(.5,'#fbb349');grad.addColorStop(1,'#b24326');poly([[200,274],[730,274],[825,292],[730,310],[200,310]],grad,'#a66b32',3);
   let tx=[.25,.4,.58,.72,.5][n%5]*1000;ellipse(tx,292,23,23,'#fff3ae66','#ffdf8d',3);
   let x=extraAim.x*1000;line(x,250,x,330,'#fff',2);
   let hit=s.flight, hx=hit?hit.x*1000:x,hy=hit?lerp(105,265,Math.sin(Math.PI*hit.t)):105;line(hx-65,hy-50,hx+20,hy+30,'#836042',15);poly([[hx-24,hy-30],[hx+42,hy-30],[hx+42,hy+10],[hx-24,hy+10]],'#a8a6a0','#333',4);
   if(hit){for(let k=0;k<8;k++)line(hx,292,hx+Math.cos(k)*70*hit.t,292+Math.sin(k)*70*hit.t,'#ffce65',3)}
 }else if(game==='poker'){
   for(let j=0;j<2;j++){text(names()[j],250+j*500,95,colors[j],26);let h=s.hands[j];h.forEach((d,k)=>{let x=90+j*500+k*78;poly([[x,165],[x+62,165],[x+62,227],[x,227]],'#d5c29d','#59472f',3);text(String(d),x+31,207,'#302820',28)});text(h.length?handNames[handRank(h)[0]]:'Aguardando dados',250+j*500,275,colors[j],22)}
 }else if(game==='drink'){
   for(let j=0;j<2;j++){let x=270+j*460;ctx.save();ctx.translate(x,0);ctx.rotate((j?1:-1)*Math.min(s.fails[j],5)*.035);ellipse(0,170,64,70,j?'#9b7761':'#829a9d','#34312a',4);poly([[-95,250],[95,250],[125,380],[-125,380]],j?'#624335':'#394e57','#292623',5);ctx.restore();let tilt=s.flight&&s.flight.player===j?Math.sin(Math.PI*s.flight.t)*45:0;poly([[x-35,330-tilt],[x+35,330-tilt],[x+25,410-tilt],[x-25,410-tilt]],'#a48651','#543b27',4);text('Falhas: '+s.fails[j],x,65,colors[j],24)}
 }else{
   line(690,100,690,420,'#604e37',35);for(let k=0;k<=10;k++)line(665,420-k*30,715,420-k*30,'#ae9570',2);ellipse(690,82,38,22,'#c6a764','#64502e',3);let val=s.flight?s.flight.points*Math.sin(Math.PI*s.flight.t/2):Math.max(0,...s.scores);ellipse(690,420-val*3,17,12,colors[i],'#eee',2);line(280,360,470,215,'#805b38',22);poly([[415,165],[505,165],[505,235],[415,235]],'#848d8b','#333',4);text('RECORDE',690,470,'#cbb98e',20)
 }
 if(s.winner!==null)text(names()[s.winner]+' VENCEU',500,44,'#e7cf93',28);
 const m=$('extraMarker');if(m)m.style.left=(v*100)+'%';
}
async function extraReplay(event,board){
 const s=states[game];
 if(event.kind==='poker'){if(event.values?.length)await rollDisplay(6,event.values,names()[event.player]);}
 else if(event.kind==='drink'){await rollDisplay(20,event.value,names()[event.player]);await animateFlight(s,{player:event.player},250);sfx(event.fail?'miss':'metal')}
 else {sfx(event.kind==='bow'?'axeFly':'strain');await animateFlight(s,event.shot,420);sfx(event.kind==='bow'?'wood':event.kind==='forge'?'metal':event.shot.points>=95?'ringer':'hit')}
 resetExtraInput();
}
function extraPointer(e){if(!EXTRA[game]||!['bow','forge'].includes(game)||busy||(sync&&!canAct()))return;let r=cv.getBoundingClientRect();extraAim={x:clamp((e.clientX-r.left)/r.width,0,1),y:clamp((e.clientY-r.top)/r.height,0,1)}}
async function localExtra(kind,a){
 const s=states[game],i=s.turn,n=s.shots[i].length,g=game;busy=true;refresh();let event={kind:g,player:i}, log=m=>s.log.unshift(m);
 const win=w=>{s.winner=w;log('Vitória: '+names()[w]);sfx('win')};
 try{
 if(extraLimits[g]&&kind==='skill'){
 let pts,shot;
 if(g==='bow'){let [tx,ty]=bowTarget(n,i,a.phase),d=Math.hypot(a.x-tx,a.y-ty);pts=d<=.36?Math.max(0,10-Math.floor(d/.036)):0;shot={x:a.x,y:a.y,tx,ty,dist:d}}
 else if(g==='forge'){let target=[.25,.4,.58,.72,.5][n%5],ideal=[.62,.56,.67,.60,.53][n%5];pts=Math.max(0,Math.round(100*(1-1.7*Math.abs(a.power-ideal)-1.9*Math.abs(a.x-target))));shot={x:a.x,power:a.power,target}}
 else{pts=Math.round(100*a.power*Math.max(0,1-2*Math.abs(a.precision-.5)));shot={power:a.power,precision:a.precision}}
 Object.assign(shot,{player:i,points:pts});event.shot=shot;await extraReplay(event,s);s.shots[i].push(shot);s.scores[i]=g==='strength'?Math.max(s.scores[i],pts):s.scores[i]+pts;log(names()[i]+' · '+pts+' pontos');s.turn=1-i;
 if(s.shots[0].length===s.shots[1].length&&s.shots[0].length>=extraLimits[g]){if(s.scores[0]!==s.scores[1])win(+(s.scores[1]>s.scores[0]));else if(g==='strength'){let [a,b]=s.shots.map(x=>x.at(-1).points);if(a!==b)win(+(b>a))}}
 }else if(g==='drink'&&kind==='roll'){
 let dc=Math.min(19,7+2*(s.round-1)),v=die(20),fail=v<dc;Object.assign(event,{value:v,fail});await extraReplay(event,s);s.fails[i]+=+fail;s.scores[i]+=+!fail;s.shots[i].push({value:v,dc,fail});log(names()[i]+' · d20 '+v+' / CD '+dc+' · '+(fail?'falhou':'resistiu'));s.turn=1-i;if(i===1){let [a,b]=s.fails;if(Math.max(a,b)>=2&&a!==b)win(+(b<a));else s.round++}
 }else if(g==='poker'){
 if(kind==='next'&&s.stage==='done'){s.turn=0;s.stage='first';s.hands=[[],[]];s.round++}
 else if(kind==='roll'&&s.stage==='first'){let h=Array.from({length:5},()=>die(6));event.values=h;await extraReplay(event,s);s.hands[i]=h;s.stage='second';log(names()[i]+' · '+handNames[handRank(h)[0]])}
 else if(kind==='reroll'&&s.stage==='second'){let h=s.hands[i].slice(),v=a.indices.map(()=>die(6));a.indices.forEach((k,j)=>h[k]=v[j]);event.values=v;await extraReplay(event,s);s.hands[i]=h;s.shots[i].push({hand:h});log(names()[i]+' · '+handNames[handRank(h)[0]]);if(i===0){s.turn=1;s.stage='first'}else{let c=cmpRank(handRank(s.hands[0]),handRank(s.hands[1]));if(c){let w=+(c<0);s.scores[w]++;if(s.scores[w]>=2)win(w)}else log('Mão empatada.');s.stage='done'}}
 }
 }finally{busy=false;resetExtraInput();refresh()}
}
