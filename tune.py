"""The tuning window. own_sound.py tune opens it. One knob at a time: which one, which way, and when to stop.

It listens all the time, so it keeps up with a hand. It finds out for itself which note is A, by seeing which one moves when A is turned.
"""
import json, os, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

import capture as c
import own_sound as o

ROUGH, NEAR, LOST = 100, 30, 300   # cents: Coarse is done, Fine is done, Fine won't be enough
HOLD = 0.8                         # seconds it must stay good before moving on
HEAR = 0.35                        # seconds listened to for each reading


class Ears:
    """The last little while of what the module is playing."""
    def __init__(self, r):
        self.r, self.buffer = r, np.zeros(int(HEAR * o.RATE), np.float32)
        into = r.m["audio"]["in"][0]

        def heard(data, frames, when, status):
            new = data[:, into - 1]
            self.buffer = np.concatenate([self.buffer, new])[-len(self.buffer):]
        self.stream = r.sd.InputStream(device=r.device, samplerate=o.RATE, channels=into, dtype="float32", callback=heard, **({"extra_settings": o.as_asked()["extra_settings"][0]} if o.as_asked() else {}))
        self.stream.start()

    def notes(self):
        return o.notes(self.buffer, 25, 9000)

    def at(self, want):
        """Set the knobs, wait until only that can be heard, and listen."""
        self.r.turn(want)
        time.sleep(HEAR + 0.45)
        return self.notes()


class Follow:
    """Which note is which. With Damp at one end only one is heard, and at the other end the other. If both are heard at once, they are
    told apart by the last place each was."""
    def __init__(self, ears, m):
        self.ears, self.ends = ears, [{}, m["other"]]
        self.last, self.end, self.together, self.now_at = {}, {}, False, None

    def start(self):
        """Before anything is touched. A knob being turned smears one note into what looks like two, so this is only judged when all is still."""
        self.was = [self.ears.at(e) for e in self.ends]
        self.together = len(self.was[0]) == 2 and len(self.ears.at({})) == 2

    def learn(self):
        """Until one of them moves: that's A."""
        before = []
        while True:
            for k, e in enumerate(self.ends):
                now = self.ears.at(e)
                if k == 0 and len(now) == 2 and not self.together:   # they were on the same note at first, and have come apart
                    still = len(before) == 2 and max(abs(o.cents(f, g)) for f, g in zip(now, before)) < 10
                    if still and abs(o.cents(*now)) > 300:
                        self.together, self.was[0] = True, self.was[0] * 2
                if k == 0:
                    before = now
                if self.together:
                    if k == 0 and len(now) == 2:
                        moved = [abs(o.cents(f, g)) for f, g in zip(now, self.was[0])]
                        if max(moved) > 40:
                            a = int(np.argmax(moved))
                            self.last = {"a": now[a], "b": now[1 - a]}
                            return
                elif now and not (k == 1 and len(before) == 2):      # smeared or not, nothing is left where it was
                    if not self.was[k]:
                        self.was[k] = now
                    elif min(abs(o.cents(f, self.was[k][0])) for f in now) > 40:
                        self.end = {"a": k, "b": 1 - k}
                        return

    def note(self, which):
        """Where it is now, or None."""
        want = {} if self.together else self.ends[self.end[which]]
        if want != self.now_at:
            self.now_at = want
            found = self.ears.at(want)
        else:
            found = self.ears.notes()
        if not found:
            return None
        if self.together:
            other = self.last["b" if which == "a" else "a"]
            f = max(found, key=lambda f: abs(o.cents(f, other)))
        else:
            f = found[0]
        self.last[which] = f
        return f


def window(state):
    """Serves the page and what it should say. Only to this computer."""
    class Page(BaseHTTPRequestHandler):
        def do_POST(self):             # only the one button: this knob won't go any further
            state["skip"] = True
            self.send_response(204)
            self.end_headers()

        def do_GET(self):
            body = json.dumps(state).encode() if self.path == "/state" else PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json" if self.path == "/state" else "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            if self.path == "/state" and state["do"] in ("done", "wrong"):
                state["seen"] = True

        def log_message(self, *a):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return "http://127.0.0.1:%d/" % server.server_port


def tune(r):
    want = r.m["tuned"]
    state = {"knob": "", "do": "wait", "off": 0, "step": 0, "hz": None}
    url = window(state)
    print("The tuning window is open: %s\nFollow what it says. Ctrl-C here stops it." % url, flush=True)
    if not os.environ.get("NO_WINDOW"):
        webbrowser.open(url)
    ears = Ears(r)
    follow = Follow(ears, r.m)
    try:
        follow.start()
        state.update(knob="a-coarse", do="either", step=1)
        follow.learn()
        order = [("a", "coarse"), ("a", "fine"), ("b", "coarse"), ("b", "fine")]
        k, good_since, lost_since, away, skipped = 0, None, None, True, set()
        while k < len(order):
            which, size = order[k]
            f = follow.note(which)
            if state.pop("skip", None):
                k, good_since, lost_since, away = k + (2 if size == "coarse" else 1), None, None, True
                skipped.add(which)
                continue
            state.update(knob="%s-%s" % (which, size), step=k + 1)
            if f is None:              # too low to hear
                state.update(do="right", off=-2400, hz=None)
                good_since = None
                continue
            off = o.cents(f, want[which])
            limit = ROUGH if size == "coarse" else NEAR
            away = abs(off) > limit * (1 if away else 1.15)      # so that it doesn't flicker at the edge
            state.update(off=round(off), hz=round(f, 1), limit=limit * (1 if away else 1.15), do="stop" if not away else "left" if off > 0 else "right")
            t = time.time()
            good_since = None if away else good_since or t
            lost_since = (lost_since or t) if size == "fine" and abs(off) > LOST else None
            if lost_since and t - lost_since > HOLD:
                k, good_since, lost_since = k - 1, None, None
            elif good_since and t - good_since > HOLD:
                k, good_since, away = k + (2 if size == "coarse" and abs(off) < NEAR else 1), None, True
                if k == len(order):    # has A been nudged since?
                    a = follow.note("a")
                    if "a" not in skipped and (a is None or abs(o.cents(a, want["a"])) > NEAR * 1.5):
                        k = 0
            time.sleep(0.08)
        a, b = follow.note("a"), follow.note("b")
        if a > b:
            c.stop("A came out above B. Run tune again")
        state.update(do="done", knob="", off=0, a=round(a, 1), b=round(b, 1))
        print("Right way round. A is %.1f Hz and B is %.1f. Leave the pitch knobs alone now" % (a, b), flush=True)
        for _ in range(30):            # until the window has seen it
            if state.get("seen"):
                break
            time.sleep(0.1)
    finally:
        ears.stream.stop()
        ears.stream.close()


PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Tuning</title>
<style>
:root{--bg:#16181b;--panel:#d9d7d1;--ink:#f3f1ea;--dim:#9a9c9f;--go:#ffb53a;--ok:#4fd18b}
*{box-sizing:border-box}html,body{margin:0;height:100%}
body{background:var(--bg);color:var(--ink);font:22px/1.35 -apple-system,"Segoe UI",sans-serif;display:flex;align-items:center;justify-content:center;gap:7vw;padding:4vh 5vw}
svg{height:min(76vh,560px);flex:none}
.k circle{fill:#1c1c1c;stroke:#444;stroke-width:2}.k line{stroke:#ddd;stroke-width:5;stroke-linecap:round}.k text{fill:#222;font:600 15px -apple-system,"Segoe UI",sans-serif;text-anchor:middle}
.k .ring{fill:none;stroke:none}.k{opacity:.32}.k.on{opacity:1}.k.on .ring{stroke:var(--go);stroke-width:9}
body.ok .k.on .ring{stroke:var(--ok)}
main{width:min(560px,48vw)}
.step{color:var(--dim);height:32px}
h1{font-size:44px;margin:4px 0 22px;line-height:1.1;height:98px}
#do{font-size:64px;font-weight:700;height:84px;line-height:84px;color:var(--go);white-space:nowrap}
body.ok #do{color:var(--ok)}
.bar{position:relative;height:30px;border-radius:15px;background:#2a2d31;margin:26px 0 12px}
.bar i{position:absolute;left:46%;width:8%;top:0;bottom:0;background:#2c6b4b;border-radius:6px}
.bar b{position:absolute;top:-8px;width:12px;height:46px;margin-left:-6px;border-radius:6px;background:var(--ink);left:50%;transition:left .18s linear}
.hint{color:var(--dim);height:64px}
.bar u{position:absolute;left:0;top:0;bottom:0;border-radius:15px;background:var(--dim);width:0}
#skip{font:inherit;font-size:18px;min-height:48px;padding:0 18px;border-radius:10px;border:2px solid #555b63;background:none;color:var(--ink);cursor:pointer}#skip[hidden]{display:none}
body.sit h1{height:auto}body.sit svg{display:none}body.sit main{width:min(760px,86vw)}body.sit .bar i,body.sit .bar b{display:none}body.sit #do{color:var(--dim)}
body.flick{background:#4a3208}body.flick #do{color:var(--go)}body.flick .hint{color:var(--ink)}
</style>
<svg viewBox="0 0 330 420" aria-hidden="true"><rect width="330" height="420" rx="10" fill="var(--panel)"/>
<text x="165" y="34" text-anchor="middle" font-size="18" font-weight="600" fill="#222">Pitch</text>
<g class="k" id="a-coarse" transform="translate(90 112)"><circle class="ring" r="58"/><circle r="46"/><line y1="-20" y2="-40"/><text y="82">A Coarse</text></g>
<g class="k" id="b-coarse" transform="translate(240 112)"><circle class="ring" r="58"/><circle r="46"/><line y1="-20" y2="-40"/><text y="82">B Coarse</text></g>
<g class="k" id="a-fine" transform="translate(90 296)"><circle class="ring" r="52"/><circle r="40"/><line y1="-16" y2="-34"/><text y="76">A Fine</text></g>
<g class="k" id="b-fine" transform="translate(240 296)"><circle class="ring" r="52"/><circle r="40"/><line y1="-16" y2="-34"/><text y="76">B Fine</text></g></svg>
<main><div class="step" id="step"></div><h1 id="knob">Listening</h1><div id="do"></div><div class="bar"><i></i><u id="full"></u><b id="at"></b></div><div class="hint" id="hint"></div><button id="skip" hidden>It won\u2019t go any further</button></main>
<script>
const $=i=>document.getElementById(i),put=(i,t)=>{if($(i).textContent!==t)$(i).textContent=t}
const NAME={"a-coarse":"Pitch A Coarse","a-fine":"Pitch A Fine","b-coarse":"Pitch B Coarse","b-fine":"Pitch B Fine"}
const DO={left:"\\u21BA  Turn left",right:"Turn right  \\u21BB",stop:"\\u2713  Stop there",either:"Turn it a bit",up:"Turn it up",down:"Turn it down",flick:"Flick the switch",working:"Recording",wrong:"Not yet",wait:"One moment",done:"\\u2713  All done"}
let over=false,missed=0
async function look(){
  if(over)return
  let s;try{s=await(await fetch("/state")).json();missed=0}catch(e){if(++missed>8){put("do","Stopped");put("hint","The tuning program isn't running. Start it again in Terminal.")}return}
  document.querySelectorAll(".k").forEach(k=>k.classList.toggle("on",k.id===s.knob))
  document.body.classList.toggle("ok",s.do==="stop"||s.do==="done")
  put("do",DO[s.do]);put("step",s.do==="done"||!s.step?"":"Knob "+s.step+" of 4")
  put("knob",s.do==="done"?(s.say?s.knob||"That\u2019s everything":"Leave the pitch knobs alone now"):s.do==="flick"?s.knob+" to "+s.to:NAME[s.knob]||s.knob||"Listening")
  document.body.classList.toggle("sit",/flick|working|wrong/.test(s.do)||!!s.say||!!s.hint)
  document.body.classList.toggle("flick",/flick|wrong/.test(s.do))
  document.title=s.do==="wrong"?"Not yet":s.do==="flick"?"\u25CF Flick "+s.knob:s.do==="working"&&s.part!=null?s.part+"%":s.do==="done"?"Done":"Tuning"
  $("full").style.width=(s.do==="working"?s.part||0:0)+"%"
  const x=Math.abs(s.off)/(s.limit||100)   // up to 1 is in the green, and good
  $("at").style.left=50+Math.sign(s.off)*(x<=1?3.2*x:5+43*(1-1/(1+(x-1)/8)))+"%"
  $("at").style.visibility=/left|right|stop|done/.test(s.do)?"visible":"hidden"
  $("skip").hidden=!!s.plain||!/left|right/.test(s.do)
  put("hint",s.do==="wrong"?"Put that right, then paste the same line again.":s.hint&&(s.plain?/wait|working|left|right|up|down|stop/:/wait|working/).test(s.do)?s.hint:s.do==="done"?(s.say||"Go back to Claude Code and tell it: tuning is done."):s.do==="flick"?"It carries on by itself when it hears the change.":s.do==="working"?(s.minutes?"About "+s.minutes+" min left of this one, "+s.all_minutes+" of everything.":"Nothing to do for now."):s.do==="wait"?"Hands off the knobs for a few seconds.":s.do==="either"?"Either way, slowly. This is how it finds out which note is A.":s.do==="stop"?"Good. Hands off for a second.":/fine/.test(s.knob)?"A little at a time. If the knob runs out, use Coarse.":"Slowly. Get the white mark into the green.")
  if(/done|wrong/.test(s.do))over=true
}
$("skip").onclick=()=>fetch("/skip",{method:"POST"})
setInterval(look,150);look()
</script></html>"""
