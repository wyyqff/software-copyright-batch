(() => {
  "use strict";
  const root = document.querySelector(".sb[data-fields]");
  if (!root) return;
  const one = selector => root.querySelector(selector);
  const many = selector => [...root.querySelectorAll(selector)];
  const demo = root.dataset.example === "1";
  const fields = JSON.parse(root.dataset.fields);
  const picture = one(".sb-picture");
  const data = one(".sb-data");
  const back = one("[data-backward]"), forward = one("[data-forward]");
  const compare = one("[data-compare]"), mark = one("[data-mark]"), zoom = one("[data-zoom]");
  const steps = many("[data-step]"), shots = many("[data-photo]");
  const outline = one(".sb-outline");
  const titles = ["修改前", "修改生效", "无效输入被拒绝", "纠正后"];
  const pressed = (el,on) => el?.setAttribute("aria-pressed", String(on));
  let stage = 1, selected = 0, previous = false, showing = true, closeUp = false;
  const own = () => previous ? stage-1 : stage;
  const layer = tag => document.createElement(tag);
  const choices = fields.map((field,index) => {
    const btn = layer("button"), label = layer("small"), row = layer("span");
    const count = layer(demo ? "strong" : "code"), suffix = layer("b");
    const state = layer("i"), line = layer("em");
    btn.type="button";
    label.textContent=field.label;
    state.textContent=demo ? (field.keep ? "保持" : "") : (field.issues.length ? "待查" : field.keep ? "保持" : "应变");
    state.classList.toggle("sb-alert",!!field.issues.length);
    label.append(state); suffix.textContent=field.unit || "";
    row.append(count,suffix);
    btn.append(label,row);
    if (!demo) btn.append(line);
    data.append(btn);
    btn.addEventListener("click", () => {selected=index; showing=true; paint();});
    return {btn,count,line};
  });
  function focusImage() {
    if (demo) return;
    const photo=shots[own()], box=fields[selected].boxes[own()];
    outline.hidden=true;
    if (!photo.complete || !photo.naturalWidth || !picture.clientWidth) return;
    const w=photo.naturalWidth, h=photo.naturalHeight, W=picture.clientWidth, H=picture.clientHeight;
    const fit=Math.min(W/w,H/h);
    let s=fit, x=(W-w*s)/2, y=(H-h*s)/2;
    const inFrame=box && box[0]+box[2]>0 && box[1]+box[3]>0 && box[0]<w && box[1]<h;
    const anchor=(win,full,mid) => full<=win ? (win-full)/2 : Math.min(0,Math.max(win-full,win/2-mid));
    if (inFrame && closeUp) {
      s=Math.max(fit,Math.min(Math.max(1,fit*3), W/(box[2]+40), H/(box[3]+40)));
      x=anchor(W,w*s,(box[0]+box[2]/2)*s); y=anchor(H,h*s,(box[1]+box[3]/2)*s);
    }
    function place(el,left,top,width,height) {
      Object.assign(el.style,{left:left+"px",top:top+"px",width:width+"px",height:height+"px"});
    }
    place(photo,x,y,w*s,h*s);
    if (inFrame && showing) {
      place(outline,x+box[0]*s-3,y+box[1]*s-3,box[2]*s+6,box[3]*s+6);
      outline.hidden=false;
    }
  }
  function paint() {
    const n=own(), f=fields[selected];
    pressed(mark,showing);pressed(compare,previous);pressed(zoom,closeUp);
    one("[data-compare] span").textContent=previous?"返回本步":"对照上一步";
    compare.disabled=stage===0; back.disabled=n===0; forward.disabled=n===3;
    root.dataset.stage=n;
    one("[data-order]").textContent="0"+(n+1)+" / 04";
    picture.dataset.target=showing ? String(selected) : "";
    steps.forEach((btn,i)=>pressed(btn,n===i));
    choices.forEach(({btn,count,line},i)=>{
      pressed(btn,i===selected);
      const field=fields[i];
      if (demo) count.textContent=field.readings[n];
      else {
        const lines=field.lines[n];
        count.replaceChildren();
        if (!field.pattern) count.textContent="待核";
        else [...field.pattern].forEach((letter,k)=>{
          const cell=layer("span");
          cell.textContent=letter;
          if (k===n) cell.setAttribute("aria-current","step");
          count.append(cell);
        });
        line.textContent=lines.length>1?"多处命中":lines.length?"表行 "+lines[0]:"未找到";
      }
    });
    if (demo) many("[data-drawing]").forEach((el,i)=>el.style.display=i===n?"":"none");
    else {
      shots.forEach((el,i)=>el.hidden=i!==n);
      focusImage();
    }
    const hint=one(".sb-outcome p"), caption=one(".sb-outcome b");
    const lead=previous?"上一步 · ":"";
    if (demo) {
      caption.textContent=lead+["起点 · 对齐原始报价","已生效 · 报价减少 240 元","已拒绝 · 仍为 1,320 元","已纠正 · 报价增加 120 元"][n];
      hint.textContent=n===2?"7 米超过整面墙的宽度。净宽仍是 2.4 米，费用没有跟着错误输入变化。":f.hint;
    } else {
      caption.textContent=lead+titles[n]+" · "+f.label;
      hint.textContent=f.issues.length?f.issues.join("。")+"。":f.keep?"对照四张原图，确认受保护项与原件一致。":"生效后应改变，拒绝时保留上次结果，纠正后再核对读数与单位。";
      zoom.disabled=!f.boxes[n];
    }
  }
  function move(n){stage=Math.max(0,Math.min(3,n));previous=false;paint();}
  steps.forEach((button,i)=>button.addEventListener("click",()=>move(i)));
  back.addEventListener("click",()=>move(own()-1));
  forward.addEventListener("click",()=>move(own()+1));
  compare.addEventListener("click",()=>{previous=!previous;paint();});
  mark.addEventListener("click",()=>{showing=!showing;paint();});
  zoom?.addEventListener("click",()=>{closeUp=!closeUp;paint();});
  shots.forEach(pic=>pic.addEventListener("load",focusImage));
  if (!demo) new ResizeObserver(focusImage).observe(picture);
  paint();
})();
