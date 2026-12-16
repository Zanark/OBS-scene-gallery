"use strict";

const data = JSON.parse(document.querySelector("#scene-data").textContent);
const sceneById = new Map(data.scenes.map(scene => [scene.id, scene]));
const stage = document.querySelector(".chat-stage");
const image = document.querySelector("#stage-image");
const picker = document.querySelector("#stage-select");
const platformPicker = document.querySelector("#platform-select");
const position = document.querySelector(".chat-position");
const still = document.querySelector("#open-still");
const status = document.querySelector("#chat-status");
const play = document.querySelector("#play");
const chatControls = [play, ...document.querySelectorAll("#next, #burst, #remove, #purge, #reset")];
const received = new Map();
let sequence = 0;
let cursor = 0;
let timer;

function emit(listener, event) {
  window.dispatchEvent(new CustomEvent("onEventReceived", { detail: { listener, event } }));
}

function append(count) {
  const platform = platformPicker.value;
  const messages = data.messages[platform];
  for (let i = 0; i < count; i++) {
    const [name, text] = messages[cursor++ % messages.length];
    const msgId = `sample-${sequence++}`;
    received.set(msgId, name);
    if (received.size > 30) received.delete(received.keys().next().value);
    const message = { msgId, userId: name, displayName: name, text };
    if (platform === "youtube") {
      message.kind = "youtube#liveChatMessage";
      message.snippet = { type: "textMessageEvent", displayMessage: text };
      message.authorDetails = { channelId: name, displayName: name };
    } else {
      message.tags = { "user-id": name, id: msgId };
    }
    emit("message", { data: message });
  }
  status.textContent = count === 1 ? "One sample message added." : `${count} sample messages added together.`;
}

function stop() {
  clearInterval(timer);
  timer = undefined;
  play.textContent = "Play sample chat";
  play.setAttribute("aria-pressed", "false");
}

function clear() {
  for (const id of received.keys()) emit("delete-message", { msgId: id });
  received.clear();
  cursor = 0;
}

function selectExample() {
  stop();
  clear();
  const scene = sceneById.get(picker.value);
  const platform = platformPicker.value;
  const label = platformPicker.selectedOptions[0].textContent;
  const chat = Boolean(scene.style);
  image.src = scene.art;
  image.alt = `${scene.name}: fictional ${label} example`;
  stage.style.cssText = scene.style;
  still.href = scene.stills[platform];
  position.hidden = !chat;
  for (const control of chatControls) control.disabled = !chat;
  if (chat) {
    append(4);
    status.textContent = `Showing ${label} sample messages.`;
  } else {
    status.textContent = "This layout is intentionally chat-free on both platforms.";
  }
}

picker.onchange = platformPicker.onchange = selectExample;
play.onclick = () => {
  if (timer !== undefined) stop();
  else {
    play.textContent = "Pause sample chat";
    play.setAttribute("aria-pressed", "true");
    append(1);
    timer = setInterval(() => append(1), 1650);
  }
};
document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
document.querySelector("#next").onclick = () => append(1);
document.querySelector("#burst").onclick = () => append(5);
document.querySelector("#remove").onclick = () => {
  const latest = [...received.keys()].at(-1);
  if (latest) {
    emit("delete-message", { msgId: latest });
    received.delete(latest);
  }
  status.textContent = latest ? "Latest sample message removed." : "No sample message to remove.";
};
document.querySelector("#purge").onclick = () => {
  const author = [...received.values()].at(-1);
  if (author) {
    emit("delete-messages", { userId: author });
    for (const [id, name] of received) if (name === author) received.delete(id);
  }
  status.textContent = author ? `Removed sample messages from ${author}.` : "No sample messages to remove.";
};
document.querySelector("#reset").onclick = () => {
  stop();
  clear();
  status.textContent = "No sample messages yet.";
};
const query = new URLSearchParams(location.search);
const scene = query.get("scene");
const platform = query.get("platform");
picker.value = sceneById.has(scene) ? scene : data.default;
platformPicker.value = Object.hasOwn(data.messages, platform) ? platform : "twitch";
selectExample();
