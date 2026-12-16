(() => {
  "use strict";

  function start() {
    const root = document.querySelector(".stream-chat");
    const list = root?.querySelector("ul");
    if (!list) {
      console.error("Streaming chat: paste the widget HTML before the JavaScript.");
      return;
    }

    const limit = 30;
    const seenLimit = 256;
    const configuredDelay = Number(root.dataset.delayMs);
    const delay = Number.isFinite(configuredDelay) ? Math.min(15000, Math.max(0, configuredDelay)) : 0;
    const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");
    const pending = new Map();
    const shown = new Map();
    const seen = new Set();
    let timer;
    let frame;
    let roll;
    let warned = false;

    const validId = value => typeof value === "string" && value.length > 0 && value.length <= 256;
    const clip = (value, length) => typeof value === "string"
      ? value.trim().slice(0, length).replace(/[\uD800-\uDBFF]$/, "")
      : "";

    function warn() {
      if (!warned) console.warn("Streaming chat: ignored an incomplete chat or moderation event.");
      warned = true;
    }

    function remember(id) {
      seen.add(id);
      if (seen.size > seenLimit) seen.delete(seen.values().next().value);
    }

    function remove(id) {
      pending.delete(id);
      shown.get(id)?.node.remove();
      shown.delete(id);
    }

    function schedule() {
      clearTimeout(timer);
      if (!pending.size || frame !== undefined) return;
      const wait = pending.values().next().value.readyAt - performance.now();
      if (wait > 0) timer = setTimeout(schedule, Math.ceil(wait));
      else frame = requestAnimationFrame(flush);
    }

    function flush() {
      frame = undefined;
      const now = performance.now();
      const anchor = list.lastElementChild;
      const previousY = anchor?.getBoundingClientRect().top;
      const rows = document.createDocumentFragment();
      for (const [id, { name, text, author, readyAt }] of pending) {
        if (readyAt > now) break;
        pending.delete(id);
        const node = document.createElement("li");
        const label = document.createElement("strong");
        const body = document.createElement("span");
        label.textContent = name;
        body.textContent = text;
        node.append(label, body);
        rows.append(node);
        shown.set(id, { node, author });
      }
      if (rows.childNodes.length) {
        roll?.cancel();
        list.append(rows);
        while (shown.size > limit) remove(shown.keys().next().value);
        // Anchor to the previously visible newest row, including its in-flight transform.
        if (anchor?.isConnected && !reduceMotion.matches) {
          const offset = previousY - anchor.getBoundingClientRect().top;
          if (offset > 0) {
            roll = list.animate(
              [{ transform: `translateY(${Math.min(offset, root.clientHeight)}px)` }, { transform: "translateY(0)" }],
              { duration: 180, easing: "ease-out" }
            );
          }
        }
      }
      schedule();
    }

    window.addEventListener("onEventReceived", ({ detail }) => {
      const { listener, event } = detail || {};
      if (listener === "message") {
        const { msgId, userId, displayName, nick, text } = event?.data || {};
        const name = clip(displayName, 48) || clip(nick, 48);
        const body = clip(text, 420);
        if (!validId(msgId) || !validId(userId) || !name || !body) return warn();
        if (seen.has(msgId) || pending.has(msgId) || shown.has(msgId)) return;
        remember(msgId);
        pending.set(msgId, { name, text: body, author: userId, readyAt: performance.now() + delay });
        if (pending.size > limit) pending.delete(pending.keys().next().value);
        schedule();
      } else if (listener === "delete-message") {
        const id = event?.msgId ?? event?.data?.msgId;
        if (!validId(id)) return warn();
        roll?.cancel();
        remember(id);
        remove(id);
        schedule();
      } else if (listener === "delete-messages") {
        const author = event?.userId ?? event?.data?.userId;
        if (!validId(author)) return warn();
        roll?.cancel();
        for (const [id, message] of pending) if (message.author === author) remove(id);
        for (const [id, message] of shown) if (message.author === author) remove(id);
        schedule();
      }
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start, { once: true });
  else start();
})();
