"""Apply the BriefReady glow and wave effects to your existing login-first project.

From your project folder, run python3 BriefReady-Glow.py .
Only the four frontend files named below can change. Each edit needs a unique
match. Other changes are preserved. The updater creates a local backup and
does not use the network or change .env, saved briefs, accounts or the backend.
Python 3.8+ with the standard library.
"""
from pathlib import Path
import os
import shlex
import shutil
import sys
import tempfile


def project_root():
    if len(sys.argv) > 2:
        raise SystemExit('Pass one project folder, or run without arguments.')
    if len(sys.argv) == 2:
        root = Path(sys.argv[1]).expanduser()
    else:
        print('Drag your running BriefReady project folder from Finder here, then press Return.')
        print('If you are already in that folder, just press Return.')
        line = input('Project folder: ').strip()
        if line and not Path(line).expanduser().is_dir():
            parts = shlex.split(line)
            if len(parts) != 1:
                raise SystemExit('Please select just one folder. No changes made.')
            line = parts[0]
        root = Path(line or '.').expanduser()
    root = root.resolve()
    if root.name == 'frontend' and (root / 'index.html').exists():
        root = root.parent
    if not (root / 'backend/app/main.py').is_file() or not (root / 'frontend/static/app.js').is_file():
        raise SystemExit('Choose the folder containing both backend and frontend. No files were changed.')
    return root


def install(root):
    previous = {}
    changes = {}
    for relative, edits in FILES.items():
        path = root / relative
        if not path.is_file() or path.is_symlink() or path.resolve() != path:
            raise SystemExit("Missing or linked file: " + relative + ". No changes made.")
        original = path.read_bytes()
        text = original.decode("utf-8").replace("\r\n", "\n")
        updated = text
        for old, new in edits:
            if updated.count(new) == 1 and old not in updated:
                continue
            if updated.count(old) != 1 or new in updated:
                raise SystemExit("The expected section in " + relative +
                                 " has changed. No files were written. Check that this is your login-first project.")
            updated = updated.replace(old, new, 1)
        if updated != text:
            if b"\r\n" in original and b"\n" not in original.replace(b"\r\n", b""):
                updated = updated.replace("\n", "\r\n")
            previous[relative] = original
            changes[relative] = updated.encode("utf-8")
    if not changes:
        print('The glow update is already installed in', root)
        return
    backup = Path(tempfile.mkdtemp(prefix='BriefReady-glow-backup-', dir=str(root)))
    for rel in FILES:
        target = backup / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / rel, target)
    print('Backed up the original frontend files to', backup)
    with tempfile.TemporaryDirectory(dir=str(root)) as temporary:
        prepared = Path(temporary)
        for rel, data in changes.items():
            staged = prepared / rel
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_bytes(data)
            shutil.copymode(root / rel, staged)
        applied = []
        try:
            for rel in changes:
                if (root / rel).resolve() != root / rel or (root / rel).read_bytes() != previous[rel] or (backup / rel).read_bytes() != previous[rel]:
                    raise RuntimeError('A file changed during the update. Please check ' + rel)
                os.replace(prepared / rel, root / rel)
                applied.append(rel)
            for rel in changes:
                if (root / rel).read_bytes() != changes[rel]:
                    raise RuntimeError('Could not verify ' + rel)
        except BaseException:
            for rel in reversed(applied):
                staged = prepared / rel
                shutil.copy2(backup / rel, staged)
                os.replace(staged, root / rel)
            raise
    print('Updated the BriefReady frontend in', root)


# Each pair contains an original section followed by its replacement.
FILES = {
    'frontend/index.html': [
        (r'''  <div class="writer">
    <div class="writer-head">
''', r'''  <div class="writer">
    <span class="glass-light" aria-hidden="true"><span class="glass-rim"></span></span>
    <div class="writer-head">
'''),
    ],
    'frontend/static/review.css': [
        (r'''
#waves{position:absolute;display:block;width:100%;top:58px;height:660px;fill:none;stroke:#f61938;stroke-width:1.05;pointer-events:none;z-index:-1;
 mask-image:linear-gradient(90deg,#000,transparent 32%,transparent 68%,#000)}
body:has(#desk:not([hidden]) #composer:not([hidden])) #waves{
 top:clamp(36px,calc(43dvh - 297px),180px);height:min(660px,85dvh);
 mask-image:linear-gradient(90deg,#000,#0009 20%,transparent 40%,transparent 60%,#0009 80%,#000)
}
body:has(#editor:not([hidden])) #waves,body:has(#editor:not([hidden])):before{display:none}
[data-theme=light] #waves,[data-theme=light] body:before{opacity:.45}
''', r'''
#waves{
 --wave-fade:linear-gradient(90deg,#000,transparent 32%,transparent 68%,#000);
 position:absolute;display:block;width:100%;top:58px;height:660px;overflow:hidden;
 fill:none;stroke-width:1.05;pointer-events:none;z-index:-1;
 -webkit-mask-image:var(--wave-fade),linear-gradient(transparent,#000 14%,#000 82%,transparent);
 -webkit-mask-composite:source-in;
 mask-image:var(--wave-fade),linear-gradient(transparent,#000 14%,#000 82%,transparent);
 mask-composite:intersect
}
body:has(#desk:not([hidden]) #composer:not([hidden])) #waves{
 top:clamp(36px,calc(43dvh - 297px),180px);height:min(660px,85dvh);
 --wave-fade:linear-gradient(90deg,#000,#000a 20%,transparent 42%,transparent 58%,#000a 80%,#000)
}
body:has(#editor:not([hidden])) #waves,body:has(#editor:not([hidden])):before{display:none}
[data-theme=light] #waves,[data-theme=light] body:before{opacity:.45}
/* The viewport and its edge fades stay fixed, including on the sign-in page. */
#waves use{transform-box:view-box;transform-origin:center}
.wave-flow{--wave-y:0%;transform:translateY(var(--wave-y)) scale(1.035)}
.wave-turn{opacity:.44;transform:rotate(-14deg) scale(1.06)}
/* Narrow layouts have more space above the glass than beside it. */
@media(max-width:960px){
 body:not(.login-page) .wave-flow{--wave-y:-28%}
}
@media(max-width:520px){
 .login-page .wave-flow{--wave-y:-30%}
}
@keyframes wave-turn{
 from{transform:rotate(-14deg) scale(1.06)}
 to{transform:rotate(346deg) scale(1.06)}
}
@keyframes wave-flow{
 0%,100%{transform:translate(0,var(--wave-y)) rotate(0deg) scale(1.035)}
 32%{transform:translate(1.5%,calc(var(--wave-y) - 3.5%)) rotate(4deg) scale(1.09,1.14)}
 68%{transform:translate(-2%,calc(var(--wave-y) + 4%)) rotate(-4deg) scale(1.055,.95)}
}
'''),
        (r'''
.writer{
 --glass-shadow:0 22px 58px #0005,inset 0 1px 0 #ffffff1c,inset 0 -2px 6px #ffffff06;
 --placeholder:#c1bac3;
 position:relative;margin-top:auto;border-radius:25px;padding:23px 26px;
 border:1px solid #ffffff2e;
 background:
  linear-gradient(124deg,#ffffff1a 0%,#ffffff05 30%,transparent 46%,#ffffff08 92%),
  radial-gradient(ellipse 28% 43% at 0 48%,#ee183235,transparent),
  radial-gradient(ellipse 26% 40% at 100% 42%,#e9193630,transparent),
  linear-gradient(164deg,#2b27305e,#11101680);
 -webkit-backdrop-filter:blur(19px) saturate(160%);
 backdrop-filter:blur(19px) saturate(160%);
 box-shadow:var(--glass-shadow);
 transition:border-color .16s,box-shadow .16s
}
/* Reflected light follows the curved edge without covering the input or resizing handle. */
@supports (mask-composite:exclude) or (-webkit-mask-composite:xor){
 .writer::before{
  content:"";position:absolute;inset:-1px;pointer-events:none;border-radius:inherit;padding:1px;
  background:linear-gradient(128deg,#ffffff88,transparent 25%,#ffffff12 47%,#ff899d61 82%,#ffffff52);
  -webkit-mask:linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0);
  mask:linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0);
  -webkit-mask-composite:xor;mask-composite:exclude
 }
}
[data-theme=light] .writer{
 --placeholder:#605963;
 --glass-shadow:0 18px 55px #70193818,0 0 0 1px #6d42551a,inset 0 1px 0 #fff;
 background:linear-gradient(125deg,#ffffffc7,#ffffff54 42%,#ffffffa8),#ffffff29;
 border-color:#ffffffc9
}
.writer:focus-within{border-color:var(--brand);box-shadow:0 0 0 3px #ef16331c,var(--glass-shadow)}
''', r'''
.writer{
 --glass-shadow:0 22px 58px #0005,inset 0 1px 0 #ffffff1c,inset 0 -2px 6px #ffffff06;
 --halo:0 0 8px #ff193c70,0 0 26px #f610374d,0 0 72px #c900353b,inset 0 0 18px #ff234325;
 --placeholder:#c1bac3;
 position:relative;isolation:isolate;margin-top:auto;border-radius:25px;padding:23px 26px;
 border:1px solid #fc345763;
 background:
  linear-gradient(124deg,#ffffff1a 0%,#ffffff05 30%,transparent 46%,#ffffff08 92%),
  radial-gradient(ellipse 28% 43% at 0 48%,#ee183235,transparent),
  radial-gradient(ellipse 26% 40% at 100% 42%,#e9193630,transparent),
  linear-gradient(164deg,#2b27305e,#11101680);
 -webkit-backdrop-filter:blur(19px) saturate(160%);
 backdrop-filter:blur(19px) saturate(160%);
 box-shadow:var(--glass-shadow)
}
/* Clip only the decorative layer. Text, focus outlines and the resize grip stay above it. */
.writer::before,.glass-light{
 position:absolute;inset:-1px;z-index:-1;pointer-events:none;border-radius:inherit
}
.writer::before{content:"";box-shadow:var(--halo);opacity:.48}
.glass-light{overflow:hidden}
.glass-light::after{
 content:"";position:absolute;inset:0 auto 0 0;width:62%;transform:translateX(-100%);
 background:linear-gradient(112deg,transparent 22%,#ff708609 42%,#fff6f40c 50%,#ffb3c007 54%,transparent 72%)
}
@supports (mask-composite:exclude) or (-webkit-mask-composite:xor){
 .glass-rim{
  position:absolute;inset:0;border-radius:inherit;padding:1px;overflow:hidden;
  container-type:size;opacity:.81;
  -webkit-mask:linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0);
  mask:linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0);
  -webkit-mask-composite:xor;mask-composite:exclude
 }
 /* The square covers the diagonal at every angle, even after a vertical resize. */
 .glass-rim::before{
  content:"";position:absolute;left:50%;top:50%;width:145%;width:145cqmax;aspect-ratio:1;
  transform:translate(-50%,-50%);
  background:conic-gradient(from 12deg,#b0093040,#e70b38a8 38deg,#ff3655 54deg,
   #ffb5c5 62deg,#ff3451 70deg,#b60b2d75 95deg,#b0093038 153deg,#ee123e 208deg,
   #ff859a 228deg,#ff3856 239deg,#ce092f91 257deg,#ff42586b 304deg,#b0093040)
 }
}
@keyframes rim-turn{
 from{transform:translate(-50%,-50%) rotate(0turn)}
 to{transform:translate(-50%,-50%) rotate(1turn)}
}
@keyframes glass-sweep{
 0%,18%{transform:translateX(-100%)}
 72%,100%{transform:translateX(165%)}
}
@media(hover:hover){
 .writer:hover::before{opacity:.74}
 .writer:hover .glass-rim{opacity:.94}
}
[data-theme=light] .writer{
 --placeholder:#605963;
 --glass-shadow:0 18px 55px #70193818,0 0 0 1px #6d42551a,inset 0 1px 0 #fff;
 --halo:0 0 10px #ef214137,0 0 42px #d4083429,inset 0 0 15px #fa28440e;
 background:linear-gradient(125deg,#ffffffc7,#ffffff54 42%,#ffffffa8),#ffffff29;
 border-color:#ffffffc9
}
.writer:focus-within{border-color:var(--brand);box-shadow:0 0 0 3px #ef16332b,var(--glass-shadow)}
.writer:focus-within::before,.writer:focus-within .glass-rim{opacity:1}
/* Static by default, including reduced motion and print. Only transforms loop. */
@media screen and (prefers-reduced-motion:no-preference){
 .wave-turn{animation:wave-turn 146s linear infinite}
 .wave-flow{animation:wave-flow 26s ease-in-out infinite}
 .writer{transition:border-color .42s,box-shadow .42s}
 .writer::before,.glass-rim{transition:opacity .42s}
 .glass-rim::before{animation:rim-turn 16s linear infinite}
 .glass-light::after{animation:glass-sweep 19s ease-in-out infinite}
}
@media(forced-colors:active){
 #waves,.glass-light,.writer::before{display:none}
 .writer:focus-within{outline:2px solid Highlight}
}
'''),
        (r''' body:has(#desk:not([hidden]) #composer:not([hidden])) #waves{height:min(62dvh,500px);top:13dvh;opacity:.72}
''', r''' body:has(#desk:not([hidden]) #composer:not([hidden])) #waves{height:min(62dvh,500px);top:7dvh;opacity:.78}
'''),
    ],
    'frontend/static/session.js': [
        (r'''function paintWaves(){
 const svg=$("waves")
 for(let i=0;i<38;i++){
  const p=document.createElementNS("http://www.w3.org/2000/svg","path")
  p.setAttribute("d","M-80 "+(126+8*i)+" C170 "+(520-10*i)+" 230 "+(42+13*i)+" 480 "+(395+i*5)+" S780 430 1020 "+(380+i*4)+" C1190 "+(215-3*i)+" 1310 "+(590-i*10)+" 1590 "+(94+7*i))
  p.setAttribute("opacity",String(.16+.46*Math.pow(Math.cos(i*.092),6)))
  svg.append(p)
 }
}
''', r'''function paintWaves() {
  const svg = $("waves")
  if (!svg || svg.childElementCount) return
  function add(parent, tag, attrs = {}) {
    const el = document.createElementNS(svg.namespaceURI, tag)
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value)
    parent.append(el)
    return el
  }
  // Both ribbons reference the same artwork. CSS moves them as whole layers.
  const defs = add(svg, "defs")
  const ink = add(defs, "linearGradient", {
    id: "wave-ink", gradientUnits: "userSpaceOnUse", x1: 0, x2: 1500
  })
  for (const [offset, color] of [[0,"#dc092e"], [.12,"#ff3047"], [.32,"#b3082b"],
                                 [.5,"#850e2c"], [.68,"#bd082c"], [.88,"#ff233f"], [1,"#e90e31"]]) {
    add(ink, "stop", {offset, "stop-color": color})
  }
  const strands = add(defs, "g", {id: "wave-strands", stroke: "url(#wave-ink)"})
  for (let i = 0; i < 38; i++) {
    add(strands, "path", {
      d: `M-80 ${126+8*i} C170 ${520-10*i} 230 ${42+13*i} 480 ${395+i*5}
          S935 ${462.5+7.5*i} 1020 ${380+i*4} C1190 ${215-3*i} 1310 ${590-i*10} 1590 ${94+7*i}`,
      opacity: .16 + .46 * Math.pow(Math.cos(i * .092), 6)
    })
  }
  add(svg, "use", {href: "#wave-strands", class: "wave-turn"})
  add(svg, "use", {href: "#wave-strands", class: "wave-flow"})
}
'''),
    ],
    'frontend/static/login.css': [
        (r'''.login-page #waves {
  top: 50%;
  transform: translateY(-50%);
  height: min(680px, 80vh);
  mask-image: linear-gradient(90deg,#000,#000b 20%,transparent 47%,transparent 53%,#000b 80%,#000);
}
''', r'''.login-page #waves {
  top: 50%;
  transform: translateY(-50%);
  height: min(680px, 80vh);
  --wave-fade: linear-gradient(90deg,#000,#000b 20%,transparent 47%,transparent 53%,#000b 80%,#000);
}
'''),
    ],
}

if __name__ == '__main__':
    try:
        install(project_root())
        print('Refresh the running BriefReady page with Command + Shift + R on your Mac.')
    except (EOFError, KeyboardInterrupt):
        raise SystemExit('Cancelled.')
    except (OSError, RuntimeError, ValueError) as error:
        raise SystemExit('Update stopped: ' + str(error))
