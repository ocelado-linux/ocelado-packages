// Ocelado Linux: on-screen keyboard for the Agama installer on handhelds.
// gnome-kiosk, which runs the local browser, has no on-screen keyboard, so
// this one lives in the page. Only for the local session (not for browsers
// connected from other devices) and only with a touch screen.
// Loaded by index.html (see ocelado-installer/config.sh).
(function () {
  "use strict";
  if (!/^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname)) return;

  const LAYERS = {
    abc: ["1234567890", "qwertyuiop", "asdfghjklñ", "⇧zxcvbnm⌫"],
    sym: ["1234567890", "@#$%&*()-_", "+=/\\|<>[]{}", "'\":;!?~^`⌫"],
    acc: ["áéíóúüàèìò", "âêîôûäëïöù", "ñçãõåæøß¿¡", "€£¥°ºª·«»⌫"],
  };
  const TEXT = /^(text|password|email|search|tel|url|number|)$/;
  let layer = "abc", shift = false, field = null, open = false, hardware = false;
  let touch = navigator.maxTouchPoints > 0;

  const css = document.createElement("style");
  css.textContent = `
#osk, #osk-toggle { position: fixed; z-index: 2147483647; font-family: sans-serif; user-select: none; touch-action: none; }
#osk { left: 0; right: 0; bottom: 0; display: none; padding: 8px; background: #1c2321; box-shadow: 0 -2px 12px #0006; }
#osk.open { display: block; }
#osk .row { display: flex; gap: 6px; margin: 0 auto 6px; max-width: 1200px; }
#osk .row:last-child { margin-bottom: 0; }
#osk button { flex: 1 1 0; min-width: 0; height: clamp(40px, 7vh, 60px); border: 0; border-radius: 8px; background: #3a4643; color: #fff; font-size: 22px; padding: 0; }
#osk button.fn { background: #28312f; font-size: 17px; flex-grow: 1.6; }
#osk button.space { flex-grow: 5; }
#osk button.on { background: #2f8f6b; }
#osk button.down { background: #5b6b67; }
#osk-toggle { right: 12px; bottom: 12px; width: 56px; height: 56px; border: 0; border-radius: 28px; background: #1c2321; color: #fff; padding: 13px; display: none; box-shadow: 0 2px 8px #0006; }
#osk-toggle.show { display: block; }`;
  document.head.appendChild(css);

  // Outside <body>, which is moved up when the keyboard would cover the field
  const board = document.createElement("div");
  board.id = "osk";
  const toggle = document.createElement("button");
  toggle.id = "osk-toggle";
  toggle.type = "button";
  toggle.tabIndex = -1;
  // drawn, not a font glyph: the live image has few fonts
  toggle.innerHTML = '<svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 9h.01M10 9h.01M14 9h.01M18 9h.01M6 12h.01M10 12h.01M14 12h.01M18 12h.01M8 15.5h8"/></svg>';
  toggle.setAttribute("aria-label", "On-screen keyboard");
  document.documentElement.append(board, toggle);

  const editable = (e) =>
    e && !e.readOnly && !e.disabled &&
    (e.tagName === "TEXTAREA" || (e.tagName === "INPUT" && TEXT.test(e.getAttribute("type") || "")));

  function draw() {
    board.textContent = "";
    const add = (row, label, key, cls) => {
      const b = document.createElement("button");
      b.type = "button";
      b.tabIndex = -1;
      b.textContent = label;
      b.dataset.key = key;
      if (cls) b.className = cls;
      row.appendChild(b);
    };
    for (const line of LAYERS[layer]) {
      const row = document.createElement("div");
      row.className = "row";
      for (const c of line) {
        if (c === "⇧") add(row, "Shift", "shift", shift ? "fn on" : "fn");
        else if (c === "⌫") add(row, "Del", "back", "fn");
        else { const k = shift ? upper(c) : c; add(row, k, k); }
      }
      board.appendChild(row);
    }
    const row = document.createElement("div");
    row.className = "row";
    add(row, layer === "abc" ? "#+=" : "abc", layer === "abc" ? "sym" : "abc", "fn");
    add(row, layer === "acc" ? "#+=" : "áñç", layer === "acc" ? "sym" : "acc", "fn");
    if (layer !== "abc") add(row, "Shift", "shift", shift ? "fn on" : "fn");
    add(row, ",", ",");
    add(row, " ", " ", "space");
    add(row, ".", ".");
    add(row, "Tab", "tab", "fn");
    add(row, "Enter", "enter", "fn");
    add(row, "Hide", "hide", "fn");
    board.appendChild(row);
  }
  const upper = (c) => (c === "ß" ? c : c.toUpperCase());

  function place() {
    document.body.style.transform = "";
    if (!open || !field || !field.isConnected) return;
    field.scrollIntoView({ block: "nearest" });
    const limit = board.getBoundingClientRect().top - 24;
    const box = field.getBoundingClientRect();
    if (box.bottom > limit) {
      // a transformed body is what fixed dialogs are placed against
      document.body.style.minHeight = "100vh";
      document.body.style.transform = `translateY(${-Math.min(box.bottom - limit, Math.max(box.top - 8, 0))}px)`;
    }
  }
  function show(yes) {
    open = yes;
    if (yes) draw();
    board.classList.toggle("open", yes);
    toggle.classList.toggle("show", touch && !yes);
    place();
  }

  // React only notices the change through the native setter + input event
  function edit(text, erase) {
    const proto = field.tagName === "TEXTAREA" ? HTMLTextAreaElement : HTMLInputElement;
    const v = field.value;
    let a = v.length, b = v.length;
    try { if (field.selectionStart !== null) { a = field.selectionStart; b = field.selectionEnd; } } catch (e) { /* email, number */ }
    if (erase && a === b) a = Math.max(0, a - ([...v.slice(0, a)].pop() || "").length);
    Object.getOwnPropertyDescriptor(proto.prototype, "value").set.call(field, v.slice(0, a) + text + v.slice(b));
    try { field.setSelectionRange(a + text.length, a + text.length); } catch (e) { /* email, number */ }
    field.dispatchEvent(new InputEvent("input", {
      bubbles: true, data: erase ? null : text, inputType: erase ? "deleteContentBackward" : "insertText",
    }));
  }
  function press(key) {
    if (key === "hide") return show(false);
    if (key === "shift") { shift = !shift; return draw(); }
    if (LAYERS[key]) { layer = key; shift = false; return draw(); }
    if (!field || !field.isConnected) return;
    if (document.activeElement !== field) field.focus();
    if (key === "back") return edit("", true);
    if (key === "enter") {
      const o = { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true };
      const go = field.dispatchEvent(new KeyboardEvent("keydown", o));
      field.dispatchEvent(new KeyboardEvent("keyup", o));
      if (go && field.tagName === "TEXTAREA") edit("\n");
      else if (go && field.form) field.form.requestSubmit();
      return;
    }
    if (key === "tab") {
      const scope = field.closest('[role="dialog"], [aria-modal="true"]') || document;
      const all = [...scope.querySelectorAll("input, textarea")].filter((e) => editable(e) && e.offsetParent);
      const next = all[(all.indexOf(field) + 1) % all.length];
      if (next) next.focus();
      return;
    }
    edit(key);
    if (shift) { shift = false; draw(); }
  }

  // On window and in the capture phase, before the page's own handlers:
  // dialogs block or close on clicks outside them.
  let held = null, timer = 0;
  const release = () => { clearTimeout(timer); clearInterval(timer); if (held) held.classList.remove("down"); held = null; };
  for (const type of ["pointerdown", "pointerup", "pointercancel", "mousedown", "mouseup", "touchstart", "touchend", "click"]) {
    window.addEventListener(type, (ev) => {
      if (ev.pointerType === "touch" && !touch) { touch = true; if (!open) toggle.classList.add("show"); }
      if (ev.type === "pointerup" || ev.type === "pointercancel") release();
      const t = ev.target instanceof Element ? ev.target : null;
      if (!t || !t.closest("#osk, #osk-toggle")) {
        if (type === "pointerup" && touch && !hardware && !open && editable(t) && t === document.activeElement) { field = t; show(true); }
        return;
      }
      ev.preventDefault();
      ev.stopImmediatePropagation();
      if (type !== "pointerdown") return;
      if (t.closest("#osk-toggle")) {
        if (editable(document.activeElement)) field = document.activeElement;
        return show(true);
      }
      const b = t.closest("button");
      if (!b) return;
      const key = b.dataset.key;
      held = b;
      b.classList.add("down");
      press(key);
      if (key === "back") timer = setTimeout(() => { timer = setInterval(() => press("back"), 70); }, 450);
    }, { capture: true, passive: false });
  }
  window.addEventListener("focusin", (ev) => {
    if (!editable(ev.target)) return;
    field = ev.target;
    if (open) place();
    else if (touch && !hardware) show(true);
  }, true);
  // a real keyboard is in use: stop opening by itself (the button stays)
  window.addEventListener("keydown", (ev) => { if (ev.isTrusted) hardware = true; }, true);
  window.addEventListener("resize", place);
  show(false);
})();
