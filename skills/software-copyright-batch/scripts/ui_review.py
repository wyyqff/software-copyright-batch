"""Advisory UI checks on a trusted offline app, with disposable Chrome profiles."""

import argparse
import json
from pathlib import Path

import replay
from batch import checked, link, load, need

RULES = {
    "U01": ("纯色文字对比度偏低", "调整文字或底色，复杂背景另行取样"),
    "U02": ("小目标相邻过近", "扩大有效点击区或拉开间距，复核等效入口"),
    "U03": ("320 像素宽度仍需整页横移", "优先折行，表格和图纸单独滚动"),
    "U04": ("放大文字后出现新的裁切", "放开固定高度，检查两倍字号下的完整内容"),
    "U05": ("调整阅读间距后出现新的裁切", "容许内容换行与纵向自适应"),
    "U06": ("减少动态效果时仍有长动画", "提供暂停或精简效果，核实是否必要"),
    "U07": ("页面可能限制放大", "检查 viewport，允许用户缩放"),
    "U08": ("长段落行距偏紧", "试排较宽松的行距，检查中文上下行辨识度"),
    "U09": ("标题跨级下降", "按内容结构安排标题层级，用样式控制字号"),
    "U10": ("图片未说明用途", "内容图写替代文本，纯装饰图标明空 alt"),
    "U11": ("标签或说明引用不唯一", "核对引用与目标 id，清理缺失或重复的关联"),
    "U12": ("页内链接没有落点", "补全锚点，哈希路由另验实际跳转"),
    "U13": ("输入后提示可能消失", "添加常驻的字段名称，保留单位和示例"),
    "U14": ("错误字段没有关联说明", "在对应字段旁说明如何修复并关联提示"),
    "U15": ("单选项缺少分组问题", "用 fieldset 和 legend 或命名单选组说明选择目的"),
    "U16": ("数据表缺少表头", "为数据补充行列标题，排版表注明用途"),
    "U17": ("隐藏区域还可按 Tab 进入", "停用隐藏区域的交互，恢复显示时同步恢复"),
    "U18": ("自定义按钮缺少键盘入口", "优先使用 button，复验 Enter 与空格激活"),
    "U19": ("单选标签页的活动状态不唯一", "切换时同步唯一选中项及对应内容区"),
    "U20": ("弹窗缺少可用按钮", "提供可见可用的关闭或取消入口，并复验退出"),
    "U21": (
        "关键文案可能被裁切",
        "核对实际按钮、表头或提示，保留区别所在的字符，按内容折行或扩展",
    ),
    "U22": ("模态窗口外仍有焦点", "打开后把焦点放到合适的窗口内控件，关闭后回到原位置"),
    "U23": (
        "当前焦点或活动项可能不可见",
        "检查吸顶栏与底部操作区，留出滚动空间并从键盘重新定位",
    ),
    "U24": (
        "按钮或菜单项可能缺少名称",
        "为图标操作补明确的可访问名称，核对浏览器辅助功能树",
    ),
    "U25": (
        "活动项引用不可用",
        "筛选、翻页或虚拟列表回收后，同步当前项与实际存在的可见选项",
    ),
    "U26": (
        "操作区的五处采样均先命中其他元素",
        "核对上层是否应拦截操作。为固定栏预留空间，装饰层让开命中区，退出浮层时同步撤掉遮罩",
    ),
}

# Return structural locations and metrics only. No user text, values, URLs or IDs.
SCAN = r"""mode => {
  const rows = [];
  const all = selector => Array.from(document.querySelectorAll(selector));
  const shown = e => e instanceof HTMLElement &&
    e.checkVisibility({opacityProperty:true,visibilityProperty:true}) &&
    e.getBoundingClientRect().width>0 && e.getBoundingClientRect().height>0;
  const visible = selector => all(selector).filter(shown);
  const locationOf = e => {
    const parts=[];
    for (let node=e; node && node!==document.documentElement; node=node.parentElement) {
      let n=1;
      for(let s=node.previousElementSibling;s;s=s.previousElementSibling)n++;
      parts.unshift(':nth-child('+n+')');
    }
    return 'html'+parts.map(p=>' > '+p).join('');
  };
  const focusWarnings=new Set();
  const report = (id,e,metric='') => {
    if(id==='U23')focusWarnings.add(e);
    rows.push({id, location:locationOf(e), metric});
  };
  const dialogs=visible('dialog:modal,[role=dialog][aria-modal=true],[role=alertdialog][aria-modal=true]');
  // Sample the live hit-test stack, not visual contrast. No focus, click or scroll.
  // Require the target itself to be in the stack: clipped, offscreen, inert and
  // intentionally pointer-transparent elements are not evidence of an overlay.
  const checkHits = () => {
    const commands='button,a[href],summary,input:is([type=button],[type=submit],[type=reset],[type=image]),[role=button],[role=tab],[role=menuitem]';
    for(const e of visible(commands)){
      if(focusWarnings.has(e)||e.closest('[inert],[aria-hidden=true],[aria-disabled=true]')||
         e.matches(':disabled')||getComputedStyle(e).pointerEvents==='none'||
         (dialogs.length && !dialogs.some(d=>d.contains(e))))continue;
      const r=e.getBoundingClientRect();
      if(r.left<0||r.top<0||r.right>document.documentElement.clientWidth||
         r.bottom>innerHeight||e.getClientRects().length!==1||r.width<8||r.height<8)continue;
      const x=r.left+r.width/2,y=r.top+r.height/2;
      let center=null;
      const blocked=([u,v])=>{
        const stack=document.elementsFromPoint(x+u*r.width,y+v*r.height);
        const hit=stack[0];
        if(!hit||!stack.includes(e)||e.contains(hit)||hit.contains(e)||
           hit.closest('label')?.control===e)return false;
        const popup=hit.closest('dialog[open],:popover-open,[role=menu],[role=listbox],[role=dialog],[role=alertdialog]');
        if(popup&&!popup.contains(e))return false;
        if(!u&&!v)center=hit;
        return true;
      };
      if([[0,0],[-.25,0],[.25,0],[0,-.25],[0,.25]].every(blocked)){
        let layer='普通层';
        for(let p=center;p&&!p.contains(e);p=p.parentElement){
          const position=getComputedStyle(p).position;
          if(position==='fixed'||position==='sticky'){
            layer=position==='fixed'?'固定层':'吸附层';
            break;
          }
        }
        report('U26',e,'中心 ('+Math.round(x)+', '+Math.round(y)+') CSS px 先命中'+layer+' '+locationOf(center));
      }
    }
  };
  if (mode==='narrow') {
    checkHits();
    const width=document.documentElement.scrollWidth;
    if(width>innerWidth+1)report('U03',document.documentElement,width+'px');
    return rows;
  }
  const clipped=e=>{
    const s=getComputedStyle(e);
    return ((['hidden','clip'].includes(s.overflowX) && e.scrollWidth>e.clientWidth+1)
      || (['hidden','clip'].includes(s.overflowY) && e.scrollHeight>e.clientHeight+1))
      && e.textContent.trim().length>0;
  };
  if(mode==='stress'){
    const nodes=visible('body,body *');
    const before=new Set(nodes.filter(clipped));
    const initial=nodes.map(e=>{
      const s=getComputedStyle(e);
      return {style:e.getAttribute('style'),size:parseFloat(s.fontSize),
        line:parseFloat(s.lineHeight)||0,letter:parseFloat(s.letterSpacing)||0,
        word:parseFloat(s.wordSpacing)||0,after:parseFloat(s.marginBottom)||0};
    });
    for(const id of ['U04','U05']){
      try{
        nodes.forEach((e,i)=>{
          const a=initial[i];
          const set=(key,value)=>e.style.setProperty(key,value+'px','important');
          e.style.setProperty('transition','none','important');
          if(id==='U04')set('font-size',a.size*2);
          else{
            set('line-height',Math.max(1.5*a.size,a.line));
            set('letter-spacing',Math.max(.12*a.size,a.letter));
            set('word-spacing',Math.max(.16*a.size,a.word));
            if(e.matches('p'))set('margin-bottom',Math.max(2*a.size,a.after));
          }
        });
        for(const e of nodes)if(!before.has(e)&&shown(e)&&clipped(e))report(id,e);
      }finally{
        nodes.forEach((e,i)=>{
          // Flush Chromium's lazy CSSOM serialization before removing a transient attribute.
          e.getAttribute('style');
          if(initial[i].style===null)e.removeAttribute('style');
          else e.setAttribute('style',initial[i].style);
        });
      }
    }
    return rows;
  }

  // Only evaluate opaque sRGB text with a determinate solid background.
  function luminance(rgb){
    const match=rgb.match(/^rgb\((\d+), (\d+), (\d+)\)$/);
    if(!match)return null;
    const [r,g,b]=match.slice(1).map(n=>n/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);
    return .2126*r+.7152*g+.0722*b;
  }
  function contrast(e){
    const s=getComputedStyle(e), fg=luminance(s.color);
    if(fg===null||s.textShadow!=='none'||e.closest(':disabled,[aria-disabled=true]'))return;
    let bg=null;
    for(let n=e;n;n=n.parentElement){
      const a=getComputedStyle(n);
      if(+a.opacity!==1 || a.filter!=='none' || a.mixBlendMode!=='normal')return;
      if(bg!==null)continue;
      if(a.backgroundImage!=='none')return;
      if(a.backgroundColor==='rgba(0, 0, 0, 0)')continue;
      bg=luminance(a.backgroundColor);
      if(bg===null)return;
    }
    if(bg===null)return;
    const ratio=(Math.max(fg,bg)+.05)/(Math.min(fg,bg)+.05);
    const size=parseFloat(s.fontSize);
    const target=size>=24||(+s.fontWeight>=700&&size>=56/3)?3:4.5;
    if(ratio<target) report('U01',e,(Math.floor(ratio*1000)/1000)+' < '+target);
  }
  for(const e of visible('body,body *')){
    if([...e.childNodes].some(n=>n.nodeType===3&&n.nodeValue.trim()))contrast(e);
    if(e.matches('p')&&e.innerText.length>=40){
      const s=getComputedStyle(e),line=parseFloat(s.lineHeight),ratio=line/parseFloat(s.fontSize);
      if(ratio<1.35&&e.clientHeight>line*1.5)report('U08',e,String(Math.floor(ratio*100)/100));
    }
  }
  const targets=visible('button,a[href],[role=button],[role=tab],input,select,textarea')
    .filter(e=>!e.matches(':disabled,[aria-disabled=true]') &&
      !(e.matches('a')&&getComputedStyle(e).display==='inline') &&
      !(e.labels && [...e.labels].some(l=>shown(l)&&l.contains(e)&&l.offsetWidth>=24&&l.offsetHeight>=24)))
    .map(e=>{
      const r=e.getBoundingClientRect();
      return {e,r,x:r.left+r.width/2,y:r.top+r.height/2,small:r.width<24||r.height<24};
    });
  for(const a of targets)if(a.small && targets.some(b=>{
      if(a===b||a.e.contains(b.e)||b.e.contains(a.e))return false;
      if(b.small)return Math.hypot(a.x-b.x,a.y-b.y)<24;
      return Math.hypot(Math.max(0,b.r.left-a.x,a.x-b.r.right),
                        Math.max(0,b.r.top-a.y,a.y-b.r.bottom))<12;
    }))report('U02',a.e,Math.floor(a.r.width)+'×'+Math.floor(a.r.height));
  for(const a of document.getAnimations()){
    const e=a.effect?.target;
    if(e && shown(e) && a.playState==='running' &&
      a.effect.getComputedTiming().activeDuration>5000)report('U06',e);
  }
  for(const m of all('meta[name="viewport" i]')){
    const max=m.content.match(/maximum-scale\s*=\s*([\d.]+)/i);
    if(/user-scalable\s*=\s*(no|0)\b/i.test(m.content)||(max&&+max[1]<2))report('U07',m);
  }
  let last=0;
  for(const e of visible('h1,h2,h3,h4,h5,h6')){
    const n=Number(e.localName[1]);
    if(last&&n>last+1)report('U09',e,last+' → '+n);
    last=n;
  }
  for(const e of visible('img:not([alt],[aria-label],[aria-labelledby],[role=presentation],[role=none])'))
    if(!e.closest('[aria-hidden=true]'))report('U10',e);
  const ids=new Map();
  for(const e of all('[id]'))ids.set(e.id,(ids.get(e.id)||0)+1);
  const refs=(e,k)=>(e.getAttribute(k)||'').trim().split(/\s+/).filter(Boolean);
  const described=(e,k)=>refs(e,k).some(id=>document.getElementById(id)?.textContent.trim());
  for(const e of visible('label[for],[aria-labelledby],[aria-describedby],[aria-errormessage]')){
    const keys=['aria-labelledby','aria-describedby','aria-errormessage'];
    if(e.matches('label'))keys.push('for');
    if(keys.some(k=>refs(e,k).some(id=>ids.get(id)!==1)))report('U11',e);
  }
  for(const e of visible('a[href^="#"]')){
    let key=e.hash.slice(1);
    try{key=decodeURIComponent(key);}catch{}
    if(!key||/^[!/]/.test(key)||key==='top'||e.hasAttribute('download'))continue;
    if(!ids.has(key)&&!document.getElementsByName(key).length)report('U12',e);
  }
  for(const e of visible('input[placeholder],textarea[placeholder]')){
    if(e.placeholder.trim()&&![...e.labels||[]].some(l=>shown(l)&&l.innerText.trim())
      && !refs(e,'aria-labelledby').some(id=>{const t=document.getElementById(id);return shown(t)&&t.innerText.trim()}))
        report('U13',e);
  }
  for(const e of visible('[aria-invalid=true]'))
    if(!described(e,'aria-errormessage')&&!described(e,'aria-describedby'))report('U14',e);
  const radios=visible('input[type=radio][name]');
  for(const e of radios){
    const group=radios.filter(i=>i.name===e.name&&i.form===e.form);
    if(group.length<2||group[0]!==e)continue;
    const box=e.closest('fieldset,[role=radiogroup]');
    if(!(box&&group.every(i=>box.contains(i))&&(box.querySelector(':scope > legend')?.textContent.trim()
      ||box.getAttribute('aria-label')?.trim()||described(box,'aria-labelledby'))))report('U15',e);
  }
  for(const e of visible('table:not([role=none],[role=presentation])'))
    if(e.rows.length>=2&&e.querySelector('td')&&!e.querySelector('th,[role=columnheader],[role=rowheader]'))report('U16',e);
  for(const e of visible('input,textarea,select,button,a[href],[tabindex],[contenteditable]'))
    if(e.tabIndex>=0&&!e.matches(':disabled')&&e.closest('[aria-hidden=true]')&&!e.closest('[inert]'))report('U17',e);
  for(const e of visible('[role=button]'))
    if(e.tabIndex<0&&!e.closest('[inert],[aria-disabled=true],[role=toolbar],[role=grid]')&&!e.matches(':disabled'))report('U18',e);
  for(const e of visible('[role=tablist]:not([aria-multiselectable=true])')){
    const active=[...e.querySelectorAll('[role=tab][aria-selected=true]')].filter(t=>shown(t)&&t.closest('[role=tablist]')===e);
    if(active.length!==1)report('U19',e,String(active.length));
  }
  for(const e of visible('dialog[open],[aria-modal=true]'))
    if(![...e.querySelectorAll('button,input[type=submit],[role=button]')].some(b=>shown(b)&&!b.matches(':disabled,[aria-disabled=true]')))
      report('U20',e);
  // Probe only the state we already reached. Do not click, move focus, scroll,
  // or leak any text, locator, ID, value or application URL into the report.
  const keyLabels='button,label,legend,th,[role=columnheader],[role=button],[role=tab],[role=menuitem],[role=alert],[role=status]';
  for(const e of visible(keyLabels)){
    if(e.closest('[aria-hidden=true],[inert]')||e.clientWidth<12||e.clientHeight<10)continue;
    if(clipped(e))report('U21',e,e.scrollWidth>e.clientWidth+1?'横向':'纵向');
  }
  const focus=document.activeElement;
  const top=dialogs.filter(d=>!dialogs.some(other=>d!==other&&d.contains(other)));
  if(top.length&&!top.some(d=>d.contains(focus)))report('U22',top.at(-1));
  const checkFocus=(target,label)=>{
    if(!shown(target))return;
    const rect=target.getBoundingClientRect();
    let l=Math.max(0,rect.left),t=Math.max(0,rect.top),
        r=Math.min(document.documentElement.clientWidth,rect.right),
        b=Math.min(document.documentElement.clientHeight,rect.bottom);
    if(l>=r||t>=b)return report('U23',target,label+'在视口外');
    for(let p=target.parentElement;p&&p!==document.documentElement;p=p.parentElement){
      if(getComputedStyle(target).position==='fixed')break;
      const s=getComputedStyle(p);
      if(s.overflowX==='visible'&&s.overflowY==='visible')continue;
      const box=p.getBoundingClientRect(),x=box.left+p.clientLeft,y=box.top+p.clientTop;
      if(s.overflowX!=='visible'){l=Math.max(l,x);r=Math.min(r,x+p.clientWidth)}
      if(s.overflowY!=='visible'){t=Math.max(t,y);b=Math.min(b,y+p.clientHeight)}
      if(l>=r||t>=b)return report('U23',target,label+'在滚动区外');
    }
    if(getComputedStyle(target).pointerEvents==='none')return;
    const underLayer=([x,y])=>{
      const hit=document.elementFromPoint(l+x*(r-l),t+y*(b-t));
      if(!hit||target.contains(hit)||hit.contains(target))return false;
      for(let p=hit;p&&!p.contains(target);p=p.parentElement)
        if(['fixed','sticky'].includes(getComputedStyle(p).position))return true;
      return false;
    };
    if([[.5,.5],[.1,.1],[.9,.1],[.1,.9],[.9,.9]].every(underLayer))
      report('U23',target,label+'可见部分被固定层挡住');
  };
  if(focus&&focus!==document.body&&focus!==document.documentElement)checkFocus(focus,'焦点');
  for(const e of visible('button,[role=button],[role=tab],[role=menuitem]')){
    if(e.closest('[inert],[aria-hidden=true]')||e.innerText.trim()||e.title.trim()
      ||e.getAttribute('aria-label')?.trim()||described(e,'aria-labelledby')
      ||[...e.labels||[]].some(l=>l.textContent.trim()))continue;
    const sources=e.querySelectorAll('img[alt],svg title,[aria-label]');
    const named=[...sources].some(n=>!n.closest('[aria-hidden=true]')&&
      (n.getAttribute('alt')||n.getAttribute('aria-label')||n.textContent).trim());
    if(!named)report('U24',e);
  }
  for(const e of visible('[aria-activedescendant]')){
    const id=e.getAttribute('aria-activedescendant').trim();
    if(!id)continue;
    const active=document.getElementById(id);
    if(ids.get(id)!==1||!shown(active)||active.closest('[aria-hidden="true" i],[inert]'))report('U25',e);
    else if(e===focus&&active!==focus)checkFocus(active,'活动项');
  }
  checkHits();
  return rows;
}"""


def examine(root, entry, scenes_path=None):
    """Inspect main-document DOM, independently stress the start screen."""
    need(not link(root) and root.is_dir(), "产品目录不能是链接")
    root = root.resolve(strict=True)
    page_file = checked(root, entry)
    need(page_file.suffix.lower() in (".html", ".htm"), "需要本地 HTML 入口")
    scenes = []
    if scenes_path is not None:
        need(not link(scenes_path) and scenes_path.is_file(), "场景文件须为普通文件")
        scenes = load(scenes_path)
        need(isinstance(scenes, list) and scenes, "场景数组不能为空")
        for scene in scenes:
            replay._scene_checks(scene)
    from playwright.sync_api import expect, sync_playwright

    problems, findings, inspected = [], {}, []

    def scan(page, mode, state):
        need(page.url.split("#")[0] == page_file.as_uri(), "已离开入口")
        page.wait_for_function("document.fonts.status==='loaded'")
        for row in page.evaluate(SCAN, mode):
            code, where = row["id"], row["location"]
            key = (code, where, row["metric"])
            if key not in findings:
                title, fix = RULES[code]
                findings[key] = dict(**row, title=title, fix=fix, states=[])
            if state not in findings[key]["states"]:
                findings[key]["states"].append(state)
        inspected.append(state)

    def route(r):
        if replay.local_request(r.request.url, root):
            r.continue_()
        else:
            problems.append("已阻止项目外请求")
            r.abort()

    def stop_socket(ws):
        problems.append("已阻止 WebSocket")
        ws.close()

    stage = "启动 Chrome"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        try:
            for mode, width in (("main", 1440), ("narrow", 320), ("stress", 1440)):
                stage = {"main": "初始", "narrow": "窄屏", "stress": "阅读设置"}[mode]
                ctx = browser.new_context(
                    viewport={"width": width, "height": 900},
                    offline=True,
                    service_workers="block",
                    reduced_motion="reduce",
                    accept_downloads=bool(scenes) and mode == "main",
                )
                try:
                    ctx.route("**/*", route)
                    ctx.route_web_socket("**/*", stop_socket)
                    page = ctx.new_page()
                    page.set_default_timeout(7500)
                    page.on("pageerror", lambda _: problems.append("页面脚本报错"))
                    page.on("requestfailed", lambda _: problems.append("资源加载失败"))
                    page.on("popup", lambda pop: pop.close())
                    page.goto(page_file.as_uri())
                    scan(page, mode, stage)
                    if mode == "main":
                        memory = {}
                        for number, scene in enumerate(scenes, 1):
                            stage = f"场景 {number}"
                            replay.act(page, scene, expect, memory)
                            scan(page, mode, stage)
                except Exception as exc:
                    problems.append(f"{stage} 未完成（{type(exc).__name__}）")
                finally:
                    ctx.close()
        finally:
            browser.close()
    return {
        "complete": not problems,
        "inspected": inspected,
        "errors": list(dict.fromkeys(problems)),
        "findings": [findings[k] for k in sorted(findings)],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="可信离线 HTML 的界面复核，疑点须人工复验"
    )
    parser.add_argument("--root", type=Path, required=True, help="独立产品目录")
    parser.add_argument("--entry", required=True, help="相对入口路径，使用 / 分隔")
    parser.add_argument("--scenes", type=Path, help="可选，按顺序执行经核实的场景")
    parser.add_argument(
        "--trusted",
        action="store_true",
        required=True,
        help="已核实应用与操作可信且允许执行",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = examine(args.root, args.entry, args.scenes)
    except Exception as exc:
        result = {
            "complete": False,
            "inspected": [],
            "findings": [],
            "errors": [
                f"检查产品目录、入口、场景及 Chrome 环境（{type(exc).__name__}）"
            ],
        }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("已检查", "、".join(result["inspected"]) or "无")
        for error in result["errors"]:
            print("未完成", error)
        print(f"发现 {len(result['findings'])} 处待复核，结果不代表符合性认证。")
        for item in result["findings"]:
            print(item["id"], item["title"], item["metric"], "、".join(item["states"]))
            print("  ", item["location"], "　", item["fix"])
    return int(not result["complete"])


if __name__ == "__main__":
    raise SystemExit(main())
