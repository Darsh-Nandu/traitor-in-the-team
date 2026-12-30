// Lays the blocks out on A4 pages. A figure that does not fit waits for the top of the next page while the text goes on.
document.fonts.ready.then(() => {
  const pages = document.getElementById("pages"), queue = [...document.querySelectorAll("#flow > .b")], wait = [];
  let body;
  // the space under the last block may hang over the edge
  const over = () => { const l = body.lastElementChild; return !!l && l.getBoundingClientRect().bottom - parseFloat(getComputedStyle(l).paddingBottom) > body.getBoundingClientRect().bottom + 1; };
  const page = () => { const p = document.createElement("section"); p.className = "page"; p.innerHTML = '<div class="body"></div>'; pages.append(p); body = p.firstChild; while (wait.length) { body.append(wait[0]); if (over() && body.children.length > 1) { wait[0].remove(); break; } wait.shift(); } };
  const head = (b) => b.matches(".h1,.h2,.kn");
  // a paragraph can run on to the next page, a sentence at a time
  const split = (b) => {
    const p = b.querySelector(":scope > p"); if (!b.matches(".txt") || !p || b.querySelector("aside")) return null;
    const parts = p.innerHTML.split(/(?<=[a-z\)%\]>][.])\s+(?=[A-Z<\u201c])/); const c = b.cloneNode(true), q = c.querySelector("p"); c.classList.add("cont"); let k = parts.length;
    const balanced = (s) => { const d = document.createElement("div"); d.innerHTML = s; return d.innerHTML.length === s.length; };
    while (--k > 0) { const a = parts.slice(0, k).join(" "), z = parts.slice(k).join(" "); if (!balanced(a) || !balanced(z)) continue; p.innerHTML = a; if (!over()) { if (z.replace(/<[^>]+>/g, "").length <= 90) continue; q.innerHTML = z; if (p.offsetHeight > 34) return c; break; } }
    p.innerHTML = parts.join(" "); return null;
  };
  page();
  while (queue.length) {
    const b = queue.shift();
    if (b.classList.contains("brk") && body.children.length) { while (wait.length) page(); if (body.children.length) page(); }
    if (b.classList.contains("float") && wait.length) { wait.push(b); continue; }   // figures stay in order
    body.append(b);
    let next = head(b) ? queue[0] : null, probe;
    if (next) { probe = next.cloneNode(true); if (next.matches(".txt")) { const p = probe.querySelector("p"); if (p && p.textContent.length > 260) p.textContent = p.textContent.slice(0, 260); probe.querySelector("aside")?.remove(); } if (next.matches(".h2")) { probe.style.paddingBottom = "50px"; } body.append(probe); }
    const bad = over(); probe?.remove();
    if (!bad) continue;
    if (b.classList.contains("float")) { b.remove(); wait.push(b); continue; }
    if (!next) { const rest = split(b); if (rest) { queue.unshift(rest); page(); continue; } }
    b.remove(); page(); if (body.children.length) { queue.unshift(b); if (over()) page(); continue; } body.append(b);
  }
  while (wait.length) page();
  document.getElementById("flow").remove();
  // running heads, the walk along the bottom, and the contents
  const all = [...document.querySelectorAll("#pages .page")], walk = [...document.querySelectorAll(".walk")].map((t) => t.innerHTML), logo = document.getElementById("logo").innerHTML;
  const rnd = (s) => () => ((s = Math.imul(s ^ (s >>> 15), 2246822507) ^ Math.imul(s ^ (s >>> 13), 3266489909)) >>> 0) / 4294967296;
  const toc = document.getElementById("toc"); let sec = "";
  all.forEach((p, i) => {
    const n = i + 2, r = rnd(7919 * n + 13), cells = [...Array(30)].map(() => { const v = r(); return `<i class="${v < .62 ? "" : v < .76 ? "c1" : v < .88 ? "c2" : v < .95 ? "c3" : "c4"}"></i>`; }).join("");
    p.querySelectorAll("[data-toc]").forEach((h) => { const [k, t] = h.dataset.toc.split("|"); sec = t.split(":")[0]; toc.insertAdjacentHTML("beforeend", `<li><a href="#s${k}"><b>${k}</b><span>${t.split(":")[0]}</span><em>${n}</em></a></li>`); });
    const at = 8 + ((n - 2) / (all.length - 1)) * 158;
    p.insertAdjacentHTML("beforeend", `<div class="run">${logo}<b>Somebody Has to Go</b><span>${sec}</span></div><div class="corner v${n % 3}"><i></i><i></i><i></i><i></i></div>${p.querySelector(".body > .plate:first-child") ? "" : `<i class="flag v${n % 3}"></i>`}<div class="band">${cells}</div><div class="ele" style="left:${at}mm">${walk[n % 4]}</div><div class="no">${n}</div>`);
    // side notes must not run into a figure or into each other
    const notes = [...p.querySelectorAll("aside")]; notes.forEach((a) => { const q = a.getBoundingClientRect(); const hit = [...p.querySelectorAll(".fig,aside")].some((f) => f !== a && f.getBoundingClientRect().top < q.bottom && f.getBoundingClientRect().bottom > q.top); if (hit || q.bottom > p.querySelector(".body").getBoundingClientRect().bottom) { a.dataset.hit = 1; document.title += " !note p" + n; } });
  });
  document.documentElement.dataset.done = all.length + 1;
});
